#!/usr/bin/env bash
# Run a bpy script in headless Blender through the pinned ai-toolkits scripts/blender.sh, which holds the machine lock.
#   blender.sh [file.blend] <script.py> [script args...]
# The toolkit copy is fetched as modules/blender.md says; AI_TOOLKITS_DIR overrides its folder.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
tk=${AI_TOOLKITS_DIR:-$root/Tools/.blender-toolkit}/scripts/blender.sh
[ -f "$tk" ] || { echo "no toolkit blender.sh at $tk: fetch the pinned ai-toolkits copy (modules/blender.md)" >&2; exit 2; }
exec bash "$tk" "$@"
