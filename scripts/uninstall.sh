#!/usr/bin/env bash
# Promptnator uninstaller: removes hooks and the skill link. Keeps your data unless --purge.
#   scripts/uninstall.sh           remove hooks + link, keep your memory/ folder
#   scripts/uninstall.sh --purge   also delete the store (asks for confirmation)
set -euo pipefail

CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
SETTINGS="$CLAUDE_DIR/settings.json"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
# The store lives in <skill folder>/memory (v1.4+); older installs used ~/.claude/promptnator.
if [ -n "${PROMPTNATOR_HOME:-}" ]; then STORE="$PROMPTNATOR_HOME"
elif [ -d "$SRC/memory" ]; then STORE="$SRC/memory"
else STORE="$CLAUDE_DIR/promptnator"; fi

if [ -f "$SETTINGS" ]; then
  cp "$SETTINGS" "$SETTINGS.bak-promptnator-uninstall"
  python3 - "$SETTINGS" <<'PY'
import json, sys
path = sys.argv[1]
cfg = json.load(open(path))
hooks = cfg.get("hooks", {})
for event in list(hooks):
    hooks[event] = [g for g in hooks[event]
                    if not any("promptnator" in h.get("command", "") for h in g.get("hooks", []))]
    if not hooks[event]:
        del hooks[event]
if not hooks:
    cfg.pop("hooks", None)
json.dump(cfg, open(path, "w"), indent=2)
open(path, "a").write("\n")
PY
  echo "hooks   removed from $SETTINGS"
fi

[ -L "$CLAUDE_DIR/skills/promptnator" ] && rm "$CLAUDE_DIR/skills/promptnator" && echo "unlinked $CLAUDE_DIR/skills/promptnator"

if [ "${1:-}" = "--purge" ]; then
  read -r -p "Delete ALL Promptnator data in $STORE? Type 'delete' to confirm: " ans
  if [ "$ans" = "delete" ]; then rm -rf "$STORE"; echo "purged  $STORE"; else echo "kept    $STORE"; fi
else
  echo "kept    $STORE (run with --purge to delete)"
fi
