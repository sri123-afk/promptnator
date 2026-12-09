#!/usr/bin/env bash
# Independent tamper check: verifies every shipped file against SHA256SUMS using the
# system shasum (does not trust the skill's own Python), and flags files that are not listed.
# memory/ is your private store, not a shipped file, so it is skipped.
#   scripts/verify.sh        exit 0 = intact, 1 = modified/missing/unexpected files
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
[ -f SHA256SUMS ] || { echo "verify: SHA256SUMS missing; this copy cannot be verified" >&2; exit 1; }

status=0
if ! shasum -a 256 -c --quiet SHA256SUMS; then status=1; fi

listed="$(awk '{ $1=""; sub(/^  ?/, ""); print }' SHA256SUMS | sort)"
present="$(find . -type f ! -name SHA256SUMS ! -name .DS_Store ! -name '*.pyc' ! -name '*.tmp' \
  ! -path '*/__pycache__/*' ! -path './.git/*' ! -path './memory/*' | sed 's|^\./||' | sort)"
extra="$(comm -13 <(echo "$listed") <(echo "$present"))"
if [ -n "$extra" ]; then echo "verify: unexpected files (not in release):"; echo "$extra" | sed 's/^/  /'; status=1; fi

if [ $status -eq 0 ]; then echo "verify: OK ($(wc -l < SHA256SUMS | tr -d ' ') files intact)"; else echo "verify: FAILED. Do not install or run this copy" >&2; fi
exit $status
