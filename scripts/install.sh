#!/usr/bin/env bash
# Promptnator installer: links the skill and registers its two hooks. Idempotent.
#   scripts/install.sh            install / repair
#   scripts/install.sh --no-hooks link the skill only (manual recall/save, no auto-capture)
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
SKILL_LINK="$CLAUDE_DIR/skills/promptnator"
SETTINGS="$CLAUDE_DIR/settings.json"
CLI="$SKILL_LINK/scripts/promptnator.py"

command -v python3 >/dev/null || { echo "error: python3 (3.9+) is required" >&2; exit 1; }
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
  || { echo "error: python3 >= 3.9 required" >&2; exit 1; }

# Refuse to install a copy that was modified after release (tampering, injected scripts).
"$SRC/scripts/verify.sh" || { echo "error: integrity check failed; reinstall from a trusted release" >&2; exit 1; }

mkdir -p "$CLAUDE_DIR/skills"
if [ -e "$SKILL_LINK" ] && [ ! -L "$SKILL_LINK" ]; then
  echo "error: $SKILL_LINK exists and is not a symlink; move it away first" >&2; exit 1
fi
# Upgrading from another folder: bring your private memory/ along so nothing is lost.
if [ -L "$SKILL_LINK" ]; then
  OLD_SRC="$(cd "$SKILL_LINK" 2>/dev/null && pwd -P || true)"
  if [ -n "$OLD_SRC" ] && [ "$OLD_SRC" != "$SRC" ] && [ -d "$OLD_SRC/memory" ] && [ ! -e "$SRC/memory" ]; then
    mv "$OLD_SRC/memory" "$SRC/memory" && echo "moved   your memory from $OLD_SRC/memory"
  fi
fi
ln -sfn "$SRC" "$SKILL_LINK"
chmod +x "$SRC"/scripts/*.py "$SRC"/scripts/*.sh
echo "linked  $SKILL_LINK -> $SRC"

if [ "${1:-}" = "--no-hooks" ]; then
  echo "hooks   skipped (--no-hooks)"
else
  [ -f "$SETTINGS" ] || echo '{}' > "$SETTINGS"
  cp "$SETTINGS" "$SETTINGS.bak-promptnator"
  python3 - "$SETTINGS" "$CLI" <<'PY'
import json, sys
path, cli = sys.argv[1], sys.argv[2]
cfg = json.load(open(path))
hooks = cfg.setdefault("hooks", {})
wanted = {"UserPromptSubmit": (f"{cli} capture", 5), "SessionStart": (f"{cli} brief --hook", 10)}
for event, (cmd, timeout) in wanted.items():
    groups = [g for g in hooks.get(event, [])
              if not any("promptnator" in h.get("command", "") for h in g.get("hooks", []))]
    groups.append({"hooks": [{"type": "command", "command": cmd, "timeout": timeout}]})
    hooks[event] = groups
json.dump(cfg, open(path, "w"), indent=2)
open(path, "a").write("\n")
PY
  echo "hooks   UserPromptSubmit + SessionStart registered in $SETTINGS (backup: $SETTINGS.bak-promptnator)"
fi

"$CLI" stats
echo "memory  $SRC/memory (private: git-ignored, never packaged)"
echo "done. Start a new Claude Code session to load the hooks."
