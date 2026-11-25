#!/usr/bin/env bash
# The repo's checks (game kit). Exit 0 only when the branch is fit to review.
#
# The gate runs this script from the main checkout with the job's worktree as
# the working directory. Keep it non-interactive and silent: batch or headless
# engine runs only, no audio (Unity: tests set AudioListener.volume = 0f in
# batch mode; Godot: --headless). Never kill an editor by process name.
#
# Replace the two lines at the bottom with this project's commands, e.g.:
#
#   Unity:  "$UNITY_BIN" -batchmode -nographics -projectPath . -runTests \
#             -testPlatform EditMode -testResults .ai/tmp/editmode.xml -logFile -
#   Godot:  godot --headless --path . -s addons/gdUnit4/bin/GdUnitCmdTool.gd -a res://test --ignoreHeadlessMode
#   Blender scripts: bash scripts/blender.sh tools/validate.py
set -euo pipefail

echo "factory/checks.sh has no checks yet. Add this game's batch-mode tests and build." >&2
exit 1
