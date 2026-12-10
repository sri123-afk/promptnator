<p align="center">
  <img src="assets/brand/promptnator-logo-512.png" alt="Promptnator: memory system for AI prompts" width="320">
</p>

<h1 align="center">Promptnator</h1>

<p align="center"><b>Memory for Claude Code that outlives the chat and the developer.</b><br>
<sub>Created by Sri Harish Murugesu · v1.4.0</sub></p>

Promptnator records what was asked, what was meant, what was done and why. It keeps that record
per project and per user, so a new chat, a teammate or a successor can pick the work up without starting from zero.

<p align="center">
  <img src="assets/demo/promptnator-demo.gif" alt="Demo: /promptnator recalls earlier work, improves a prompt, then saves the idea" width="760">
</p>

| Author | Version | License | Runtime | Dependencies | Network |
|:--|:--|:--|:--|:--|:--|
| Sri Harish Murugesu | 1.4.0 | MIT | Python ≥ 3.9 (macOS, Linux) | none (stdlib only) | none |

---

## At a glance

| | |
|:--|:--|
| **Level** | Beginner: one command, `/promptnator` |
| **Who it's for** | developers and teams using Claude Code who switch chats often, revisit ideas, or hand work over |
| **Saves** | re-explaining context at the start of every chat, and rebuilding a lost prompt from memory |
| **Available in** | Claude Code (full: hooks, brief, auto-capture) · Claude.ai / Desktop upload (recall and save within a conversation) |
| **Trust** | stdlib-only, no network · guardrail tests block network, exec, downloaders and hidden payloads · `SHA256SUMS` seal · secrets redacted before writing · MIT |
| **Works well with** | graphify · qa-report-humanizer · qa-test-planning · pre-production-security-audit |

**Use cases**
- Resume yesterday's half-finished feature in a new chat without re-explaining it.
- Check "have I built this before?" before starting an idea, and reuse the enhanced prompt.
- Keep project decisions and gotchas where every future chat sees them.
- Hand a project to a teammate with one document that explains what was being built and why.

**Say this to activate:** `/promptnator` · "have I done this before?" · "continue where we left off" · "remember that I…" · "write a handover"

**In one line:** start every Claude Code chat already knowing what you built, why, and what's next, and hand it all
to the next person in one command.

## Why it exists

AI-assisted work loses its context in three places:

1. **Context resets.** A long chat compacts, or a new chat starts, and the reasoning behind earlier work is gone.
2. **Repeated ideas.** The same request gets re-explained from scratch, with different results each time.
3. **People leave.** When the person who drove the work moves on, their intent, decisions and dead ends leave with them.

Promptnator turns each of these into a durable, searchable record:

| Problem | What Promptnator keeps | How it comes back |
|:--|:--|:--|
| Context resets | every prompt typed, plus a curated record per idea | session brief, `search`, `show` |
| Repeated ideas | an **enhanced prompt**: a self-contained, reusable spec of the request | automatic "related idea" hint |
| People leave | project decisions, conventions, gotchas, open work, timeline | `handover` document |

## How it works

```
 you type a prompt ──► UserPromptSubmit hook ──► prompts.jsonl (redacted)
                                         └──► "related saved idea" hint (≤2 lines)

 session starts ──► SessionStart hook ──► first visit: scan project once ──► projects/<name>.json
                                    └──► brief (≤300 tokens): profile · project · open ideas

 work reaches a milestone ──► Claude saves the idea ──► entries.jsonl ──► INDEX.md
                       └──► decisions / gotchas ──► projects/<name>.json
                       └──► lasting preferences ──► profile.jsonl

 someone takes over ──► promptnator.py handover ──► HANDOVER.md (purpose, decisions, open work, timeline)
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the design and the decisions behind it.

## Install

```bash
git clone https://github.com/sri123-afk/promptnator.git ~/tools/promptnator      # or copy the folder anywhere
~/tools/promptnator/scripts/verify.sh           # optional: the installer runs this too
~/tools/promptnator/scripts/install.sh          # verifies integrity, links the skill, registers 2 hooks
```

The installer **refuses a modified copy**: every file is checked against the release's `SHA256SUMS`.

Then start a new Claude Code session. Options:

- `scripts/install.sh --no-hooks`: skill only. No auto-capture and no session brief.
- `scripts/uninstall.sh`: removes the hooks and the link but keeps the data. Add `--purge` to delete the data (it asks first).
- Manual setup: merge [assets/templates/hooks.settings.json](assets/templates/hooks.settings.json) into `~/.claude/settings.json`.

## Use: one command

Type **`/promptnator`** in Claude Code. That's the only thing to remember. Add plain words if you like,
and Claude works out the rest:

| You type | What happens |
|:--|:--|
| `/promptnator` | saves this chat's work if it isn't saved, then shows your profile, this project and your open ideas |
| `/promptnator neon auth` | finds what you did before on that topic |
| `/promptnator continue` | resumes your latest open idea from its next steps |
| `/promptnator save` | records this chat's idea with a reusable enhanced prompt |
| `/promptnator I prefer short answers` | remembers it for every future chat |
| `/promptnator we chose Postgres for joins` | records a project decision |
| `/promptnator handover` | writes a knowledge-transfer document for whoever comes next |
| `/promptnator make this prompt better: …` | rewrites it so Claude gets it first time (goal, scope, done when) and offers to save it |
| `/promptnator forget the acme prompts` | shows what would be deleted, and deletes only after you confirm |

Most of the time you don't even need the command: prompts are captured automatically, related past work is surfaced
automatically, and each session starts with a short brief.

The CLI behind it (for scripts and maintainers) is documented in [references/CLI.md](references/CLI.md).

## Repository layout

```
SKILL.md                 entry point Claude loads: modes, principles, routing (kept short)
references/              loaded on demand, one per mode
  RECALL.md              finding earlier work
  SAVE.md                recording ideas and the enhanced-prompt rubric
  PROJECT-KNOWLEDGE.md   one-time project scan + recorded facts
  PROFILE.md             user remembrance
  HANDOVER.md            knowledge transfer to other people
  SECURITY.md            threat model and privacy controls
  TOKEN-BUDGET.md        context-cost rules and tuning
  LEARNING-LOOP.md       capped self-improvement lessons
  EXAMPLES.md            good vs bad: enhanced prompt, recall, save, refusal, prompt fix
  PROMPT-CRAFT.md        the prompting mistakes people make most, and the fix for each
  CLI.md                 command reference
