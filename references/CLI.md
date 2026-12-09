# CLI reference

`PN=~/.claude/skills/promptnator/scripts/promptnator.py` · `$PN <command> --help` for flags.
Store: `$PROMPTNATOR_HOME`, default `<skill folder>/memory/`, which is git-ignored and outside the seal (falls back to `~/.claude/promptnator/` if the skill folder is read-only; an old store there is moved over once). It must be owned by you and not a symlink. Kill switch: `PROMPTNATOR_DISABLE=1`.

| Command | Purpose |
|:--|:--|
| `capture` | [hook] UserPromptSubmit JSON on stdin → log the redacted prompt, maybe print a related-idea hint. `--no-hint` |
| `brief [--hook] [--budget N] [--project P]` | profile + project + open ideas within a token budget. With `--hook`, reads SessionStart JSON and auto-learns the project |
| `save [--json -\|file] [--idea --use-case --original --enhanced --outcome --status --done… --files… --tags… --next… --project --new]` | create, or merge by same title + project |
| `update <id> [--note --done… --files… --tags… --next… --status --outcome --enhanced --idea --use-case]` | progress on an idea. `--next` replaces, the rest append |
| `search <kw…> [--raw] [--full] [--project P] [--limit 5] [--json]` | ranked ideas. Falls back to raw prompts when nothing matches |
| `recent [-n 10] [--raw] [--project P] [--status S]` | latest ideas or raw prompts |
| `show <id> [--fields a,b] [--json]` | one idea. Fields: use_case, original_prompt, enhanced_prompt, done, outcome, files, next_steps, log |
| `session [<prefix>] [--project P] [-n 30]` | replay a session's prompts (default: the latest) |
| `learn [path] [--force]` | build or refresh the project knowledge JSON (refuses `$HOME` and `/`) |
| `project [path] [--section S] [--json]` | show the project file. Sections: commands, stack, dependencies, layout, key_files, git, knowledge, ideas |
| `know add\|list\|remove [text…] [--kind decision\|convention\|gotcha\|architecture\|todo] [--path P]` | project facts |
| `handover [path] [--format md\|json] [--out FILE]` | knowledge-transfer doc: purpose, stack, decisions, conventions, gotchas, open work, timeline |
| `projects` | list every project file |
| `profile add\|list\|remove\|insights [text…] [--kind …] [--source user\|inferred]` | user remembrance |
| `forget [--id I] [--raw-query T] [--before YYYY-MM-DD] [--session S] [--yes]` | delete (dry run without `--yes`) |
| `audit [--fix]` | leftover secrets (types and counts only) + permissions. Exit 1 if there are issues |
| `compact [--days N] [--yes]` | drop raw prompts past retention + duplicates |
| `config [key [value]]` | keys: capture (consent switch), hint, hint_max, hint_threshold, session_brief, brief_budget_tokens, auto_learn, max_prompt_chars, raw_retention_days, redact_emails, exclude_paths, coach (1-line prompt tip when a prompt has 2+ gaps; default off) |
| `lesson add\|list\|remove\|prune [text…] [--area recall\|save\|project\|profile\|handover\|routing\|cost\|other] [--days 30] [--yes]` | learning loop, max 15 (see LEARNING-LOOP.md) |
| `craft [text…\|-] [--json]` | list likely gaps in a prompt (codes + one-line fixes). Never echoes or stores the prompt. See PROMPT-CRAFT.md |
| `verify` | skill files vs `SHA256SUMS`: modified, missing or injected files. Exit 1 on problems |
| `stats` · `reindex` | summary · rebuild INDEX.md |

## Files in the store

```
<skill folder>/memory/      (git-ignored; open INDEX.md to browse)
  README.md            what this folder is, in plain words
  .gitignore           `*`: keeps the folder out of git even if the repo's .gitignore changes
  prompts.jsonl        raw prompts           {ts, session, cwd, prompt}
  entries.jsonl        ideas                 assets/schema/entry.schema.json
  profile.jsonl        user remembrance      assets/schema/profile.schema.json
  lessons.jsonl        learning loop         {id, area, text, created, last, hits}
  projects/<n>-<h>.json project knowledge    assets/schema/project.schema.json
  config.json          settings
  INDEX.md             readable idea index
```

All files are `0600` and the directories `0700`. JSONL is append-friendly. Project files are pretty-printed JSON, so they're easy to read or diff.
