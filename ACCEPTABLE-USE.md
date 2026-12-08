# Acceptable use policy

Promptnator stores what a person types into Claude Code. That makes it useful as a memory, and it
could be abused as surveillance. This policy says what it may and may not be used for. Claude
enforces it through SKILL.md (principle 8), and the guardrail tests enforce it in code.

_Issued by Sri Harish Murugesu, creator of Promptnator. Applies to this project and every fork that keeps the name or logo._

## Permitted

- Remembering **your own** prompts, ideas, decisions and preferences on **your own** machine and account.
- Writing handover documents about work you did, or work your team agreed to document.
- Team use where every person whose prompts are captured **knows and agrees**, for example as part of a documented engineering process.

## Prohibited

1. **Covert capture.** Installing it on someone else's machine or account, or hiding that it's active, to record their prompts.
2. **Surveillance.** Using captured prompts to monitor, profile, rate or discipline individuals without their informed consent.
3. **Exfiltration.** Adding network calls, syncing the store to shared or remote locations, or exporting it to third parties without the owner's consent.
4. **Secret harvesting.** Disabling or weakening redaction to collect credentials, keys, tokens or personal data.
5. **Weaponisation.** Adding code execution, downloaders, persistence, privilege escalation or obfuscated payloads, or bundling it with malware.
6. **Tampering.** Distributing modified copies under the Promptnator name or logo, or with a re-sealed `SHA256SUMS` that hides changes.
7. **Unlawful processing.** Storing data in breach of privacy law, or of an employer's or client's data policy.

## How it's enforced

| Control | What it stops |
|:--|:--|
| No network code, enforced by `tests/test_guardrails.py` | exfiltration (3) |
| No process spawning, `eval`/`exec`, or encoded blobs, enforced by guardrail tests | weaponisation (5) |
| No downloaders, sudo, cron/launchd or `/dev/tcp` in shell scripts, enforced by guardrail tests | weaponisation, persistence (5) |
| Store must be owned by the current user and must not be a symlink | covert or shared collection (1, 3) |
| Redaction before every write; `audit` | secret harvesting (4) |
| `SHA256SUMS` + `scripts/verify.sh`; install refuses modified copies; `audit` reports tampering | tampering (6) |
| Visible install output, a session brief, `PROMPTNATOR_DISABLE=1`, `config capture false` | covert capture (1): the user can always see it and turn it off |
| SKILL.md principle 8 | Claude refuses misuse requests |

Code can't stop a determined person who controls the machine. This policy, the license notice on
the name and logo, and the integrity seal make misuse **detectable and attributable**.

## Reporting misuse

If you find Promptnator being used against this policy, or a modified copy being distributed as genuine,
report it as described in [SECURITY.md](SECURITY.md).
