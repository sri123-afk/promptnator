#!/usr/bin/env bash
# Maintainer release gate. Seals the release by writing SHA256SUMS and verifying it independently.
#   scripts/release.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
find . -name '__pycache__' -type d -prune -exec rm -r {} +
find . -name '.DS_Store' -delete

echo "1/2 sealing SHA256SUMS"
PYTHONDONTWRITEBYTECODE=1 python3 -c 'import sys; sys.path.insert(0, "scripts"); import pn_security as s; from pathlib import Path; print(s.write_manifest(Path(".")), "files hashed")'

echo "2/2 independent verify"
scripts/verify.sh
echo "release sealed. Publish SHA256SUMS alongside the release so users can compare it."
