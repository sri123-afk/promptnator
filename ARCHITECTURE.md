# Architecture

_Original design: Sri Harish Murugesu._

This document explains **what Promptnator is built to do, how the parts fit together, and why
each major decision was made**. It is written so that someone other than the original author can
own, extend or replace it.

## 1. Purpose and scope

**Goal:** make AI-assisted work continuous across chats, sessions and people.

**In scope**
- Capture every user prompt automatically.
- Keep a curated record per idea: intent, a reusable enhanced prompt, steps, outcome, next steps.
- Build a per-project knowledge file once, then keep it current cheaply.
- Remember stable user preferences.
- Produce a handover document for knowledge transfer.
- Do all of the above locally, privately and within a token budget.

**Out of scope (deliberately)**
- Semantic/vector search. It would need dependencies or a network; see ADR-004.
- Multi-user sync or a server. The store is per OS user; share by exporting a `handover`.
- Capturing Claude's responses or tool output. Only user intent and curated summaries are kept.

## 2. Components

| Module | Responsibility | Depends on |
|:--|:--|:--|
| `SKILL.md` | tells Claude when to use which mode; principles | – |
| `references/*.md` | per-mode procedures, loaded on demand | – |
| `scripts/promptnator.py` | CLI and hook entry points; command orchestration | all `pn_*` |
| `pn_store.py` | paths, config, `0600` atomic writes, `flock` locking, JSONL I/O | – |
| `pn_security.py` | secret redaction, context sanitising, exclusion, permission audit | – |
| `pn_search.py` | tokenising and IDF-weighted ranking | – |
| `pn_project.py` | bounded project scan, fingerprint, facts, idea links | store, security |
| `pn_profile.py` | user profile CRUD; computed insights | store, search |
| `pn_render.py` | compact lines, full records, token-budgeted briefs, INDEX.md | security |
| `pn_craft.py` | prompt gap checks (codes + hints); pure functions, no I/O | – |

Rule: **`pn_security` and `pn_store` have no internal dependencies.** Every write goes through
`pn_store`, and every string that can reach Claude's context goes through `pn_security.sanitize_for_context`.

## 3. Data model

| Store | Format | Written by | Schema |
|:--|:--|:--|:--|
| `prompts.jsonl` | append-only JSONL | `capture` hook | `{ts, session, cwd, prompt}` |
| `entries.jsonl` | JSONL, rewritten atomically | `save`, `update`, `forget` | [entry.schema.json](assets/schema/entry.schema.json) |
| `profile.jsonl` | JSONL | `profile` | [profile.schema.json](assets/schema/profile.schema.json) |
| `projects/<name>-<hash>.json` | pretty JSON | `learn`, `know`, `save` | [project.schema.json](assets/schema/project.schema.json) |
| `config.json` | JSON | `config` | [config.default.json](assets/templates/config.default.json) |
| `INDEX.md` | Markdown | every idea write | derived. Never edit it |

All of these live in `<skill folder>/memory/` (ADR-011), or in `$PROMPTNATOR_HOME` if that is set.

Identifiers: `p-YYYYMMDD-xxxx` (idea), `k-…` (project fact), `u-…` (profile item). Commands accept a
unique suffix of an id.

## 4. Runtime flows

**Prompt capture** (`UserPromptSubmit`, timeout 5 s): read the hook JSON → skip if the folder is excluded →
truncate → redact → dedupe against the last record → append. Then rank saved ideas against the prompt, and if the score is
≥ threshold with ≥ 2 shared keywords, print at most `hint_max` sanitised lines labelled as data.

**Session start** (`SessionStart`, timeout 10 s): if the folder is scannable and has no project file → full bounded scan
(at most 6000 files or 2 s). Otherwise compare fingerprints (a handful of `stat()` calls) and re-scan only if changed, keeping
facts and ideas. Then print a brief, filled in priority order up to `brief_budget_tokens`.

**Save / update:** validate → redact every text field → under lock, merge by (title, project) or append →
rewrite atomically → regenerate INDEX.md → link the idea id into the project file.

**Handover:** join the project file and that project's ideas → render Markdown or JSON → write only
to the path the user gives.

## 5. Architecture decision records

**ADR-001: Local plain files, not a database.**
*Context:* it must work on any developer machine with zero setup, and stay inspectable and diffable.
*Decision:* JSONL for append-heavy stores, pretty JSON for project files.
*Consequences:* no server and no dependency. Full rewrites cost O(n), which is fine up to tens of thousands of records. Past that, see §7.

**ADR-002: Hooks for capture, the skill for curation.**
*Context:* a model forgets to log reliably; a hook never does. A hook can't judge what matters.
*Decision:* hooks capture raw prompts and print briefs. Claude, guided by the skill, writes the curated records.
*Consequences:* the raw history is complete even if curation lapses. The curated record's quality depends on the SKILL/SAVE rubric.

**ADR-003: Scan each project once, refresh by fingerprint.**
*Context:* re-exploring a repo every chat wastes thousands of tokens and seconds.
*Decision:* one bounded scan, written to JSON. Later sessions compare a cheap fingerprint of top-level names and manifest mtimes.
*Consequences:* near-zero steady-state cost. It can miss changes nested below the top level that don't touch a root manifest; `learn --force` covers that.

