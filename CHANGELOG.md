# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [1.4.1] - 2026-12-10

### Added
- Demo GIF (`assets/demo/promptnator-demo.gif`) at the top of the README: recall, prompt craft and save with `/promptnator`.
- Guardrail test that walks every shipped GIF block by block and fails on comments, non-loop application blocks or bytes after the trailer.

### Removed
- `tests/`, `evals/` and `scripts/test.sh`. `scripts/release.sh` now only seals and verifies. Docs no longer claim guardrail tests enforce the no-network / no-exec rules.
- Releases v1.3.0 and v1.4.0 and their tags.

### Fixed
- **Security:** secret assignments with a prefixed name (`GITHUB_TOKEN=…`, `OPENAI_API_KEY=…`, `DATABASE_PASSWORD=…`, `AWS_SECRET_ACCESS_KEY=…`) and JSON-style keys (`"password": "…"`) were written to the local prompt log unredacted. The `assignment` pattern now matches them. Run `$PN audit --fix` to redact entries already stored.
- README header and info table said v1.3.0; they now say v1.4.0.

## [1.4.0] - 2026-12-09

### Changed
- **The store now lives in `memory/` inside the skill folder**, so you can open it next to the skill (start with `memory/INDEX.md`), with no hidden `~/.claude` folder to dig through. It's git-ignored twice (the root `.gitignore` and a self-ignoring `memory/.gitignore`), excluded from `SHA256SUMS`, `verify` and the release zip, and has a plain-language README. Existing `~/.claude/promptnator/` stores are **moved** there automatically on first run. `install.sh` carries `memory/` across when you reinstall from another folder, and `uninstall.sh` finds it there. `PROMPTNATOR_HOME` still overrides the location. A read-only skill folder falls back to the old location (ADR-011, threat T17).

### Added
- **Prompt craft**: `/promptnator make this prompt better …` rewrites a prompt so Claude gets it the first time. `references/PROMPT-CRAFT.md` covers the 16 difficulties people hit most (vague goal, no "done when", unclear scope, ALL-CAPS rules, rules without reasons, don'ts with no do's, "suggest" vs "change", bug reports without detail, pasted files, over-prescribed steps, context rot, unattended runs, and more), each with its fix and a rewrite template. Sources: Anthropic's prompting and Claude Code best practices, plus 2025-26 practitioner reports (ADR-012).
- `craft` command (`pn_craft.py`): local gap checker that prints codes and one-line fixes, and never echoes or stores the prompt.
- `coach` config (default off): one calm prompt-craft tip from the capture hook when a typed prompt has two or more gaps.
- The SAVE.md enhanced-prompt rubric now covers scope, a runnable "done when", and reasons for constraints. New EXAMPLES.md case "Improving a prompt". New trigger and functional evals.

## [1.3.0] - 2026-12-08: first public release

### Added
- Skill-authoring best practice, enforced: the description now has triggers, negative triggers ("Do NOT use for…") and an outcome (920/1024 chars). There's a "Not for" section and a section on working with other skills.
- Learning loop: `lesson add|list|remove|prune`. At most 15 lessons of 200 chars each, reinforced on repeat, kept in the private store so the release seal holds (`references/LEARNING-LOOP.md`).
- `references/EXAMPLES.md`: good vs bad enhanced prompt, recall, save, fact, profile, routing and refusal.
- `evals/`: 15 should-trigger and 12 should-not-trigger prompts; 6 functional tasks with 3-4 criteria each.
- `tests/test_skill_structure.py`: SKILL.md ≤ 200 lines, valid frontmatter, all references linked, all named paths exist, references ≤ 150 lines, evals well-formed.
- `scripts/package.sh`: reproducible upload zip with a kebab-case `promptnator/` root.
- SKILL.md `## Output` contract (what the user sees, per mode). Standard frontmatter only: `author`/`version` moved under `metadata`, `compatibility` added. "Works well with" names related skills.
- README "At a glance" card (level, audience, saves, availability, trust, related skills), use cases, activation phrases, FAQ. Informed by a review of public skill catalogues (Collective Brain).

## [1.2.0] - 2026-12-08 (not published)

### Added
- Logo (`assets/brand/`, 512/1024/2048 px), metadata-stripped, at the top of the README.
- Anti-misuse guardrail tests: no network, process spawning or dynamic code in Python; no downloaders, sudo, persistence or `/dev/tcp` in shell; no binaries except clean images; no hidden data in the logo.
- Integrity seal: `SHA256SUMS`, `scripts/verify.sh` (independent shasum check that also flags injected files), and `scripts/release.sh` (release gate). The installer refuses modified copies. `verify` command; `audit` reports tampering.
- Store protections: refuses a symlinked store or one owned by another user. Kill switch `PROMPTNATOR_DISABLE=1`; consent switch `config capture false`.
- `ACCEPTABLE-USE.md`, a top-level `SECURITY.md` policy, SKILL.md principle 8 (refuse misuse), threats T12-T16.
- Name and logo rights notice in NOTICE.md.

## [1.1.0] - 2026-12-08

### Changed
- One user-facing command: `/promptnator [plain words]`. Claude routes the intent (recall, save, remember, project, handover, forget, audit), and a bare `/promptnator` saves unsaved work and then shows the brief (ADR-008).
- Author and ownership set to Sri Harish Murugesu (LICENSE, README, NOTICE, MAINTAINING, SKILL.md).

## [1.0.0] - 2026-12-08

### Added
- Automatic prompt capture (`UserPromptSubmit` hook) with redaction, deduplication and truncation.
- Curated idea records with an enhanced (reusable) prompt, steps, outcome, files, next steps and a progress log. Saving the same title merges into the existing record.
- Related-idea hints per prompt (score threshold, at most 2 lines).
- Session brief (`SessionStart` hook) with a token budget: profile, project and open ideas.
- Project knowledge JSON: one bounded scan per project, fingerprint refresh, and decision/convention/gotcha/architecture/todo facts.
- User profile (preference, stack, style, goal, context, avoid) and computed insights.
- `handover` command: a Markdown or JSON knowledge-transfer document.
- Security: 16 secret-pattern families, owner-only storage, `flock` locking, context sanitising, `audit [--fix]`, `forget`, `compact`, `exclude_paths`.
- JSON Schemas, templates, `install.sh` / `uninstall.sh` / `test.sh`, and a 16-test suite.

### Changed (from the 0.1 prototype)
- Split the single script into `pn_store`, `pn_security`, `pn_search`, `pn_project`, `pn_profile` and `pn_render`.
- Split SKILL.md into a router plus `references/` mode documents.
- Fixed: re-saving an idea no longer resets its status to `active`.
