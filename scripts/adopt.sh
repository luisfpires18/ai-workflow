#!/usr/bin/env bash
# Adds the shared workflow files to a repository on a new branch and opens a draft PR.
# Usage: adopt.sh <owner/repo> <preset>     preset: unity | godot | unreal | rpgmaker | web | none
# Existing files are never overwritten; the PR lists what was skipped so it can be merged by hand.
set -euo pipefail

REPO=${1:?usage: adopt.sh <owner/repo> <preset>}
PRESET=${2:?usage: adopt.sh <owner/repo> <preset>}
here=$(cd "$(dirname "$0")/.." && pwd)
[ "$PRESET" = none ] || [ -d "$here/presets/$PRESET" ] || { echo "unknown preset $PRESET" >&2; exit 2; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
gh repo clone "$REPO" "$work/repo" -- -q
cd "$work/repo"
base=$(git branch --show-current)
git switch -qc chore/adopt-ai-workflow

added=() skipped=()
place() { # place <source> <destination>
  if [ -e "$2" ]; then skipped+=("$2"); else mkdir -p "$(dirname "$2")"; cp "$1" "$2"; added+=("$2"); fi
}
place "$here/templates/CLAUDE.md" CLAUDE.md
place "$here/templates/AGENTS.md" AGENTS.md
place "$here/templates/.ai/PROJECT.md" .ai/PROJECT.md
place "$here/templates/.ai/STATE.md" .ai/STATE.md
place "$here/templates/.github/ISSUE_TEMPLATE/task.md" .github/ISSUE_TEMPLATE/task.md
place "$here/templates/.github/PULL_REQUEST_TEMPLATE.md" .github/PULL_REQUEST_TEMPLATE.md
if [ "$PRESET" != none ]; then
  for f in $(cd "$here/presets/$PRESET" && find . -type f ! -name README.md | sed 's#^\./##'); do
    place "$here/presets/$PRESET/$f" "$f"
  done
fi
grep -qxF '.ai/tmp/' .gitignore 2>/dev/null || { echo '.ai/tmp/' >> .gitignore; added+=(".gitignore: .ai/tmp/"); }

git add -A
git commit -qm "Adopt the shared ai-workflow ($PRESET preset)"
git push -qu origin chore/adopt-ai-workflow
{
  echo "Adopts luisfpires18/ai-workflow with the \`$PRESET\` preset."
  echo; echo "## Added"; printf -- '- `%s`\n' "${added[@]}"
  echo; echo "## Skipped (already present; merge by hand)"
  [ ${#skipped[@]} -eq 0 ] && echo "- None" || printf -- '- `%s`\n' "${skipped[@]}"
  echo; echo "## Still to do"
  echo "- Fill in \`.ai/PROJECT.md\` and \`.ai/STATE.md\`, and the repository rules in \`CLAUDE.md\`."
  echo "- Move project rules out of any old \`.ai/WORKFLOW.md\`, then delete it."
} > "$work/body.md"
gh pr create --draft --base "$base" --title "Adopt the shared ai-workflow" --body-file "$work/body.md"