**ADR-004: Keyword ranking, not embeddings.**
*Context:* embeddings need a model download or an API call, which conflicts with ADR-001 and the no-network rule.
*Decision:* IDF-weighted token overlap, with prefix matching and a phrase bonus. Titles and tags are weighted double.
*Consequences:* fast and transparent. Synonyms are missed. The skill tells Claude to retry with synonyms or `--raw`.

**ADR-005: Redact at write time; sanitise at read time.**
*Context:* the store holds raw user input and is replayed into the model's context.
*Decision:* redact before any disk write, then sanitise and label every echo. `audit` backstops leftovers.
*Consequences:* secrets never reach disk in known formats. Unknown formats can; that's documented in SECURITY.md.

**ADR-006: Router SKILL.md with on-demand references.**
*Context:* skill text costs tokens every time it triggers.
*Decision:* SKILL.md holds only the modes, principles and routing, and each mode's procedure lives in `references/` (the pattern used by graphify and pre-production-security-audit).
*Consequences:* a cheap trigger, at the cost of one extra file read per mode.

**ADR-008: One user-facing command.**
*Context:* subcommands, flags and ids are friction. Users forget them, and that stops them using the memory at all.
*Decision:* users type only `/promptnator [plain words]`. SKILL.md holds an intent-routing table and Claude runs the CLI. A bare `/promptnator` means "save if unsaved, then brief".
*Consequences:* near-zero learning curve. Routing quality depends on the table in SKILL.md, so extend the table, not the user's vocabulary.

**ADR-009: Lessons live in the store, capped.**
*Context:* skills improve fastest from real misses, but a growing learnings file becomes its own context tax, and editing sealed skill files would break the release seal.
*Decision:* `lessons.jsonl` in the private store, at most 15 lessons of 200 chars, reinforced on repeat, pruned when stale. Lessons that hold for every user graduate into `references/` through a normal release.
*Consequences:* per-user improvement with bounded cost. Shared improvements still go through review and the seal.

**ADR-010: Structure is tested, not just documented.**
*Context:* skills drift into thousand-line files and their triggering degrades.
*Decision:* `tests/test_skill_structure.py` enforces the line limits, description shape and length, link integrity and eval shape. `evals/` defines the trigger and functional targets.
*Consequences:* a change that bloats SKILL.md or breaks the description fails the release gate.
*Superseded in 1.4.1:* `tests/` and `evals/` were removed; the limits are now kept by review.

**ADR-011: The store lives in the skill folder, git-ignored.**
*Context:* `~/.claude/promptnator/` is a hidden folder. Non-technical users couldn't find their own memory without asking Claude to search for it.
*Decision:* the default store is `<skill folder>/memory/` (symlink-resolved). It is ignored by the root `.gitignore` and by a self-ignoring `memory/.gitignore`, excluded from `SHA256SUMS`, `verify.sh` and `package.sh`, and has a plain-language README. A legacy store is **moved** (not copied) once. `install.sh` carries `memory/` across when it re-links to a new folder. A read-only skill folder falls back to the legacy path.
*Consequences:* the user sees their memory next to the skill. Deleting the skill folder now deletes the memory too (documented). Folder location matters for cloud sync (SECURITY.md T17).

**ADR-012: Prompt craft is a mode plus a pure checker.**
*Context:* the most common reason a saved idea needed redoing was a weak prompt: no goal, no "done when", shouted rules.
*Decision:* `references/PROMPT-CRAFT.md` holds the checklist, drawn from Anthropic's guidance and practitioner reports. `pn_craft` flags gaps with regexes and never echoes or stores the prompt. Coaching from the capture hook is opt-in (`coach`).
*Consequences:* cheap and deterministic, with false positives possible. The checker suggests; Claude decides and rewrites.

**ADR-007: Hooks fail open.**
*Context:* a memory tool must never block the developer.
*Decision:* hooks catch every exception, print only the error type to stderr, and exit 0.
*Consequences:* a broken store degrades to "no memory", never to "can't work". Run `audit` or `stats` to diagnose it.

## 6. Quality attributes

| Attribute | Mechanism | Verified by |
|:--|:--|:--|
| Privacy | redaction, `0600`/`0700`, exclusions, `forget` | `SecurityTests`, `AuditTests`, `test_store_is_private` |
| Integrity | `flock` + atomic rename | design; concurrent hooks |
| Availability | fail-open hooks, timeouts | `test_capture_logs_redacted_and_never_fails` |
| Cost | budgets, caps, one-time scan | `test_budget_is_respected`, `test_learn_once_then_cached` |
| Portability | stdlib only, POSIX | runs on the system `python3` |

## 7. Known limits and extension points

- **Scale:** past ~50k ideas, move `entries.jsonl` to SQLite behind `pn_store` (the interface is already isolated).
- **Search quality:** swap `pn_search.rank` for an embedding ranker behind the same signature, if the no-network rule is relaxed.
- **Windows:** `fcntl` is optional (writes go unlocked) and `chmod` is best effort. It's untested there.
- **Team sharing:** today a project's knowledge is shared via `handover --format json`. A future `import` command is the natural counterpart.
