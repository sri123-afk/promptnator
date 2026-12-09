# Project knowledge: one JSON per project, built once

`memory/projects/<name>-<hash>.json` (in the skill folder). Schema: `assets/schema/project.schema.json`.

## How it's built (you rarely need to do anything)

1. **First session in a folder.** The `SessionStart` hook runs `learn`. It does a bounded walk (at most 6000 files
   or 2 seconds) and reads only small manifests: package.json, pyproject, requirements, go.mod, Cargo, pubspec,
   Docker/compose, Makefile, README and the git HEAD/config. It writes the `scan` section.
2. **Every later session.** It only computes a **fingerprint** (top-level names plus manifest mtimes and sizes), which takes a
   few `stat()` calls. If the fingerprint is unchanged, the JSON is reused as-is. If it changed, the project is re-scanned
   and the `knowledge` and `ideas` sections are **kept**.
3. It never scans `$HOME`, the filesystem root or excluded paths, and it never opens `.env`, keys or credential files.

So the whole-project picture is in context from the first message (as the brief), without re-exploring the repo.

## Read it

```bash
$PN project                         # human summary: stack, commands, about, facts, layout, key files, git
$PN project --section commands --json
$PN project --section knowledge --json
$PN projects                        # every known project
```

Before exploring an unfamiliar repo with grep/Read, check `$PN project`. It often answers
"how do I run this / what stack / where's the entry point" for free.

## Add knowledge as you work (this is what makes it valuable)

The scan finds *what* is there. The facts record *why*, which no scan can find. Add one when you learn
something a future chat would otherwise rediscover the hard way:

```bash
$PN know add --kind decision     "Neon Auth over Clerk: already on Neon, one bill"
$PN know add --kind convention   "API routes return {data, error}; never throw to client"
$PN know add --kind gotcha       "Run migrations on a branch first; main is prod"
$PN know add --kind architecture "Edge fn -> queue -> worker; worker owns all DB writes"
$PN know add --kind todo         "Rate limit /api/upload before launch"
$PN know list | $PN know remove <id>
```

One sentence per fact, specific and durable. No secrets, no ephemeral state ("tests failing right now").
Gotchas and decisions are shown first in the brief.

## Refresh

`$PN learn --force` only if the user asks, or after a big stack change the fingerprint can't see
(for example, a dependency added in a nested workspace).
