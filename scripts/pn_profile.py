"""User remembrance: explicit profile facts + insights computed from history."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import pn_store as st
from pn_search import top_keywords

KINDS = ["preference", "stack", "style", "goal", "context", "avoid"]


def load() -> list[dict]:
    return st.read_jsonl(st.profile_path())


def add(kind: str, text: str, source: str = "user") -> dict:
    rows = load()
    dup = next((r for r in rows if r["text"].lower() == text.lower()), None)
    if dup:
        return dup
    row = {"id": st.new_id("u"), "kind": kind, "text": text, "created": st.now(), "source": source}
    with st.locked():
        rows.append(row)
        st.write_jsonl(st.profile_path(), rows)
    return row


def remove(ident: str) -> dict | None:
    with st.locked():
        rows = load()
        hit = st.find_one(rows, ident)
        if hit:
            st.write_jsonl(st.profile_path(), [r for r in rows if r is not hit])
    return hit


def insights(raw: list[dict], entries: list[dict]) -> dict:
    projects = Counter(Path(r.get("cwd") or ".").name for r in raw)
    tags = Counter(t for e in entries for t in e.get("tags", []))
    status = Counter(e.get("status", "active") for e in entries)
    return {
        "prompts": len(raw),
        "sessions": len({r.get("session") for r in raw}),
        "top_projects": projects.most_common(6),
        "top_tags": tags.most_common(8),
        "top_keywords": top_keywords([r.get("prompt", "") for r in raw], 12),
        "idea_status": dict(status),
    }