evals/                   trigger evals (should / shouldn't fire) + functional evals (3-5 criteria per task)
assets/
  schema/                JSON Schemas for every stored record
  templates/             entry template, default config, hook snippet
scripts/
  promptnator.py         CLI entry point (commands + hooks)
  pn_store.py            storage: paths, config, locking, owner-only atomic writes
  pn_security.py         redaction, context sanitising, permission checks
  pn_search.py           dependency-free ranking
  pn_project.py          project scan, fingerprint, facts
  pn_profile.py          user profile and insights
  pn_render.py           compact output, budgets, INDEX.md
  pn_craft.py            prompt gap checker (vague goal, no done-when, CAPS, …)
  install.sh · uninstall.sh · test.sh · verify.sh (tamper check) · release.sh (release gate) · package.sh (upload zip)
assets/brand/            logo (metadata-stripped PNG/JPEG, 512 / 1024 / 2048 px)
memory/                  YOUR private store (created on first run, git-ignored, never shipped)
tests/                   functional suite + anti-misuse guardrails + skill-structure lint
SHA256SUMS               integrity seal of every shipped file
ARCHITECTURE.md · CONTRIBUTING.md · MAINTAINING.md · CHANGELOG.md · SECURITY.md · ACCEPTABLE-USE.md · LICENSE · NOTICE.md
```

## Quality: measured, not guessed

- `SKILL.md` is a 145-line table of contents (the limit is 200). Detail loads from `references/` only when needed.
- The description states the triggers, the cases where it must **not** fire, and the outcome, in 963 characters (the limit is 1024).
- `tests/test_skill_structure.py` keeps it that way. `evals/` holds the trigger and functional evals with ≥ 90% targets.
- A **learning loop** (at most 15 lessons, pruned) lets the skill improve from real misses without bloating context.

## Safe by design

Promptnator is built so it can't easily be turned into spyware or malware. Automated guardrail tests fail
the release if anyone adds network access, code execution, downloaders, persistence or hidden payloads.
The store refuses to work when it's shared or redirected. Each release is sealed with checksums. You can always
see that it's running and switch it off with `PROMPTNATOR_DISABLE=1`. See [ACCEPTABLE-USE.md](ACCEPTABLE-USE.md)
and [SECURITY.md](SECURITY.md).

## Data and privacy

All data stays on the machine, in the **`memory/` folder inside the Promptnator folder** (directory `0700`, files `0600`).
You can open it like any other folder; start with `memory/INDEX.md`. It's **git-ignored twice** (the repo's `.gitignore` and
a `memory/.gitignore` inside it), and it's never sealed into `SHA256SUMS` or put in a release zip, so it stays yours.
If you used an older version, your store in `~/.claude/promptnator/` is moved here automatically the first time Promptnator runs.
Reinstalling from a different folder brings `memory/` along with it. Keep the Promptnator folder out of cloud-synced folders
if you don't want your prompts synced. Secrets are redacted
**before** anything is written. The tool never makes a network call. Folders can be excluded entirely, and any record can be
deleted. Read [references/SECURITY.md](references/SECURITY.md) before using it on regulated or client work.

## Ownership and continuity

This project is designed to be handed over. [MAINTAINING.md](MAINTAINING.md) covers ownership, the release
process, operational runbooks and the handover checklist. [CONTRIBUTING.md](CONTRIBUTING.md) covers how to change it
safely.

## FAQ

**Does it send my prompts anywhere?** No. There's no network code, and a guardrail test fails the release if any is added.

**What if I paste an API key?** It's redacted before anything is written. `audit` double-checks. Rotate the key anyway.

**Will it slow Claude down or eat my context?** The brief is capped at 300 tokens and hints at 2 lines. SKILL.md is a short router, and everything else loads only on demand.

**How do I turn it off?** `PROMPTNATOR_DISABLE=1` for everything, `config capture false` to stop logging, or `scripts/uninstall.sh`.

**Can my team share it?** Each person keeps a private store. Share knowledge through `handover` (Markdown or JSON), not by sharing the store, which the tool refuses to do.

## License

MIT © 2026 Sri Harish Murugesu, see [LICENSE](LICENSE). The Promptnator name and logo are **not** covered by the MIT grant; see [NOTICE.md](NOTICE.md). Third-party acknowledgements are in [NOTICE.md](NOTICE.md).
