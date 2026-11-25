#!/usr/bin/env bash
# Installs the factory kit into a repository on a new branch and opens a draft PR.
# Usage: install.sh <owner/repo> <kind>     kind: web | game | backend | asset
# Existing files are never overwritten; the PR lists what was skipped so it can be merged by hand.
set -euo pipefail

REPO=${1:?usage: install.sh <owner/repo> <kind>}
KIND=${2:?usage: install.sh <owner/repo> <kind>}
kit=$(cd "$(dirname "$0")" && pwd)
shared=$(cd "$kit/.." && pwd)
[ -d "$kit/kits/$KIND" ] || { echo "unknown kind $KIND (web, game, backend, asset)" >&2; exit 2; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
gh repo clone "$REPO" "$work/repo" -- -q
cd "$work/repo"
base=$(git branch --show-current)
git switch -qc chore/adopt-factory

added=() skipped=()
place() { # place <source> <destination>
  if [ -e "$2" ]; then skipped+=("$2"); else mkdir -p "$(dirname "$2")"; cp "$1" "$2"; added+=("$2"); fi
}
place "$kit/skill/SKILL.md" .claude/skills/factory/SKILL.md
for f in "$kit"/agents/*.md; do place "$f" ".claude/agents/$(basename "$f")"; done
for f in "$kit"/bin/*; do [ -f "$f" ] && place "$f" "factory/bin/$(basename "$f")"; done # skips __pycache__
for f in dashboard.html dashboard.css dashboard.js dashboard-drawer.js LICENSE README.md; do place "$kit/$f" "factory/$f"; done
place "$kit/kits/$KIND/checks.sh" factory/checks.sh
place "$kit/kits/$KIND/kit.md" factory/kit.md
if [ "$KIND" = game ] || [ "$KIND" = asset ]; then
  place "$shared/scripts/blender.sh" scripts/blender.sh
  place "$shared/templates/licences/assets/README.md" licences/assets/README.md
  place "$shared/templates/licences/assets/ASSET_RECORD_TEMPLATE.md" licences/assets/ASSET_RECORD_TEMPLATE.md
fi
if [ -e factory/config.json ]; then
  skipped+=(factory/config.json)
else
  # The kit's settings (kind, concurrency, reviewers, licence check) override the shared defaults.
  python - "$kit/config.json" "$kit/kits/$KIND/kit.json" "$base" > factory/config.json <<'PY'
import json, sys
config = json.load(open(sys.argv[1], encoding="utf-8"))
config.update(json.load(open(sys.argv[2], encoding="utf-8")))
config["base_branch"] = sys.argv[3]
print(json.dumps(config, indent=2))
PY
  added+=("factory/config.json ($KIND kit, base $base)")
fi
chmod +x factory/checks.sh factory/bin/* 2>/dev/null || true
git update-index --add --chmod=+x factory/checks.sh factory/bin/job factory/bin/gate factory/bin/route \
  factory/bin/issue-lint factory/bin/review-codex 2>/dev/null || true
for line in /factory/jobs/ /.worktrees/; do
  grep -qxF "$line" .gitignore 2>/dev/null || { echo "$line" >> .gitignore; added+=(".gitignore: $line"); }
done

# Labels are idempotent with --force; they are the factory's queue and its waiting states.
gh label create factory --repo "$REPO" --force --color 5319E7 --description "Build this with the software factory" >/dev/null
gh label create factory:needs-info --repo "$REPO" --force --color FBCA04 --description "The factory asked the author a question" >/dev/null
gh label create factory:needs-human --repo "$REPO" --force --color D93F0B --description "The factory needs a human decision on the PR" >/dev/null

git add -A
git commit -qm "Install the software factory ($KIND kit)"
git push -qu origin chore/adopt-factory
{
  echo "Installs the software factory from luisfpires18/ai-workflow \`factory/\` with the \`$KIND\` kit."
  echo; echo "## Added"; printf -- '- `%s`\n' "${added[@]}"
  echo; echo "## Skipped (already present; merge by hand)"
  [ ${#skipped[@]} -eq 0 ] && echo "- None" || printf -- '- `%s`\n' "${skipped[@]}"
  echo; echo "## Still to do"
  echo "- Make \`factory/checks.sh\` run this repo's real checks; \`bash factory/checks.sh\` must exit 0 on \`$base\`."
  echo "- Check \`merge_method\` in \`factory/config.json\` is one the repo allows."
  echo "- Add a \"Software factory\" section to AGENTS.md or CLAUDE.md: fresh-checkout setup, dev server on a given port, and the checks."
  [ "$KIND" = asset ] && echo "- Name the path of ai-toolkits \`API.md\` in AGENTS.md or CLAUDE.md."
  echo "- Tailor the reviewer checklists in \`.claude/agents/\` to the stack (factory/README.md says how)."
  echo "- Labels \`factory\`, \`factory:needs-info\` and \`factory:needs-human\` were created on the repo."
} > "$work/body.md"
gh pr create --draft --base "$base" --title "Install the software factory ($KIND)" --body-file "$work/body.md"
