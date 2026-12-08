"""Storage layer: paths, config, private file permissions, locking, JSONL I/O."""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import secrets
from pathlib import Path

try:
    import fcntl  # POSIX only; on Windows writes are simply unlocked
except ImportError:  # pragma: no cover
    fcntl = None


def home() -> Path:
    return Path(os.environ.get("PROMPTNATOR_HOME", Path.home() / ".claude" / "promptnator"))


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
    h.mkdir(parents=True, exist_ok=True)
    if hasattr(os, "getuid") and h.stat().st_uid != os.getuid():
        raise StoreRefused(f"store {h} is owned by another user")
    with contextlib.suppress(OSError):
        os.chmod(h, 0o700)
    return h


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
