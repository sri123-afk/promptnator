"""Project knowledge: one JSON file per project, built ONCE on first contact.

projects/<slug>.json holds
  scan      - auto-detected: languages, stack, commands, layout, key files, README gist, git
  knowledge - facts Claude/user add while working: decisions, conventions, gotchas, architecture
  ideas     - ids of Promptnator ideas saved in this project

Re-scans happen only when the cheap fingerprint (mtimes of manifest files + top-level
listing) changes, so a normal session start costs a few stat() calls, not a walk.

Safety: bounded walk (file count + time cap), never opens secret-bearing files,
only reads small known manifests, refuses to scan $HOME or filesystem root.
"""
from __future__ import annotations

import configparser
import hashlib
import json
import os
import re
import time
from collections import Counter
from pathlib import Path

import pn_security as sec
import pn_store as st

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "env", "__pycache__", "dist", "build", ".next", ".nuxt",
             "out", "target", ".idea", ".vscode", ".cache", "coverage", ".turbo", "vendor", "Pods", ".dart_tool",
             ".gradle", "bin", "obj", ".terraform", "graphify-out", ".mypy_cache", ".pytest_cache", "site-packages"}
SECRET_FILES = re.compile(r"(^\.env)|(\.pem$)|(\.key$)|(\.p12$)|(\.pfx$)|(id_rsa)|(credentials)|(secrets?\.)|(\.npmrc$)|(\.netrc$)", re.I)
MANIFESTS = ["package.json", "pyproject.toml", "requirements.txt", "setup.py", "go.mod", "Cargo.toml",
             "pubspec.yaml", "Gemfile", "composer.json", "pom.xml", "build.gradle", "build.gradle.kts",
             "Dockerfile", "docker-compose.yml", "compose.yaml", "Makefile", "tsconfig.json", "vercel.json",
             "render.yaml", "netlify.toml", "deno.json", "bun.lockb", "pnpm-lock.yaml", "yarn.lock", "uv.lock",
             "global.json", "CLAUDE.md", "AGENTS.md", "README.md", "README"]
LANG = {".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
        ".mjs": "JavaScript", ".cjs": "JavaScript", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin",
        ".swift": "Swift", ".dart": "Dart", ".rb": "Ruby", ".php": "PHP", ".cs": "C#", ".c": "C", ".h": "C",
        ".cpp": "C++", ".hpp": "C++", ".sql": "SQL", ".sh": "Shell", ".html": "HTML", ".css": "CSS",
        ".scss": "CSS", ".vue": "Vue", ".svelte": "Svelte", ".lua": "Lua", ".md": "Markdown", ".ipynb": "Notebook"}
STACK_HINTS = {
    "next": "Next.js", "react": "React", "vue": "Vue", "svelte": "Svelte", "@angular/core": "Angular",
    "express": "Express", "fastify": "Fastify", "@nestjs/core": "NestJS", "hono": "Hono", "vite": "Vite",
    "tailwindcss": "Tailwind", "prisma": "Prisma", "drizzle-orm": "Drizzle", "@neondatabase/serverless": "Neon",
    "@neon/neon-js": "Neon", "playwright": "Playwright", "@playwright/test": "Playwright", "jest": "Jest",
    "vitest": "Vitest", "electron": "Electron", "@anthropic-ai/sdk": "Anthropic SDK", "openai": "OpenAI SDK",
    "fastapi": "FastAPI", "django": "Django", "flask": "Flask", "pydantic": "Pydantic", "sqlalchemy": "SQLAlchemy",
    "pytest": "pytest", "anthropic": "Anthropic SDK", "langchain": "LangChain", "torch": "PyTorch",
    "pandas": "pandas", "flutter": "Flutter", "stripe": "Stripe", "supabase": "Supabase", "@supabase/supabase-js": "Supabase",
}
MAX_FILES = 6000
MAX_SECONDS = 2.0
MAX_READ = 64 * 1024


def projects_dir() -> Path:
    d = st.home() / "projects"
    d.mkdir(parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    return d


def slug(root: str) -> str:
    root = str(Path(root).resolve())
    name = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(root).name).strip("-") or "root"
    return f"{name}-{hashlib.sha1(root.encode()).hexdigest()[:6]}"


def path_for(root: str) -> Path:
    return projects_dir() / f"{slug(root)}.json"


def scannable(root: str) -> bool:
    r = Path(root).resolve()
    return r.is_dir() and r != Path.home().resolve() and r != Path(r.anchor) and len(r.parts) > 2


