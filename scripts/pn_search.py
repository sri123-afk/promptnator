"""Search layer: dependency-free keyword ranking (IDF-weighted token overlap)."""
from __future__ import annotations

import math
import re
from collections import Counter

STOP = set("""
a an the and or but if then else of to in on at by for with from into onto as is are was were be been
being it its this that these those there here i me my we our you your he she they them their what which
who whom how why when where can could should would will shall may might must do does did done doing
have has had having not no yes so than too very just also only about over under again more most some any
all each every both few other such own same out up down off let lets please make made use using want need
like get got give new now one two thing things way via per etc ok okay hey hi pls thanks thank sure
redacted secret email
""".split())


def tokens(text: str) -> list[str]:
    out = []
    for t in re.findall(r"[a-z0-9][a-z0-9_\-\.]*[a-z0-9]|[a-z0-9]", (text or "").lower()):
        if len(t) < 3 or t in STOP or t.isdigit():
            continue
        out.append(t[:-1] if len(t) > 4 and t.endswith("s") and not t.endswith("ss") else t)
    return out


def entry_text(e: dict) -> str:
    # idea + tags are repeated to weight them above body text
    parts = [e.get("idea", "")] * 2 + [" ".join(e.get("tags", []))] * 2 + [
        e.get("use_case", ""), e.get("original_prompt", ""), e.get("enhanced_prompt", ""),
        " ".join(e.get("done", [])), e.get("outcome", ""), " ".join(e.get("files", [])),
        e.get("project", ""), " ".join(n.get("note", "") for n in e.get("log", []))]
    return " ".join(p for p in parts if p)


def rank(query: str, docs: list[tuple[dict, str]], limit: int) -> list[tuple[float, int, dict]]:
    """Return (score 0..~1.5, matched-token count, obj), best first."""
    q = list(dict.fromkeys(tokens(query)))
    if not q or not docs:
        return []
    doc_toks = [set(tokens(text)) for _, text in docs]
    n = len(docs)
    idf = {t: math.log(1 + n / (1 + sum(t in d for d in doc_toks))) + 0.5 for t in q}
    total = sum(idf.values())
    ql = query.lower().strip()
    scored = []
    for (obj, text), dset in zip(docs, doc_toks):
        hits = [t for t in q if t in dset or (len(t) >= 5 and any(d.startswith(t) for d in dset))]
        if not hits:
            continue
        score = sum(idf[t] for t in hits) / total
        if len(ql) >= 6 and ql in text.lower():
            score += 0.5
        scored.append((round(score, 3), len(hits), obj))
    scored.sort(key=lambda s: (s[0], s[2].get("updated", s[2].get("ts", ""))), reverse=True)
    return scored[:limit]


def top_keywords(texts: list[str], n: int = 12) -> list[tuple[str, int]]:
    c: Counter = Counter()
    for t in texts:
        c.update(set(tokens(t)))
    return c.most_common(n)
