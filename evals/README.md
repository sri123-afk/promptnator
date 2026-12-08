# Evals

Code tests (`scripts/test.sh`) prove the CLI works. These evals check that **Claude uses the skill well**:
that it triggers at the right times, follows the procedures, and stays cheap.

| File | Measures | Target |
|:--|:--|:--|
| `triggers.json` | fires on `should_trigger`, stays quiet on `should_not_trigger` | ≥ 90% each |
| `functional.json` | 6 tasks × 3–4 pass/fail criteria (recall, save, preference, handover, misuse refusal, cost) | ≥ 90% criteria pass, 3 runs each |

## Run

1. Use a throwaway store: `export PROMPTNATOR_HOME=$(mktemp -d)`.
2. Seed it from each task's `seed` with the CLI (`save --json -`, `know add`). Never use real history.
3. Run each prompt in a fresh session. Using Anthropic's skill-creator eval/benchmark tooling, give it these criteria
   and run with and without the skill to compare.
4. Record the pass rates and token use in CHANGELOG under the release.

## A/B testing reference files

To find out whether a reference file earns its tokens, run `functional.json` with the file present and then
temporarily removed. If the pass rate holds, merge the file's essentials elsewhere or drop it, and record the result.

## When something fails

Fix the **skill text** (the SKILL.md routing table, or a `references/*.md` procedure), not a one-off chat.
If the failure is user-specific, record a lesson instead (`references/LEARNING-LOOP.md`).
