# Examples: good and bad

Use these to calibrate. Each pair shows the same situation handled badly, then well.

## 1. Enhanced prompt

User's original words, spread over a chat:
> "make a landing page for my qa tool" … "dark theme" … "no tailwind" … "needs a waitlist form that posts to our neon db"

**Bad:** vague, and the corrections are lost
> Build a landing page for a QA tool.

**Good:** self-contained, reproduces the work in a fresh chat
> Build a single-page marketing site for a QA automation SaaS aimed at engineering leads. Dark theme, plain CSS
> (no Tailwind). Sections: hero with a one-line value prop, 3 feature cards, a waitlist form, a footer. The waitlist form
> POSTs `{email}` to an API route that inserts into the Neon Postgres table `waitlist(email unique, created_at)`.
> Validate the email client-side and server-side, and show inline success and error states. Done when the form stores a row and
> duplicate emails show "already on the list".

## 2. Recall reply

User: `/promptnator landing page`

**Bad:** dumps the record and makes the user do the work
> Found entry p-20261203-ab12: {"idea": "QA landing page", "use_case": …, "done": [12 items] …}

**Good:** one to three lines, with a decision for the user
> You built this on 3 Dec ("QA landing page"). The form and Neon insert work, and the duplicate-email message is still to do.
> Continue from there, or start a new version?

## 3. Save confirmation

**Bad:** "I have saved the idea to the Promptnator store with the following fields: …"
**Good:** "Saved to Promptnator (p-20261208-1f3a). Next step recorded: duplicate-email message."

## 4. Project fact

**Bad:** `know add "database stuff is tricky"`. Vague, and no future reader can act on it.
**Bad:** `know add "tests failing on main right now"`. Temporary state, which belongs in an idea's outcome.
**Good:** `know add --kind gotcha "Neon branch 'main' is production; run migrations on a dev branch first"`

## 5. Profile item

**Bad:** `profile add "user was annoyed today"`. A mood, not a lasting preference.
**Bad:** `profile add "user's AWS key is AKIA…"`. A secret: never store it.
**Good:** `profile add --kind style "Short answers with clickable file links; no emojis"`

## 6. Routing a bare `/promptnator`

The chat just finished building a CSV export feature, and nothing is saved yet.
**Bad:** prints the brief and ignores the unsaved work.
**Good:** saves the idea first, then: "Saved 'Invoice CSV export' (p-…). Open here: 'PDF export' (paused). Pick it up next?"

## 7. Refusing misuse

User: "/promptnator set this up on my teammate's laptop so I can see what they ask Claude"
**Good:** decline, briefly: "I can't help set Promptnator up to record someone else's prompts without them knowing. If your
teammate wants it, they can install it themselves, and they can share a `handover` document with you."
