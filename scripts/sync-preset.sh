#!/usr/bin/env bash
# Merges the current preset (and optional overlays) into a repository's .claude/settings.json, .mcp.json, and tools_loading.md as a reviewed PR.
# Usage: sync-preset.sh <owner/repo> <preset> <branch> <commit subject> [overlays]
# The PR targets the integration branch from .ai/PROJECT.md. Runs in a temporary sparse clone and deletes it afterwards.
# Exit: 0 merged or nothing to do, 10 review not accepted (PR left open), 2 setup error.
set -euo pipefail

REPO=${1:?usage: sync-preset.sh <owner/repo> <preset> <branch> <commit subject> [overlays]}
PRESET=${2:?preset}
BRANCH=${3:?branch}
SUBJECT=${4:?commit subject}
OVERLAYS=${5:-}
here=$(cd "$(dirname "$0")/.." && pwd)
preset_file="$here/presets/$PRESET/.claude/settings.json"
[ -f "$preset_file" ] || { echo "unknown preset $PRESET" >&2; exit 2; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
base=$(gh api "repos/$REPO" -q .default_branch)
GIT_LFS_SKIP_SMUDGE=1 git clone -q --filter=blob:none --no-checkout "https://github.com/$REPO.git" "$work/repo"
cd "$work/repo"
MSYS_NO_PATHCONV=1 git sparse-checkout set --no-cone '/.claude/settings.json' '/.mcp.json' '/tools_loading.md' '/.ai/' '/CLAUDE.md' '/STATE.md' '/.gitignore'
GIT_LFS_SKIP_SMUDGE=1 git checkout -q "$base"
# WORKFLOW.md: PRs target the integration branch named in .ai/PROJECT.md, not always the default branch.
int=$(sed -n 's/^Integration branch: `\([^`]*\)`.*/\1/p' .ai/PROJECT.md 2>/dev/null | head -1)
if [ -n "$int" ] && [ "$int" != "$base" ] && git rev-parse -q --verify "origin/$int" >/dev/null; then
  base=$int
  GIT_LFS_SKIP_SMUDGE=1 git checkout -q "$base"
fi
mkdir -p .claude

python "$here/scripts/preset_apply.py" --preset "$PRESET" --overlays "$OVERLAYS" --repo . --strict

if git diff --quiet && [ -z "$(git ls-files --others --exclude-standard)" ]; then echo "$REPO: already in sync"; exit 0; fi
added=$(git diff -U0 .claude/settings.json .mcp.json 2>/dev/null | grep -E '^\+ ' | sed 's/^+ *//' | tr '\n' ' ')
git switch -qc "$BRANCH"
git add -A .claude/settings.json .mcp.json tools_loading.md 2>/dev/null || true
git commit -qm "$SUBJECT"
git push -qu origin "$BRANCH"
cat > "$work/body.md" <<EOF
Owner-directed, no Issue. Syncs \`.claude/settings.json\`, \`.mcp.json\`, and \`tools_loading.md\` with the \`$PRESET\` preset${OVERLAYS:+ (overlays: \`$OVERLAYS\`)} in luisfpires18/ai-workflow.

Changed lines: $added

## Tests
None: settings only (shared rule).
EOF
pr=$(gh pr create --draft --base "$base" --title "$SUBJECT" --body-file "$work/body.md" | grep -oE '[0-9]+$')
echo "$REPO: PR #$pr"
cp "$here/scripts/review.sh" .ai/tmp-review.sh 2>/dev/null || { mkdir -p .ai; cp "$here/scripts/review.sh" .ai/tmp-review.sh; }
mkdir -p .ai/tmp && mv .ai/tmp-review.sh .ai/tmp/review.sh
set +e
AI_SESSION="${AI_SESSION:-sync-preset}" bash .ai/tmp/review.sh "$pr" none | grep -E 'REVIEW STATUS|^CODEX USAGE'
status=${PIPESTATUS[0]}
set -e
if [ "$status" -ne 0 ]; then
  echo "$REPO: PR #$pr not accepted (review.sh exit $status); left open"
  sed -n '/^REQUIRED/,$p' .ai/tmp/review/codex-review.md 2>/dev/null || true
  exit 10
fi
gh pr ready "$pr" >/dev/null
gh pr checks "$pr" --watch --interval 30 >/dev/null 2>&1 || true
if gh pr checks "$pr" 2>/dev/null | grep -qE $'\t(fail|cancel)'; then
  echo "$REPO: PR #$pr accepted but CI failed; left open"; exit 10
fi
gh pr merge "$pr" --merge --delete-branch >/dev/null 2>&1 || true
echo "$REPO: PR #$pr $(gh pr view "$pr" --json state -q .state)"
