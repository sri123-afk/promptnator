# Save and continue: the curated idea record

## When

- A task reaches its end or a real milestone: something works, a decision is made, or a deliverable exists.
- The user says "save this", "remember this prompt" or "note this down".
- A long task pauses. Save so the next chat can resume it.

Skip greetings, one-line questions, typo fixes and anything with no reusable intent.

## The enhanced prompt (the most valuable field)

Rewrite what the user asked for as **one self-contained prompt** that would reproduce the work in
a fresh chat with no history. Include:

1. **Goal**: what to build, write or decide, and for whom.
2. **Inputs**: files, data, links and accounts involved. Name them, never paste secrets.
3. **Constraints**: stack, style, limits, and things the user explicitly rejected.
4. **Scope**: minimal first version, or the full feature with edge and error states.
5. **Done when**: the acceptance criteria the user actually cared about, ideally a check Claude can run.
6. **Corrections**: fold in every clarification the user gave mid-chat.

Give each constraint its reason, in calm words (no CAPS or CRITICAL). Run `$PN craft -` on your draft to catch gaps.
The full checklist and template are in `references/PROMPT-CRAFT.md`.

Test: could someone else paste it and get the same result? If not, add what's missing.
Keep it under ~200 words.

## Create

```bash
$PN save --json - <<'EOF'
{
  "idea": "Short title, 3-8 words",
  "use_case": "What the user is trying to achieve and why",
  "original_prompt": "User's words, verbatim or lightly trimmed",
  "enhanced_prompt": "Self-contained rewrite (see above)",
  "done": ["Concrete step", "Concrete step"],
  "outcome": "Works / partial / blocked on X",
  "files": ["/abs/path", "https://url"],
  "tags": ["topic", "tech", "kind"],
  "next_steps": ["What comes next"],
  "status": "active"
}
EOF
```

- `project` defaults to the current directory, so run it from the project root. The idea id is also linked
  into that project's knowledge JSON.
- Same title in the same project → **merges** into the existing record (steps and files are appended,
  status kept unless you pass one). Reuse the exact title you found in search. `--new` forces a separate record.
- `status`: `active`, `paused`, `done` or `abandoned`.
- Schema: `assets/schema/entry.schema.json`.

## Continue (the running guide)

```bash
$PN update <id> --note "Auth wired; 12 tests pass" --done "Added Neon Auth" \
  --files src/auth.ts --next "Deploy preview" --status active
```

`--next` replaces the next-steps list. `--done`, `--files` and `--note` append.

## Also capture (if any came up)

- A lasting **project** fact (decision, convention, gotcha) → `$PN know add` (PROJECT-KNOWLEDGE.md)
- A lasting **user** preference → `$PN profile add` (PROFILE.md)

Tell the user in one line: `Saved to Promptnator as p-20261208-1f3a.`
