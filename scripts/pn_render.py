"""Rendering: compact lines (token-cheap), full records, INDEX.md, budgeted briefs."""
from __future__ import annotations

from pn_security import sanitize_for_context as clean


def est_tokens(text: str) -> int:
    return (len(text) + 3) // 4


def short(text: str, n: int = 140) -> str:
    return clean(text, n)


def line(e: dict) -> str:
    tags = f" [{','.join(e.get('tags', [])[:4])}]" if e.get("tags") else ""
    return (f"{e['id']} {e.get('updated', e.get('created', ''))[:10]} {e.get('status', 'active')} "
            f"| {clean(e.get('idea', ''), 70)}{tags}")


def full(e: dict, fields: list[str] | None = None) -> str:
    sections = [
        ("use_case", "Use case / intent"), ("original_prompt", "Original prompt"),
        ("enhanced_prompt", "Enhanced prompt (reuse this)"), ("done", "What was done"),
        ("outcome", "Outcome"), ("files", "Files / artifacts"), ("next_steps", "Next steps"),
        ("log", "Progress log")]
    out = [f"# {e.get('idea', '(untitled)')}",
           f"id: {e['id']} | status: {e.get('status', 'active')} | created: {e.get('created', '')[:16]} | updated: {e.get('updated', '')[:16]}"]
    if e.get("project"):
        out.append(f"project: {e['project']}")
    if e.get("tags"):
        out.append(f"tags: {', '.join(e['tags'])}")
    for key, title in sections:
        if fields and key not in fields:
            continue
        val = e.get(key)
        if not val:
            continue
        out += ["", f"## {title}"]
        if key == "log":
            out += [f"- {n['ts'][:16]}  {n['note']}" for n in val]
        elif isinstance(val, list):
            out += [f"- {v}" for v in val]
        else:
            out.append(val)
    return "\n".join(out)


def index_md(entries: list[dict], stamp: str) -> str:
    out = ["# Promptnator index", "",
           f"_{len(entries)} ideas. Regenerated {stamp[:16]}. Details: `promptnator.py show <id>`._", ""]
    by_project: dict[str, list[dict]] = {}
    for e in entries:
        by_project.setdefault(e.get("project") or "(no project)", []).append(e)
    for proj in sorted(by_project):
        out += [f"## {proj}", ""]
        for e in sorted(by_project[proj], key=lambda x: x.get("updated", ""), reverse=True):
            out.append(f"- **{e.get('idea', '')}** — `{e['id']}` · {e.get('status', 'active')} · {e.get('updated', '')[:10]}")
            if e.get("enhanced_prompt"):
                out.append(f"  - prompt: {short(e['enhanced_prompt'], 200)}")
            if e.get("outcome"):
                out.append(f"  - outcome: {short(e['outcome'], 200)}")
        out.append("")
    return "\n".join(out)


def budgeted(header: str, sections: list[tuple[str, list[str]]], budget_tokens: int) -> str:
    """Fill sections in priority order until the token budget is spent."""
    lines = [header]
    used = est_tokens(header)
    for title, items in sections:
        if not items:
            continue
        cost = est_tokens(title)
        if used + cost + 8 > budget_tokens:
            break
        lines.append(title)
        used += cost
        for it in items:
            c = est_tokens(it) + 1
            if used + c > budget_tokens:
                lines.append("  …(more: run promptnator recent / profile list)")
                return "\n".join(lines)
            lines.append(it)
            used += c
    return "\n".join(lines) if len(lines) > 1 else ""