def fingerprint(root: str) -> str:
    """Cheap: top-level names + mtimes/sizes of manifest files. No tree walk."""
    r = Path(root)
    h = hashlib.sha1()
    try:
        top = sorted(p for p in os.listdir(r) if p not in SKIP_DIRS)
    except OSError:
        return ""
    h.update("|".join(top).encode())
    for m in MANIFESTS:
        p = r / m
        if p.is_file():
            s = p.stat()
            h.update(f"{m}:{int(s.st_mtime)}:{s.st_size}".encode())
    return h.hexdigest()[:16]


def load(root: str) -> dict | None:
    p = path_for(root)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def save(doc: dict) -> None:
    st.write_text(path_for(doc["root"]), json.dumps(doc, indent=2, ensure_ascii=False) + "\n")


def _read(p: Path) -> str:
    if SECRET_FILES.search(p.name):
        return ""
    try:
        with p.open("rb") as fh:
            return fh.read(MAX_READ).decode("utf-8", "replace")
    except OSError:
        return ""


def _readme_gist(text: str) -> str:
    paras = []
    for block in re.split(r"\n\s*\n", text):
        b = block.strip()
        if not b or b.startswith(("#", "![", "[!", "<", "```", "|", "---")) or len(b) < 40:
            continue
        paras.append(" ".join(re.sub(r"[*_`]{1,3}", "", b).split()))
        if sum(map(len, paras)) > 300:
            break
    return sec.sanitize_for_context(sec.redact(" ".join(paras)), 400)


def _git(root: Path) -> dict:
    g = root / ".git"
    out: dict = {}
    head = _read(g / "HEAD").strip()
    if head.startswith("ref:"):
        out["branch"] = head.split("/")[-1]
    cfg = configparser.ConfigParser(strict=False)
    try:
        cfg.read_string(_read(g / "config"))
        url = cfg.get('remote "origin"', "url", fallback="")
        if url:
            out["remote"] = sec.redact(url, emails=False)
    except configparser.Error:
        pass
    return out


def scan(root: str) -> dict:
    """Bounded walk + manifest parse. Returns the `scan` section."""
    r = Path(root).resolve()
    t0 = time.monotonic()
    langs: Counter = Counter()
    top_dirs: Counter = Counter()
    key_files: list[str] = []
    n = 0
    truncated = False
    entry_names = {"main.py", "app.py", "manage.py", "server.py", "cli.py", "index.ts", "index.js", "main.ts",
                   "main.go", "main.rs", "lib.rs", "main.dart", "Program.cs", "page.tsx", "layout.tsx",
                   "server.ts", "app.ts", "SKILL.md"}
    for dirpath, dirnames, filenames in os.walk(r):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        rel = Path(dirpath).relative_to(r)
        depth = len(rel.parts)
        for fn in filenames:
            n += 1
            ext = Path(fn).suffix.lower()
            if ext in LANG:
                langs[LANG[ext]] += 1
            top_dirs[rel.parts[0] if depth else "."] += 1
            if depth <= 3 and fn in entry_names and len(key_files) < 25:
                key_files.append(str(rel / fn))
        if n >= MAX_FILES or time.monotonic() - t0 > MAX_SECONDS:
            truncated = True
            break

    stack: set[str] = set()
    commands: dict[str, str] = {}
    deps: list[str] = []
    manifests = [m for m in MANIFESTS if (r / m).is_file()]

    pkg = r / "package.json"
    if pkg.is_file():
        try:
            data = json.loads(_read(pkg) or "{}")
            for k in ("dependencies", "devDependencies"):
                deps += list((data.get(k) or {}).keys())
            for name, cmd in list((data.get("scripts") or {}).items())[:15]:
                commands[f"npm run {name}"] = sec.redact(str(cmd))[:120]
        except json.JSONDecodeError:
            pass
    # pyproject: PEP 621 quoted specs ("fastapi>=0.1") and poetry tables (fastapi = "^0.1")
    pyproj = _read(r / "pyproject.toml")
    deps += re.findall(r"[\"']([A-Za-z][A-Za-z0-9_\-\.]*)\s*(?:\[[^\]]*\])?\s*(?:[<>=~!;]|[\"'])", pyproj)[:80]
    deps += re.findall(r"^([A-Za-z][A-Za-z0-9_\-]*)\s*=\s*[\"'{]\^?[0-9~*{]", pyproj, re.M)[:80]
    deps += re.findall(r"^\s*([A-Za-z][A-Za-z0-9_\-\.]+)\s*(?:[<>=~!\[;]|$)", _read(r / "requirements.txt"), re.M)[:80]
    gomod = _read(r / "go.mod")
    if gomod:
        stack.add("Go modules")
    if (r / "Cargo.toml").is_file():
        stack.add("Cargo")
    if (r / "pubspec.yaml").is_file():
        stack.add("Flutter/Dart")
    if (r / "Dockerfile").is_file() or (r / "docker-compose.yml").is_file() or (r / "compose.yaml").is_file():
        stack.add("Docker")
    for target in re.findall(r"^([A-Za-z][A-Za-z0-9_\-]+):", _read(r / "Makefile"), re.M)[:10]:
        commands[f"make {target}"] = ""
    for d in deps:
        if d.lower() in STACK_HINTS:
            stack.add(STACK_HINTS[d.lower()])
        elif d in STACK_HINTS:
            stack.add(STACK_HINTS[d])
    for lock, tool in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun"), ("uv.lock", "uv")):
        if (r / lock).is_file():
            stack.add(tool)

    readme = next((r / n for n in ("README.md", "README", "readme.md") if (r / n).is_file()), None)
    return {
        "scanned": st.now(),
        "files": n,
        "truncated": truncated,
        "languages": dict(langs.most_common(8)),
        "stack": sorted(stack),
        "commands": commands,
        "dependencies": sorted(set(deps))[:60],
        "layout": dict(top_dirs.most_common(12)),
        "key_files": key_files,
        "manifests": manifests,
        "readme": _readme_gist(_read(readme)) if readme else "",
        "has_claude_md": (r / "CLAUDE.md").is_file(),
        "git": _git(r),
    }


