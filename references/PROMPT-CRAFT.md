# Prompt craft: fixing the prompts people struggle with

Use this when the user asks to improve, fix or write a prompt ("make my prompt better", "why isn't Claude doing
what I want", "help me ask for X"), and whenever you write an `enhanced_prompt` (SAVE.md).
Most users aren't prompt engineers. Never lecture them. Hand back a better prompt they can use straight away.

## Fast path

1. `$PN craft "<their prompt>"` (or `-` with stdin). It lists likely gaps as short codes and stores nothing.
2. Fill the gaps from what you already know: the chat, the brief, `$PN project --json` and `$PN profile list`.
   Ask **one** question only if a gap blocks the rewrite. Usually the gap is "done when" or "how far to go".
3. Reply with the rewritten prompt in a code block, then at most 3 short lines on what changed and why.
4. Offer to save it: a good prompt is worth keeping (`save` with `original_prompt` + `enhanced_prompt`).

## The difficulties, and the fix for each

These are the problems people hit most often, according to Anthropic's prompting guidance and practitioner
write-ups from 2025-26 (sources at the end). Each row shows the `craft` code that flags it.

| People struggle with… | What goes wrong | Fix in the prompt | code |
|:--|:--|:--|:--|
| **A vague goal** ("make a dashboard") | Claude fills the gaps with guesses, usually the wrong ones | Say what, for whom, and what it's part of. Use the **colleague test**: would a smart newcomer with no context know what to do? | `thin-goal` |
| **No finish line** | Claude stops too early, or keeps going too long | Add **Done when…**, ideally something Claude can run or check: a test, a build, a visible result. Ask it to show the evidence | `no-done` |
| **Unclear scope** | Claude reads requests conservatively, or over-builds | Say how far to go: "minimal first version" or "go beyond the basics: empty, loading and error states". For focus: "only change what's needed for this" | `no-scope` |
| **Shouting** (CAPS, CRITICAL, MUST) | Newer models over-apply emphasised rules everywhere | State the rule in calm, plain words. Emphasis is not enforcement: for a hard rule, use a hook or a test | `shouting` |
| **Rules with no reason** | Claude follows the letter and misses the cases you didn't list | Add the why: "no ellipses, *because* a text-to-speech engine reads this" | `no-reason` |
| **Only don'ts** | The model is told what to avoid but not what to aim for | Pair each "don't" with what you want instead: "plain paragraphs instead of bullets" | `only-donts` |
| **Asking for suggestions when you want changes** | You get a list of ideas, and nothing changes | Use an action verb: "change", "fix", "rewrite". Ask for suggestions only when you want options | `suggest-vs-do` |
| **Bug reports without detail** | Claude goes hunting or fixes the wrong thing | Name the file or screen, paste the exact error, and say what "fixed" means | `bug-no-detail` |
| **Pasting whole files or logs** | Noise crowds out the signal, and it costs tokens | Point to paths. Claude can read files. Paste only the failing lines | `big-paste` |
| **Over-prescribing steps** | A rigid plan is worse than the model's own | Describe the outcome and the constraints. List steps only where order truly matters | – |
| **Re-explaining the repo** | It wastes context on what Claude can find by reading | Include only what Claude can't find: preferences, decisions, gotchas (use `$PN project`) | – |
| **Examples copied too literally** | Claude repeats quirks of the example | One or two examples that show only the behaviour you want, varied enough not to set a pattern | – |
| **Long chats that drift** ("context rot") | After many turns, rejected ideas creep back in | After two failed corrections, **start fresh** with one improved prompt. Promptnator saves it so nothing is lost | – |
| **Unattended or agent runs** | The work never ends, or ends somewhere surprising | Define: done condition, how it checks itself, scope, limits (turns or budget), and who signs off | – |
| **Guessing instead of admitting gaps** | The answer sounds confident and is wrong | Allow uncertainty: "If you're not sure, say so and say what you'd check" | – |
| **No output shape** | The answer is the wrong length or format | Say the shape: "a 5-row table", "one paragraph for a non-technical reader", "a diff only" | – |

## The rewrite template (keep what applies, ≤ 200 words)

```
Goal: <what to build, write or decide>, for <who>, as part of <bigger thing>.
Context: <files/paths, data, links; key decisions or gotchas Claude can't find by itself>.
Scope: <minimal first version | full feature incl. edge/error states>; only change <area>.
Constraints: <stack, style, limits>, each with its reason ("…because …").
Output: <shape, length, audience>.
Done when: <a check Claude can run, or a visible result>. Show the evidence (command + result).
If unsure: say so and name what you'd check, rather than guessing.
```

Fold in every correction the user gave during the chat. That's what makes the prompt reusable in a fresh session.

## Coaching (optional, off by default)

`$PN config coach true` adds one calm line to Claude's context when a typed prompt has two or more gaps. Use it as
a nudge: if the answer misses, suggest the single fix in one sentence. Don't comment on every prompt. Turn it on only
when the user asks ("coach me", "help me prompt better") and off when they say so.

## Sources (summarised, 2026)

- Anthropic, *Prompting best practices* (platform.claude.com/docs). Covers the colleague test, explaining the why, and examples.
- Anthropic, *Best practices for Claude Code* (code.claude.com/docs/en/best-practices). Covers verification, scope, dropping CAPS, `/clear`, and unattended runs.
- Claude blog, *The new rules of context engineering for Claude 5 generation models*. Covers intent over rules, over-constraining, and progressive disclosure.
- Claude, *Best practices for prompt engineering* (claude.com/resources). Covers specificity, "change" vs "suggest", and allowing uncertainty.
- Practitioner write-ups on context rot and on mistakes with AI coding agents (DEV Community, LogRocket, Cline, InfoWorld). These are opinion, not measurements.
