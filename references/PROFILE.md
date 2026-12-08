# User remembrance

`profile.jsonl` holds who the user is and how they like to work. Its items lead every session brief, so
a new chat starts already knowing them. Schema: `assets/schema/profile.schema.json`.

## Kinds

| kind | example |
|:--|:--|
| `preference` | "Wants a plan before large refactors" |
| `stack` | "Default backend: Neon Postgres + Next.js" |
| `style` | "Short answers; no emojis in docs" |
| `goal` | "Shipping a QA SaaS by Q1 2027" |
| `context` | "Works in VS Code on macOS" |
| `avoid` | "Never commit to main directly" (shown first in the brief) |

## When to add

- The user states something lasting: "I always…", "I prefer…", "never…", "remember that I…".
- The user corrects you the **same way twice**. Add it with `--source inferred` and tell them in one line.

```bash
$PN profile add --kind style "Prefers short answers with file links"
$PN profile add --kind avoid --source inferred "Don't use Tailwind in this user's projects"
$PN profile list
$PN profile remove <id>
$PN profile insights          # computed from history: top projects, tags, keywords, idea status
```

## Rules

- Store only what the user would be comfortable seeing read back to them. **Never** store health, finances,
  credentials, contact details of others, or anything they called private.
- `insights` is computed on demand and not stored, so it costs nothing until asked.
- When the user asks "what do you know about me", show `profile list` plus `insights`, and offer `profile remove`.
- Duplicates are ignored, case-insensitively. Edit by remove + add.