def learn(root: str, force: bool = False) -> tuple[dict, str]:
    """Scan once; afterwards only when the fingerprint changed. Returns (doc, action)."""
    root = str(Path(root).resolve())
    doc = load(root)
    fp = fingerprint(root)
    if doc and not force and doc.get("fingerprint") == fp:
        return doc, "cached"
    action = "rescanned" if doc else "learned"
    doc = doc or {"root": root, "name": Path(root).name, "created": st.now(), "knowledge": [], "ideas": []}
    doc["scan"] = scan(root)
    doc["fingerprint"] = fp
    doc["updated"] = st.now()
    with st.locked():
        save(doc)
    return doc, action


def add_fact(root: str, kind: str, text: str) -> dict:
    root = str(Path(root).resolve())
    with st.locked():
        doc = load(root) or {"root": root, "name": Path(root).name, "created": st.now(),
                             "knowledge": [], "ideas": [], "fingerprint": ""}
        fact = next((f for f in doc["knowledge"] if f["text"].lower() == text.lower()), None)
        if not fact:
            fact = {"id": st.new_id("k"), "kind": kind, "text": text, "ts": st.now()}
            doc["knowledge"].append(fact)
            doc["updated"] = st.now()
            save(doc)
    return fact


def remove_fact(root: str, ident: str) -> dict | None:
    with st.locked():
        doc = load(root)
        if not doc:
            return None
        hit = st.find_one(doc["knowledge"], ident)
        if hit:
            doc["knowledge"] = [f for f in doc["knowledge"] if f is not hit]
            save(doc)
    return hit


def link_idea(root: str, idea_id: str) -> None:
    """Record an idea id on its project file (only if the project was learned)."""
    root = str(Path(root).resolve())
    with st.locked():
        doc = load(root)
        if doc is not None and idea_id not in doc.get("ideas", []):
            doc.setdefault("ideas", []).append(idea_id)
            save(doc)


def summary_lines(doc: dict, facts: int = 6) -> list[str]:
    """Compact, token-cheap view used by the session brief."""
    s = doc.get("scan") or {}
    out = []
    langs = ", ".join(list(s.get("languages", {}))[:4])
    stack = ", ".join(s.get("stack", [])[:8])
    if langs or stack:
        out.append(f" - stack: {stack or '-'} | langs: {langs or '-'}")
    if s.get("commands"):
        out.append(" - commands: " + ", ".join(list(s["commands"])[:6]))
    if s.get("readme"):
        out.append(f" - about: {sec.sanitize_for_context(s['readme'], 160)}")
    order = {"gotcha": 0, "decision": 1, "convention": 2, "architecture": 3, "todo": 4}
    for f in sorted(doc.get("knowledge", []), key=lambda f: order.get(f.get("kind"), 9))[:facts]:
        out.append(f" - ({f['kind']}) {sec.sanitize_for_context(f['text'], 120)}")
    return out


def all_projects() -> list[dict]:
    out = []
    for p in sorted(projects_dir().glob("*.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            continue
    return out
