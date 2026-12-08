# Notices and attributions

Promptnator was created by **Sri Harish Murugesu** and is licensed under the MIT License (see [LICENSE](LICENSE)).

## Name and logo

The Promptnator name and logo (`assets/brand/`) are © 2026 Sri Harish Murugesu and are **not** licensed under
MIT. You may show them unmodified to refer to this project. Forks and modified copies must not use them in a way that
implies they are the original or endorsed release. Rename modified distributions. This protects users from
tampered copies posing as genuine (see [ACCEPTABLE-USE.md](ACCEPTABLE-USE.md)).

The logo files are re-encoded from the original artwork with all metadata removed: EXIF, Photoshop and C2PA/JUMBF.

## Third-party code

None. Promptnator uses only the Python standard library and POSIX shell. It vendors no code and installs no packages.

## Design acknowledgements

No code was copied from the projects below. They're credited because their documentation structure shaped
this project:

| Project | What influenced Promptnator |
|:--|:--|
| graphify (Claude Code skill, MIT) | slash-command usage block, the persistent per-project knowledge artifact built once and queried afterwards |
| pre-production-security-audit (Claude Code skill, MIT) | a router SKILL.md with mode table and non-negotiable principles, phase files read only when needed, the threat-model table format |
| Keep a Changelog, Semantic Versioning | CHANGELOG format and version policy |
| JSON Schema (draft 2020-12) | record schemas in `assets/schema/` |

## Secret patterns

The redaction patterns in `scripts/pn_security.py` are written from the publicly documented token formats
of the respective vendors (Anthropic, OpenAI, Stripe, GitHub, GitLab, AWS, Google, Slack, npm, Hugging Face, Neon).
No vendor endorsement is implied. All trademarks belong to their owners.

## Reuse

You may fork, rebrand and extend Promptnator under the MIT terms. Please keep this notice and the LICENSE file,
and record your changes in CHANGELOG.md so the next maintainer knows what you changed and why.
