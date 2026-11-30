#!/usr/bin/env bash
# Pre-push gate for this repository. scripts/gate.py runs the integration
# branch's copy of this file inside the task's worktree, so a branch cannot
# weaken its own checks. Fast, deterministic, non-interactive; no full build.
# Mirrors the fast steps of .github/workflows/check.yml.
set -euo pipefail
py=$(command -v python3 || command -v python)
for t in roadmap_test.py "file-size-hook.py --test" "ui-rules-hook.py --test" "context-hook.py --test" "agent-model-hook.py --test" \
         "milestone-loop.py --test" "issue-lint.py --test" "gate.py --test"; do
  # shellcheck disable=SC2086  # $t holds a script name and its flag
  "$py" scripts/$t
done
for f in scripts/*.sh .ai/checks.sh; do
  tr -d '\r' < "$f" | bash -n  # a Windows checkout has CRLF endings; CI checks the LF files
  if command -v shellcheck >/dev/null; then tr -d '\r' < "$f" | shellcheck -S error -s bash -; fi
done
for f in presets/*/.claude/settings.json; do
  "$py" -c "import json,sys; d=json.load(open(sys.argv[1])); assert d['enabledPlugins']['ponytail@ponytail'] is True, 'ponytail must be on'" "$f"
done
echo "checks: PASS"
