# Contributing

## Setup

```bash
git clone https://github.com/sri123-afk/promptnator.git && cd promptnator
scripts/test.sh                 # Python ≥ 3.9, no dependencies to install
```

Tests run against a throwaway `PROMPTNATOR_HOME` and never touch your real store.
To experiment by hand: `PROMPTNATOR_HOME=$(mktemp -d) scripts/promptnator.py ...`.

## Where changes go

| Change | File | Also update |
|:--|:--|:--|
| New command | `scripts/promptnator.py` (a `cmd_*` + its parser) | `references/CLI.md`, a test |
| New stored field | the relevant `pn_*` module | `assets/schema/*.json`, CHANGELOG |
| New secret pattern | `pn_security.SECRET_PATTERNS` | a sample in `SecurityTests`, the T1 row in `references/SECURITY.md` |
| New stack detection | `pn_project.STACK_HINTS` / `scan` | a test with a fixture manifest |
| Claude behaviour | `SKILL.md` (routing) or `references/<MODE>.md` (procedure) | keep SKILL.md short; the detail belongs in references |

## Rules

1. **Stdlib only.** No third-party imports. That's what keeps installation zero-step and the supply chain empty.
2. **No network calls**, ever.
3. **Writes** go through `pn_store.write_text` / `append_jsonl`, under `pn_store.locked()` for read-modify-write.
4. **Echoes into context** go through `pn_security.sanitize_for_context` and carry a length cap.
5. **Hooks fail open**: catch, report only the exception type, exit 0.
6. **Backward compatible reads**: old records may lack new fields, so use `.get(key, default)`.
7. **Every behaviour change has a test.** A security change has a negative test, proving the bad case is blocked.
8. **Guardrails are not negotiable.** `tests/test_guardrails.py` blocks network, exec, downloaders, persistence and hidden payloads.
   A change that needs one of these is out of scope for this project (see ACCEPTABLE-USE.md). Don't edit the guardrails to get it through.
9. **Seal after changes.** Local edits break `SHA256SUMS`. Run `scripts/release.sh` before installing your build.

## Style

- Python: type hints, f-strings, functions under ~60 lines, no global mutable state besides constants.
- Docs: plain sentences, tables for reference material, and a code block for every command a reader must run.
- Commits: imperative mood ("Add handover command"), one logical change each.

## Pull request checklist

- [ ] `scripts/test.sh` passes
- [ ] Docs and schema updated where the table above says so
- [ ] CHANGELOG entry under "Unreleased"
- [ ] No secrets, personal data or real prompt history in fixtures
