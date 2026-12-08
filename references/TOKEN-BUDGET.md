# Token budget: keep memory cheap

Memory that floods context costs more than it saves. Every surface here has a hard cap.

## Built-in costs

| Surface | When | Cap |
|:--|:--|:--|
| Session brief | once per session (hook) | `brief_budget_tokens` (300). Filled in priority order: profile, then project, then open ideas here, then elsewhere. Lines past the cap are dropped |
| Related-idea hint | per prompt, only when the score ≥ 0.34 **and** ≥ 2 keywords match | `hint_max` lines (2), ~25 tokens each |
| Project scan | **once per project**, then a cost-free fingerprint check | 0 tokens. It runs in the hook, and only the summary lines reach context |
| `search` | on demand | 1 line per hit, `--limit 5` default. `--full` adds 2 lines |
| `show --fields a,b` | on demand | only the named sections |
| Stored prompt | write time | truncated at `max_prompt_chars` (8000) |
| SKILL.md | on trigger | router only. Mode files load on demand (this is the `/graphify` and `/pre-production-security-audit` pattern) |

## Rules for Claude

1. **Use what's already in context first.** The brief and hints are free; don't re-query what they already say.
2. **Cheapest command that answers.** `search` → `show --fields` → `show`. Never `cat` a `.jsonl` or a project JSON.
3. **Project questions:** `$PN project` (~150 tokens) before exploring the repo with Grep/Read (thousands).
4. **Reuse the enhanced prompt** instead of re-deriving requirements through long back-and-forth.
5. **Save summaries, not transcripts.** `done` holds steps, not logs. `outcome` is one or two sentences.
6. **Read one mode file per task.** Don't load SECURITY.md to do a recall.

## Tuning

```bash
$PN config brief_budget_tokens 150   # leaner sessions
$PN config session_brief false       # no brief (still captures prompts)
$PN config hint false                # no per-prompt hints
$PN config hint_threshold 0.5        # fewer, stronger hints
$PN config auto_learn false          # don't scan new projects automatically ($PN learn by hand)
$PN compact --yes                    # shrink raw history
```
