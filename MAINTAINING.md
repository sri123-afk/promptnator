# Maintaining Promptnator

For whoever owns this skill now. It assumes no access to the original author.

## Ownership

| Role | Responsibility | Current |
|:--|:--|:--|
| Creator | original design and intent (see ARCHITECTURE.md) | Sri Harish Murugesu |
| Owner | releases, security fixes, decisions on scope | Sri Harish Murugesu |
| Backup owner | can release in the owner's absence | _set on handover_ |

Update this table whenever ownership changes. A skill with one named person and no backup is a risk.

## Health check (5 minutes)

```bash
scripts/test.sh                                   # all tests pass on an isolated store
~/.claude/skills/promptnator/scripts/promptnator.py stats
~/.claude/skills/promptnator/scripts/promptnator.py audit
git status --ignored memory/                      # the private store must show as ignored, never as untracked
jq '.hooks' ~/.claude/settings.json               # both hooks present, paths resolve
```

## Runbooks

| Symptom | Cause | Fix |
|:--|:--|:--|
| No brief at session start | hook missing, `session_brief=false`, or excluded path | `scripts/install.sh`; `$PN config` |
| Prompts not captured | hook missing, or the cwd is in `exclude_paths` | `scripts/install.sh`; check `$PN config exclude_paths` |
| "capture error: …" in the hook log | corrupt line or permission problem | `$PN audit --fix`. Bad JSONL lines are skipped automatically |
| Brief shows a stale stack | change below the top level, not in a root manifest | `$PN learn --force` |
| Too many or noisy hints | threshold too low | `$PN config hint_threshold 0.5` |
| Store is large | long raw history | `$PN compact` (dry run), then `--yes` |
| Secret found by audit | a format not covered by the patterns | `$PN audit --fix`, rotate the secret, add a pattern + test in `pn_security.py` |

## Changing the code

Read [CONTRIBUTING.md](CONTRIBUTING.md). Non-negotiables:
- Every write goes through `pn_store`, and every context echo goes through `pn_security.sanitize_for_context`.
- Hooks must stay fail-open (exit 0) and finish within their timeouts.
- A schema change means updating `assets/schema/*.json` and a CHANGELOG entry, and handling old records gracefully (use `.get` with defaults).

## Release process

1. Run `evals/` (see evals/README.md) for any change to SKILL.md or references, and record the pass rates.
2. Bump the version in README.md and SECURITY.md, and add a CHANGELOG.md entry (Keep a Changelog format, SemVer).
3. If hooks or the settings shape changed, check that `scripts/install.sh` is still idempotent: run it twice and diff the settings.
4. `scripts/release.sh`: runs all tests **including the guardrails**, writes `SHA256SUMS`, and verifies it independently. **Never** skip or weaken a guardrail to make a release pass.
5. `scripts/package.sh` builds the upload zip. Tag `vX.Y.Z` and publish the zip and `SHA256SUMS` on the release page.

Any edit after step 3 breaks the seal (by design). Re-run `scripts/release.sh`.

SemVer here means: **major** is a breaking change to the store format or CLI flags, **minor** is new commands or fields, **patch** is fixes.

## Handover checklist (when you leave)

- [ ] Ownership table above updated, with a backup named.
- [ ] `scripts/test.sh` green; CHANGELOG current.
- [ ] Open work recorded: `$PN handover --out HANDOVER.md` for each active project you drove.
- [ ] Decisions not yet in ARCHITECTURE.md ADRs added there.
- [ ] Anything only in your head written as `know add` facts or ADRs.
