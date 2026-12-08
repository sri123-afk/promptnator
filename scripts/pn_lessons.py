"""Learning loop: short, capped lessons about how the skill itself performs.

Lives in the private store (lessons.jsonl), not in the skill folder, so the
release seal (SHA256SUMS) stays intact and lessons stay per-user.

Hard cap keeps the loop from becoming its own context problem: once MAX_LESSONS
is reached, adding requires pruning first.
"""
from __future__ import annotations

import datetime as dt

import pn_store as st

MAX_LESSONS = 15
MAX_CHARS = 200
AREAS = ["recall", "save", "project", "profile", "handover", "routing", "cost", "other"]


def path():
    return st.home() / "lessons.jsonl"


def load() -> list[dict]:
    return st.read_jsonl(path())


def add(area: str, text: str) -> tuple[dict | None, str]:
    text = " ".join(text.split())[:MAX_CHARS]
    with st.locked():
        rows = load()
        dup = next((r for r in rows if r["text"].lower() == text.lower()), None)
        if dup:
            dup["hits"] = dup.get("hits", 1) + 1
            dup["last"] = st.now()
            st.write_jsonl(path(), rows)
            return dup, "reinforced"
        if len(rows) >= MAX_LESSONS:
            return None, "full"
        row = {"id": st.new_id("l"), "area": area, "text": text, "created": st.now(), "last": st.now(), "hits": 1}
        rows.append(row)
        st.write_jsonl(path(), rows)
    return row, "added"


def remove(ident: str) -> dict | None:
    with st.locked():
        rows = load()
        hit = st.find_one(rows, ident)
        if hit:
            st.write_jsonl(path(), [r for r in rows if r is not hit])
    return hit


def stale(days: int) -> list[dict]:
    """Lessons not reinforced in `days` days: candidates for pruning."""
    cutoff = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    return [r for r in load() if r.get("last", "")[:10] < cutoff]
