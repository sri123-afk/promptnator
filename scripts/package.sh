#!/usr/bin/env bash
# Build an upload-ready zip: kebab-case root folder "promptnator/" containing SKILL.md
# at its top, plus every sealed file. Verifies integrity first; never includes your store.
#   scripts/package.sh [output-dir]      default: the folder that contains this repo
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$(dirname "$ROOT")}"
"$ROOT/scripts/verify.sh" >/dev/null || { echo "package: integrity check failed; run scripts/release.sh first" >&2; exit 1; }
VERSION="$(grep -m1 -oE '## \[[0-9]+\.[0-9]+\.[0-9]+\]' "$ROOT/CHANGELOG.md" | tr -d '#[] ')"
ZIP="$OUT/promptnator-v$VERSION.zip"
PYTHONDONTWRITEBYTECODE=1 python3 - "$ROOT" "$ZIP" <<'PY'
import sys, zipfile
from pathlib import Path
root, dest = Path(sys.argv[1]), Path(sys.argv[2])
names = [l.split("  ", 1)[1] for l in (root / "SHA256SUMS").read_text().splitlines() if l.strip()] + ["SHA256SUMS"]
with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
    for n in names:
        info = zipfile.ZipInfo.from_file(root / n, f"promptnator/{n}")
        info.date_time = (2026, 1, 1, 0, 0, 0)   # reproducible archive
        z.writestr(info, (root / n).read_bytes(), zipfile.ZIP_DEFLATED)
print(f"package: {dest} ({len(names)} files, root folder promptnator/)")
PY
echo "note: hooks (auto-capture, session brief) need Claude Code; in Claude.ai uploads, recall/save work per conversation only."
