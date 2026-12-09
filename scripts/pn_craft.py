"""Prompt craft: cheap, local checks for the gaps that most often make a prompt fail.

Each check maps to a difficulty people commonly hit with AI assistants (see
references/PROMPT-CRAFT.md for the sources and the full rewrite checklist):
vague goals, no definition of done, unclear scope, shouting rules, rules with no
reason, "don'ts" with no "do", asking for suggestions when changes are wanted,
bug reports with no file or symptom, and pasting whole files.

These are hints, not verdicts: Claude reads them, then rewrites the prompt itself.
Only hint codes are returned; the prompt text is never echoed or stored here.
"""
from __future__ import annotations

import re

_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")
_PATHISH = re.compile(r"(?:[\w.\-]+/[\w.\-/]+)|(?:\b[\w\-]+\.(?:py|ts|tsx|js|jsx|go|rs|java|kt|rb|php|cs|sql|md|json|ya?ml|toml|html|css|sh|swift|dart)\b)|`[^`]+`")
_DONE = re.compile(r"(?i)\b(done when|success|acceptance|criteria|should (?:return|show|pass|print|output)|must pass|tests? pass|"
                   r"until|verify|expected|expect|so that|the result|output (?:is|should)|it works when|check that)\b")
_SCOPE = re.compile(r"(?i)\b(minimal|only|just|mvp|prototype|quick|simple|small|fully|full|production|complete|polished|"
                    r"edge cases?|error states?|go beyond|ambitious|step by step|first|one file|no more than|at most)\b")
_BUILD = re.compile(r"(?i)\b(build|create|make|add|implement|write|design|generate|set up|setup)\b")
_BUG = re.compile(r"(?i)\b(bug|error|broken|crash\w*|fails?|failing|not working|doesn'?t work|issue|wrong)\b")
_SYMPTOM = re.compile(r"(?i)(\"[^\"]{6,}\"|'[^']{6,}'|traceback|exception|\b\d{3}\b|line \d+|\blogs?\b|stack ?trace)")
_SUGGEST = re.compile(r"(?i)\b(can you suggest|could you suggest|suggest (?:some )?(?:changes|improvements)|any ideas|"
                      r"what would you change|how could (?:i|this) be improved)\b")
_NEG = re.compile(r"(?i)\b(don'?t|do not|never|avoid|no more)\b")
_RULE = re.compile(r"(?i)\b(never|always|must|do not|don'?t)\b")
_WHY = re.compile(r"(?i)\b(because|so that|since|why|in order to|the reason|otherwise)\b")
_INSTEAD = re.compile(r"(?i)\b(instead|rather|prefer|use \w+ (?:instead|for))\b")
_SHOUT_WORDS = {"CRITICAL", "IMPORTANT", "MUST", "NEVER", "ALWAYS", "MANDATORY", "REQUIRED", "ABSOLUTELY", "STRICTLY"}

HINTS = {
    "thin-goal": "Thin goal: say what you want, who it is for, and what it is part of. Claude can't see what's in your head.",
    "no-done": "No finish line: add 'Done when…', ideally a check Claude can run (a test, a build, a visible result).",
    "no-scope": "Scope unclear: say how far to go (a minimal first version, or the full feature with empty and error states).",
    "shouting": "Calm the wording: ALL-CAPS and CRITICAL/MUST make newer models over-apply a rule. State it plainly with its reason.",
    "no-reason": "Give the reason behind each rule ('…because the text is read aloud'). Claude applies the why to cases you didn't list.",
    "only-donts": "Say what to do, not only what to avoid: pair each 'don't' with the thing you want instead.",
    "suggest-vs-do": "If you want the change made, say 'change' or 'fix' X. Asking for suggestions gets you suggestions.",
    "bug-no-detail": "For a bug, name the file or screen, the exact error or symptom, and what 'fixed' looks like.",
    "big-paste": "Long paste: point Claude to files by path instead. It can read them, and your prompt stays focused.",
}


def check(prompt: str) -> list[str]:
    """Return hint codes for likely gaps, most important first."""
    text = (prompt or "").strip()
    if not text:
        return []
    words = _WORD.findall(text)
    has_path = bool(_PATHISH.search(text))
    codes = []
    if len(words) < 8 and not has_path:
        codes.append("thin-goal")
    if _BUG.search(text) and not has_path and not _SYMPTOM.search(text):
        codes.append("bug-no-detail")
    if len(words) >= 4 and not _DONE.search(text) and not _BUG.search(text):
        codes.append("no-done")
    if _BUILD.search(text) and not _SCOPE.search(text) and len(words) < 120:
        codes.append("no-scope")
    if _SUGGEST.search(text):
        codes.append("suggest-vs-do")
    shouts = [w for w in re.findall(r"\b[A-Z]{4,}\b", text) if w in _SHOUT_WORDS]
    if len(shouts) >= 1 and sum(1 for w in words if len(w) >= 4 and w.isupper()) >= 2:
        codes.append("shouting")
    if _RULE.search(text) and not _WHY.search(text):
        codes.append("no-reason")
    if len(_NEG.findall(text)) >= 2 and not _INSTEAD.search(text):
        codes.append("only-donts")
    if len(text) > 3000:
        codes.append("big-paste")
    return codes


def hints(prompt: str, limit: int = 4) -> list[str]:
    return [HINTS[c] for c in check(prompt)[:limit]]
