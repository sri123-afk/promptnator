"""Storage layer: paths, config, private file permissions, locking, JSONL I/O."""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import secrets
import shutil
from pathlib import Path

try:
    import fcntl  # POSIX only; on Windows writes are simply unlocked
except ImportError:  # pragma: no cover
    fcntl = None


STORE_DIR = "memory"   # the store's folder inside the skill folder; git-ignored, never sealed or packaged
_GITIGNORE = "# Promptnator private memory: never commit or share this folder.\n*\n"
_README = """# Your Promptnator memory

This folder is private to you. Git ignores it, and it is never packaged or shared.

- INDEX.md        your saved ideas at a glance (open this one)
- entries.jsonl   saved ideas: what you asked, the improved prompt, what was done, next steps
- prompts.jsonl   every prompt you typed (secrets removed)
- profile.jsonl   preferences you asked Claude to remember
- projects/       what Promptnator learned about each project

To delete something, ask Claude: /promptnator forget ...
To move Promptnator to another folder, move this folder along with it.
"""


def skill_root() -> Path:
    """The real (symlink-resolved) skill folder this code runs from."""
    return Path(__file__).resolve().parent.parent


def legacy_home() -> Path:
    """Where stores lived before v1.4: ~/.claude/promptnator (or $CLAUDE_CONFIG_DIR/promptnator)."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
    return Path(base) / "promptnator"


def default_home() -> Path:
    """<skill folder>/memory, so the user finds it next to the skill. Falls back to the
    legacy location when the skill folder is read-only (e.g. a managed or uploaded copy)."""
    root = skill_root()
    return root / STORE_DIR if os.access(root, os.W_OK) else legacy_home()


def home() -> Path:
    env = os.environ.get("PROMPTNATOR_HOME")
    return Path(env) if env else default_home()


def raw_path() -> Path: return home() / "prompts.jsonl"
def entries_path() -> Path: return home() / "entries.jsonl"
def profile_path() -> Path: return home() / "profile.jsonl"
def index_path() -> Path: return home() / "INDEX.md"
def config_path() -> Path: return home() / "config.json"


DEFAULT_CONFIG = {
    "capture": True,              # UserPromptSubmit: log prompts at all (consent switch)
    "hint": True,                 # UserPromptSubmit: surface related saved ideas
    "hint_max": 2,                # at most N hint lines (token cost)
    "hint_threshold": 0.34,       # min relevance score for a hint
    "session_brief": True,        # SessionStart: inject profile + active ideas
    "brief_budget_tokens": 300,   # hard cap on the session brief
    "auto_learn": True,           # SessionStart: build project JSON on first visit
    "max_prompt_chars": 8000,     # longer prompts are truncated before storing
    "raw_retention_days": 180,    # `compact` drops raw prompts older than this
    "redact_emails": True,
    "exclude_paths": [],          # cwd substrings never logged (e.g. client repos)
    "coach": False,               # UserPromptSubmit: 1-line prompt-craft tip when a prompt has 2+ gaps
}


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def new_id(prefix: str = "p") -> str:
    return f"{prefix}-{dt.datetime.now():%Y%m%d}-{secrets.token_hex(2)}"


class StoreRefused(RuntimeError):
    """The store location is unsafe; nothing is read or written."""


def disabled() -> bool:
    """Kill switch: PROMPTNATOR_DISABLE=1 turns every hook into a no-op."""
    return os.environ.get("PROMPTNATOR_DISABLE", "").strip() not in ("", "0", "false")


def ensure_home() -> Path:
    """Create the store as owner-only (0700 dir, 0600 files).

    Anti-misuse: refuses a store that is a symlink (could redirect your prompts to a
    shared or synced location) or that is owned by another user (could collect
    someone else's prompts)."""
    h = home()
    if h.is_symlink():
        raise StoreRefused(f"store {h} is a symlink; refusing to follow it")
    if "PROMPTNATOR_HOME" not in os.environ and h.parent == skill_root():
        _migrate_legacy(h)
    h.mkdir(parents=True, exist_ok=True)
    if hasattr(os, "getuid") and h.stat().st_uid != os.getuid():
        raise StoreRefused(f"store {h} is owned by another user")
    with contextlib.suppress(OSError):
        os.chmod(h, 0o700)
    if h.parent == skill_root():
        _mark_private(h)
    return h


def _owned_real_dir(p: Path) -> bool:
    return p.is_dir() and not p.is_symlink() and (not hasattr(os, "getuid") or p.stat().st_uid == os.getuid())


def _migrate_legacy(new: Path) -> None:
    """One-time move of a pre-1.4 store into the skill folder. Moves (never copies), so
    no second copy of the prompts is left behind. Skipped if the new store already has data."""
    old = legacy_home()
    if not _owned_real_dir(old) or (new.exists() and any(new.iterdir())):
        return
    with contextlib.suppress(OSError):
        if new.exists():
            new.rmdir()                      # empty placeholder
        try:
            old.rename(new)                  # atomic on the same disk
        except OSError:
            shutil.move(str(old), str(new))  # across disks: copy then delete


def _mark_private(h: Path) -> None:
    """Keep the store out of git even if the repo's own .gitignore is edited, and leave
    a plain-language README so a non-technical user knows what the folder is."""
    for name, text in ((".gitignore", _GITIGNORE), ("README.md", _README)):
        p = h / name
        if not p.exists():
            with contextlib.suppress(OSError):
                fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(text)


def _private(path: Path) -> None:
    with contextlib.suppress(OSError):
        os.chmod(path, 0o600)


@contextlib.contextmanager
def locked():
    """Exclusive lock so concurrent sessions/hooks never interleave writes."""
    ensure_home()
    lock = home() / ".lock"
    fh = open(lock, "a+")
    _private(lock)
    try:
        if fcntl:
            fcntl.flock(fh, fcntl.LOCK_EX)
        yield
    finally:
        if fcntl:
            fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    p = config_path()
    if p.exists():
        with contextlib.suppress(json.JSONDecodeError, OSError):
            user = json.loads(p.read_text(encoding="utf-8"))
            cfg.update({k: v for k, v in user.items() if k in DEFAULT_CONFIG})
    return cfg


def save_config(cfg: dict) -> None:
    write_text(config_path(), json.dumps(cfg, indent=2) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                out.append(obj)
    return out


def append_jsonl(path: Path, obj: dict) -> None:
    with locked():
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
        _private(path)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    write_text(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def write_text(path: Path, text: str) -> None:
    """Atomic, owner-only write."""
    ensure_home()
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    tmp.replace(path)
    _private(path)


def find_one(rows: list[dict], ident: str) -> dict | None:
    exact = [r for r in rows if r.get("id") == ident]
    if exact:
        return exact[0]
    suffix = [r for r in rows if r.get("id", "").endswith(ident)]
    return suffix[0] if len(suffix) == 1 else None
