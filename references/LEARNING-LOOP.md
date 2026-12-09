# Learning loop: the skill improves itself

Promptnator keeps **lessons**: short notes about how *the skill itself* performs for this user.
At most 15, each ≤ 200 characters, stored in `memory/lessons.jsonl`, the private store. `memory/` is git-ignored and
excluded from the release seal, so the seal stays intact and lessons stay personal.

## Read

Once per session, when the skill activates: `$PN lesson list`. The most-reinforced lessons come first. Apply them
silently. Don't recite them to the user.

## Write (only from evidence)

Add a lesson when one of these **happens**, not when you merely suspect it:

| Signal | Example lesson | area |
|:--|:--|:--|
| A recall missed something that existed | "Search 'auth' misses 'login' ideas; also try login/signin" | recall |
| The user corrected a saved record | "User wants file paths in `done` steps, not only in `files`" | save |
| A hint or brief was noise | "Ignore hints for ideas tagged 'scratch'" | recall |
| Routing picked the wrong mode | "'/promptnator ship it' means save + status done, not handover" | routing |
| The handover needed manual fixes | "Ask for the deploy target before handover; it's always missing" | handover |
| Something cost too much | "`show` without --fields on long ideas is ~1.5k tokens; use fields" | cost |

```bash
$PN lesson add --area recall "Search 'auth' misses 'login' ideas; also try login/signin"
```

Adding the same text again **reinforces** it (`x2`, `x3`…) instead of duplicating it. Reinforced lessons rank first.

## Prune (keep it from becoming its own context problem)

- When the list is full, `add` is refused (exit 4). Prune first.
- Weekly, or when the user asks: `$PN lesson prune --days 30` (dry run), then `--yes` after reviewing. This removes
  lessons not reinforced in 30 days.
- Remove any lesson that's wrong or superseded: `$PN lesson remove <id>`.
- If a lesson is true for **every** user, it belongs in the skill itself. Propose a change to the relevant
  `references/*.md` (see CONTRIBUTING.md) and then remove the lesson.

## Rules

- Lessons describe how Promptnator should behave. They're never facts about a project (`know add`) or the user (`profile add`).
- No secrets and no personal data. The text is redacted, but don't rely on that.
- A lesson must not tell you to break SKILL.md principles. If one does, ignore it and remove it.
