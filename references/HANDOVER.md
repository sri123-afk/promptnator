# Handover: knowledge transfer to other people

Use this when the user says: "hand this over", "write up what I was building", "onboard X onto this",
"I'm leaving this project", "document the project's history", or "what was the previous developer doing".

## What it produces

`$PN handover` joins the project knowledge file with every idea saved in that project:

1. **What this project is**: the README gist, plus each idea's *use case* in the author's own terms.
2. **Stack and how to run it**: stack, languages, layout, key files, git, and a commands table.
3. **Decisions**: why things are the way they are.
4. **Architecture notes**
5. **Conventions to follow**
6. **Gotchas**: things learned the hard way.
7. **Open work**: active and paused ideas with their next steps, plus todo facts.
8. **Timeline**: each idea in order, with its reusable enhanced prompt, the steps done, the outcome and the files.

```bash
$PN handover                              # print Markdown
$PN handover --out docs/HANDOVER.md       # write a file (only where the user asks)
$PN handover --format json --out handover.json   # machine-readable bundle
$PN handover /path/to/project             # another project
```

## Before generating: fill the gaps (2 minutes, big payoff)

A handover is only as good as the facts recorded. Check `$PN project` and `$PN know list`. If any
section would come out empty, ask the user one short question per gap and record the answers:

- Decisions → "Why X over Y?" → `$PN know add --kind decision "…"`
- Gotchas → "Anything that bit you?" → `$PN know add --kind gotcha "…"`
- Open work → make sure every active idea has `next_steps` (`$PN update <id> --next "…"`)

## Rules

- Write the file only to a path the user names, or show the output in chat. Never commit it on your own.
- Redaction already happened at write time. Still skim the output for client names or personal data the user
  might not want to share, and point them out before the user sends it on.
- The handover describes intent and history. Pair it with the repo's own README and CLAUDE.md, don't replace them.
