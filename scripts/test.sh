#!/usr/bin/env bash
# Run the Promptnator test suite in an isolated temp store (never touches your real data).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
PROMPTNATOR_HOME="$(mktemp -d)" PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v "$@"
