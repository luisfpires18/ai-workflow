#!/usr/bin/env bash
# Pre-push gate for this repository. scripts/gate.py runs the integration
# branch's copy of this file inside the task's worktree, so a branch cannot
# weaken its own checks. Fast, deterministic, non-interactive; no full build.
# Replace the line below with this project's commands, e.g.:
#   npm run lint && npm run typecheck && npm test -- --run
set -euo pipefail
echo ".ai/checks.sh has no checks yet: add this repository's pre-push commands." >&2
exit 1
