#!/usr/bin/env bash
# Pre-push gate for this repository. scripts/gate.py runs the integration
# branch's copy of this file inside the task's worktree, so a branch cannot
# weaken its own checks. Fast, deterministic, non-interactive; no full build.
# Mirrors the fast steps of .github/workflows/check.yml.
set -euo pipefail
py=python; command -v python >/dev/null 2>&1 || py=python3 # on Windows python3 can be the Store alias
for t in roadmap_test.py "file-size-hook.py --test" "ui-rules-hook.py --test" "context-hook.py --test" "agent-model-hook.py --test" \
         "jarvis-hook.py --test" "jarvis-listen.py --test" "jarvis-summary.py --test" \
         "milestone-loop.py --test" "issue-lint.py --test" "gate.py --test" "review_test.py" "review_fallback_test.py" "investigate_gemini_test.py" "delegate_codex_test.py" \
         "tools_loading.py --test" "preset_apply.py --test" "build_skill_packs.py --test" "sync_machine.py --test" agent_profiles_test.py; do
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
