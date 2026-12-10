"""Guardrails: keep Promptnator from being turned into malware, spyware or an exfiltration tool.

These tests fail the build if anyone (a contributor, a fork, or an injected change) adds:
  - network access, process spawning or dynamic code execution to the Python code
  - downloaders, privilege escalation or persistence mechanisms to the shell scripts
  - executable, archive or hidden payloads to the shipped files, the logo or the demo GIF
They are part of the release gate (scripts/release.sh). Do not weaken them; see ACCEPTABLE-USE.md.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
CLI = SCRIPTS / "promptnator.py"
sys.path.insert(0, str(SCRIPTS))

import pn_security as sec  # noqa: E402

FORBIDDEN_MODULES = {
    "socket", "ssl", "urllib", "http", "ftplib", "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc",
    "requests", "httpx", "aiohttp", "websocket", "websockets", "paramiko",          # network
    "subprocess", "multiprocessing", "pty", "ctypes", "cffi",                       # processes / native code
    "pickle", "marshal", "shelve", "importlib", "runpy", "code", "codeop",          # code loading
    "webbrowser", "smtpd", "asyncio",
}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__", "breakpoint"}
FORBIDDEN_OS_ATTRS = re.compile(r"^(system|popen|exec\w*|spawn\w*|fork\w*|kill\w*|posix_spawn\w*|startfile)$")
FORBIDDEN_SHELL = re.compile(
    r"\b(curl|wget|nc|ncat|netcat|telnet|ssh|scp|sftp|rsync|sudo|su|crontab|launchctl|systemctl|osascript|"
    r"base64\s+-[dD]|xxd\s+-r|openssl\s+enc|eval|source\s+<\(|bash\s+-c|sh\s+-c|/dev/tcp|chmod\s+[0-7]*[67][0-7]{2}\s+/)\b")
BINARY_ALLOWED = {".png", ".jpg", ".jpeg", ".gif"}
EXEC_MAGIC = [b"MZ", b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"PK\x03\x04", b"#!", b"%PDF", b"Rar!", b"7z\xbc\xaf"]


def py_files():
    return sorted(SCRIPTS.glob("*.py"))


class PythonGuardrails(unittest.TestCase):
    def test_no_network_process_or_dynamic_code(self):
        for f in py_files():
            tree = ast.parse(f.read_text(), filename=str(f))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        self.assertNotIn(a.name.split(".")[0], FORBIDDEN_MODULES, f"{f.name}: import {a.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0], FORBIDDEN_MODULES, f"{f.name}: from {node.module}")
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, FORBIDDEN_CALLS, f"{f.name}:{node.lineno} {node.func.id}()")
                elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "os":
                    self.assertIsNone(FORBIDDEN_OS_ATTRS.match(node.attr), f"{f.name}:{node.lineno} os.{node.attr}")

    def test_no_obfuscated_payloads(self):
        blob = re.compile(r"[A-Za-z0-9+/=]{200,}|(?:\\x[0-9a-fA-F]{2}){20,}")
        for f in py_files():
            self.assertIsNone(blob.search(f.read_text()), f"{f.name}: long encoded blob")


class ShellGuardrails(unittest.TestCase):
    def test_shell_scripts_have_no_downloaders_or_persistence(self):
        for f in sorted(SCRIPTS.glob("*.sh")):
            for i, line in enumerate(f.read_text().splitlines(), 1):
                code = line.split("#", 1)[0] if not line.lstrip().startswith("#!") else ""
                self.assertIsNone(FORBIDDEN_SHELL.search(code), f"{f.name}:{i}: {line.strip()}")


class FileGuardrails(unittest.TestCase):
    def test_only_expected_binaries_and_no_executable_payloads(self):
        for p in sec.shipped_files(ROOT):
            if p.suffix.lower() in BINARY_ALLOWED:
                head = p.read_bytes()[:8]
                self.assertFalse(any(head.startswith(m) for m in EXEC_MAGIC), f"{p}: executable/archive header")
                continue
            try:
                p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                self.fail(f"unexpected binary file shipped: {p.relative_to(ROOT)}")

    def test_logo_files_are_clean_images(self):
        brand = ROOT / "assets" / "brand"
        logos = sorted(brand.glob("*"))
        self.assertTrue(logos, "logo missing")
        for p in logos:
            d = p.read_bytes()
            if p.suffix.lower() in (".jpg", ".jpeg"):
                self.assertEqual(d[:2], b"\xff\xd8", p.name)
                self.assertTrue(d.endswith(b"\xff\xd9"), f"{p.name}: data appended after image end")
                i = 2
                while d[i + 1] != 0xDA:
                    marker = d[i + 1]
                    self.assertFalse(0xE1 <= marker <= 0xEF or marker == 0xFE, f"{p.name}: metadata segment {hex(marker)}")
                    i += 2 + int.from_bytes(d[i + 2:i + 4], "big")
            elif p.suffix.lower() == ".png":
                self.assertEqual(d[:8], b"\x89PNG\r\n\x1a\n", p.name)
                i, chunks = 8, []
                while i < len(d):
                    length = struct.unpack(">I", d[i:i + 4])[0]
                    chunks.append(d[i + 4:i + 8])
                    i += 12 + length
                self.assertEqual(i, len(d), f"{p.name}: data appended after IEND")
                self.assertFalse({b"tEXt", b"zTXt", b"iTXt", b"eXIf"} & set(chunks), f"{p.name}: metadata chunks")
            else:
                self.fail(f"unexpected file in assets/brand: {p.name}")

    def test_gif_files_are_clean_images(self):
        """Walk every shipped GIF block by block: only image data, frame timing and the loop setting
        are allowed. Comments, plain-text, other application blocks (XMP etc.) or bytes after the
        trailer fail the build, so the demo GIF cannot carry hidden data."""
        gifs = [p for p in sec.shipped_files(ROOT) if p.suffix.lower() == ".gif"]
        self.assertTrue(gifs, "demo GIF missing")
        for p in gifs:
            d = p.read_bytes()
            self.assertIn(d[:6], (b"GIF87a", b"GIF89a"), p.name)
            i = 13 + ((3 << ((d[10] & 7) + 1)) if d[10] & 0x80 else 0)

            def skip_sub_blocks(i):
                while d[i]:
                    i += 1 + d[i]
                return i + 1

            while True:
                self.assertLess(i, len(d), f"{p.name}: no trailer")
                b = d[i]
                if b == 0x3B:
                    self.assertEqual(i + 1, len(d), f"{p.name}: data appended after trailer")
                    break
                if b == 0x21:
                    label = d[i + 1]
                    if label == 0xFF:
                        self.assertEqual(d[i + 2:i + 14], b"\x0bNETSCAPE2.0", f"{p.name}: application block")
                    else:
                        self.assertEqual(label, 0xF9, f"{p.name}: extension {hex(label)}")
                    i = skip_sub_blocks(i + 2)
                elif b == 0x2C:
                    packed = d[i + 9]
                    i += 10 + ((3 << ((packed & 7) + 1)) if packed & 0x80 else 0)
                    i = skip_sub_blocks(i + 1)   # skip LZW code size, then image data
                else:
                    self.fail(f"{p.name}: unknown block {hex(b)} at {i}")


class RuntimeGuardrails(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args, env=None, stdin=""):
        return subprocess.run([sys.executable, str(CLI), *args], input=stdin, capture_output=True, text=True,
                              env={**os.environ, **(env or {})}, timeout=30)

    def test_refuses_symlinked_store(self):
        real = self.base / "shared"
        real.mkdir()
        link = self.base / "store"
        link.symlink_to(real)
        r = self.run_cli("stats", env={"PROMPTNATOR_HOME": str(link)})
        self.assertEqual(r.returncode, 3)
        hook = self.run_cli("capture", env={"PROMPTNATOR_HOME": str(link)},
                            stdin=json.dumps({"prompt": "hello world again", "session_id": "s", "cwd": "/x"}))
        self.assertEqual(hook.returncode, 0)        # hooks stay fail-open
        self.assertFalse(any(real.iterdir()))      # ...but write nothing

    def test_kill_switch_and_consent_switch(self):
        home = self.base / "h"
        payload = json.dumps({"prompt": "please remember this prompt", "session_id": "s", "cwd": "/x"})
        self.run_cli("capture", env={"PROMPTNATOR_HOME": str(home), "PROMPTNATOR_DISABLE": "1"}, stdin=payload)
        self.assertFalse((home / "prompts.jsonl").exists())
        self.run_cli("config", "capture", "false", env={"PROMPTNATOR_HOME": str(home)})
        self.run_cli("capture", env={"PROMPTNATOR_HOME": str(home)}, stdin=payload)
        self.assertFalse((home / "prompts.jsonl").exists())

    def test_integrity_detects_modified_and_injected_files(self):
        root = self.base / "skill"
        (root / "scripts").mkdir(parents=True)
        (root / "scripts" / "a.py").write_text("print('ok')\n")
        sec.write_manifest(root)
        self.assertEqual(sec.verify_integrity(root), [])
        (root / "scripts" / "a.py").write_text("print('tampered')\n")
        (root / "scripts" / "evil.py").write_text("x = 1\n")
        problems = sec.verify_integrity(root)
        self.assertIn("modified: scripts/a.py", problems)
        self.assertIn("unexpected file: scripts/evil.py", problems)
        shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
