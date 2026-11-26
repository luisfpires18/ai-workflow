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
place "$here/templates/.ai/PROJECT.md" .ai/PROJECT.md
place "$here/templates/.ai/STATE.md" .ai/STATE.md
place "$here/templates/.ai/checks.sh" .ai/checks.sh
# Issue, PR and asset-record templates are never copied: GitHub serves them from luisfpires18/.github (templates/README.md).
own_templates=()
for f in .github/ISSUE_TEMPLATE .github/PULL_REQUEST_TEMPLATE.md .github/pull_request_template.md \
         PULL_REQUEST_TEMPLATE.md docs/PULL_REQUEST_TEMPLATE.md licences/assets/ASSET_RECORD_TEMPLATE.md; do
  if [ -e "$f" ]; then own_templates+=("$f"); fi
done
case "$PRESET" in
  unity|godot|unreal|rpgmaker)
    place "$here/templates/licences/assets/README.md" licences/assets/README.md
    place "$here/templates/assets.md" assets.md
    place "$here/scripts/blender.sh" scripts/blender.sh
    ;;
esac
if [ "$PRESET" != none ]; then
  preset_settings="$here/presets/$PRESET/.claude/settings.json"
  if [ -e .claude/settings.json ]; then
    # Merge: mandatory plugins (true in the preset) are always forced on; other preset entries only fill gaps.
    python - "$preset_settings" .claude/settings.json <<'PY'
import json, sys
preset, target = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
plugins = target.setdefault("enabledPlugins", {})
for name, on in preset["enabledPlugins"].items():
    if on or name not in plugins:
        plugins[name] = on
with open(sys.argv[2], "w", encoding="utf-8", newline="") as f:
    json.dump(target, f, indent=2)
    f.write(chr(10))
PY
    added+=(".claude/settings.json: merged $PRESET preset")
  else
    place "$preset_settings" .claude/settings.json
  fi
fi
for entry in .ai/tmp/ '.ai/gate-*.sh'; do
  grep -qxF "$entry" .gitignore 2>/dev/null || { echo "$entry" >> .gitignore; added+=(".gitignore: $entry"); }
done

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
  [ ${#own_templates[@]} -eq 0 ] || {
    echo "- Delete this repository's own template copies, or the shared ones in luisfpires18/.github never apply:"
    printf -- '  - `%s`\n' "${own_templates[@]}"
  }
} > "$work/body.md"
gh pr create --draft --base "$base" --title "Adopt the shared ai-workflow" --body-file "$work/body.md"
