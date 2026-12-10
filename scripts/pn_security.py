"""Security layer: secret redaction, context sanitising, path exclusion, store audit.

Rules this module enforces (see SECURITY.md):
- secrets are redacted BEFORE anything touches disk
- anything echoed back into Claude's context is sanitised and labelled as data
- the audit reports locations and types of leftovers, never the values
"""
from __future__ import annotations

import hashlib
import re
import stat
from pathlib import Path

# (label, pattern). Order matters: specific before generic.
SECRET_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)")),
    ("anthropic-key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{16,}")),
    ("openai-style-key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_\-]{16,}")),
    ("stripe-key", re.compile(r"(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("github-token", re.compile(r"(?:ghp|gho|ghs|ghu|ghr|github_pat)_[A-Za-z0-9_]{20,}")),
    ("gitlab-token", re.compile(r"glpat-[A-Za-z0-9_\-]{20,}")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("slack-token", re.compile(r"xox[abposr]-[A-Za-z0-9\-]{10,}")),
    ("npm-token", re.compile(r"npm_[A-Za-z0-9]{30,}")),
    ("huggingface-token", re.compile(r"hf_[A-Za-z0-9]{30,}")),
    ("neon-api-key", re.compile(r"napi_[A-Za-z0-9]{30,}")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")),
    ("bearer", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9_\-\.=]{16,}")),
    ("url-credentials", re.compile(r"\b[a-z][a-z0-9+\-.]*://[^\s:/@]+:[^\s@/]+@[^\s]+", re.I)),
    # `name = value` / `name: value` / `"name": "value"`. The name may carry a prefix joined by
    # _ - or . (GITHUB_TOKEN, OPENAI_API_KEY, DATABASE_PASSWORD, spring.datasource.password),
    # which a plain \b boundary misses because `_` is a word character.
    ("assignment", re.compile(
        r"(?i)(?<![A-Za-z0-9])((?:[A-Za-z0-9]+[_\-.])*"
        r"(?:password|passwd|pwd|passphrase|secret|client[_-]?secret"
        r"|(?:api|access|secret|private|signing|encryption|master)[_-]?key"
        r"|(?:access|auth|refresh|session)[_-]?token|token|credentials?))"
        r"(?![A-Za-z0-9_])([\"']?\s*[:=]\s*)(\"[^\"]+\"|'[^']+'|\S+)")),
]
EMAIL = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")

_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]|\x1b\[[0-9;]*[A-Za-z]")
_TAGS = re.compile(r"</?\s*[A-Za-z][A-Za-z0-9_\-:]*[^<>]{0,200}>")


def redact(text: str, emails: bool = True) -> str:
    if not text:
        return text
    for label, pat in SECRET_PATTERNS:
        if label == "assignment":
            # keep a more specific label already applied above (e.g. [REDACTED:github-token])
            text = pat.sub(lambda m: m.group(0) if m.group(3).lstrip("\"'").startswith("[REDACTED")
                           else f"{m.group(1)}{m.group(2)}[REDACTED:secret]", text)
        else:
            text = pat.sub(f"[REDACTED:{label}]", text)
    if emails:
        text = EMAIL.sub("[REDACTED:email]", text)
    return text


def scan(text: str, emails: bool = True) -> list[str]:
    """Labels of secret types still present (values are never returned)."""
    found = []
    for label, pat in SECRET_PATTERNS:
        for m in pat.finditer(text or ""):
            if "[REDACTED" not in m.group(0):
                found.append(label)
                break
    if emails and EMAIL.search(text or ""):
        found.append("email")
    return found


def sanitize_for_context(text: str, limit: int = 160) -> str:
    """Make stored text safe to echo into Claude's context: no control chars,
    no fake XML/system tags, single line, hard length cap."""
    text = _CTRL.sub("", text or "")
    text = _TAGS.sub("", text)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def is_excluded(cwd: str, patterns: list[str]) -> bool:
    cwd = (cwd or "").lower()
    return any(p and p.lower() in cwd for p in patterns)


MANIFEST = "SHA256SUMS"
_UNTRACKED = {MANIFEST, ".DS_Store"}
_UNTRACKED_DIRS = {"__pycache__", ".git"}
STORE_DIR = "memory"   # the user's private store (pn_store.STORE_DIR): never sealed, packaged or verified


def shipped_files(root: Path) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.is_file() and p.name not in _UNTRACKED and not p.name.endswith((".pyc", ".tmp")) \
                and not any(part in _UNTRACKED_DIRS for part in rel.parts) and rel.parts[0] != STORE_DIR:
            out.append(p)
    return out


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(root: Path) -> int:
    files = shipped_files(root)
    lines = [f"{sha256(p)}  {p.relative_to(root).as_posix()}" for p in files]
    (root / MANIFEST).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(files)


def verify_integrity(root: Path) -> list[str]:
    """Compare the skill's files with SHA256SUMS. Returns problems (empty = intact).
    Catches modified, missing and *added* files, e.g. an injected script."""
    manifest = root / MANIFEST
    if not manifest.is_file():
        return [f"{MANIFEST} missing: integrity cannot be verified"]
    expected = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, _, name = line.partition("  ")
            expected[name.strip()] = digest.strip()
    actual = {p.relative_to(root).as_posix(): p for p in shipped_files(root)}
    problems = [f"modified: {n}" for n, p in actual.items() if n in expected and sha256(p) != expected[n]]
    problems += [f"missing: {n}" for n in expected if n not in actual]
    problems += [f"unexpected file: {n}" for n in actual if n not in expected]
    return problems


def check_permissions(home: Path) -> list[str]:
    """Problems with store permissions (group/other access)."""
    problems = []
    if not home.exists():
        return problems
    for p in [home, *home.iterdir()]:
        mode = stat.S_IMODE(p.stat().st_mode)
        if mode & 0o077:
            problems.append(f"{p.name or p}: mode {oct(mode)} allows group/other access")
    return problems
