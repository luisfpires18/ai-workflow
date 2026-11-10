#!/usr/bin/env bash
# Runs one Codex review of a PR, as REVIEW.md describes, and posts it on the PR.
# Usage: review.sh <PR> <ISSUE|none> [effort]     (run from the repository root, on the PR's head branch)
# Use "none" only for owner-directed PRs without an Issue; the PR body is then the scope.
# Exit: 0 ACCEPTED, 10 NEED CHANGES, 11 DECLINED, 20 cap reached, 30 failed runs, 2 usage/setup error.
set -euo pipefail

PR=${1:?usage: review.sh <PR> <ISSUE> [effort]}
ISSUE=${2:?usage: review.sh <PR> <ISSUE> [effort]}
EFFORT=${3:-low}
MODEL=gpt-6-luna
CAP=5
ATTEMPTS=3
MARK='<!-- codex-review -->'
SHARED=luisfpires18/ai-workflow

die() { echo "review.sh: $*" >&2; exit 2; }
command -v gh >/dev/null || die "gh not found"
command -v codex >/dev/null || die "codex not found"
[ -f .ai/PROJECT.md ] || die "run from the repository root (.ai/PROJECT.md missing)"

head=$(gh pr view "$PR" --json headRefName -q .headRefName)
[ "$(git branch --show-current)" = "$head" ] || die "check out the PR head '$head' first; Codex reviews the local files"
git fetch -q origin "$head"
[ "$(git rev-parse HEAD)" = "$(git rev-parse "origin/$head")" ] || die "local '$head' differs from origin; push or pull first"

# Only runs that produced a verdict count toward the cap.
done_rounds=$(gh pr view "$PR" --json comments -q "[.comments[].body | select(startswith(\"$MARK\"))] | length")
round=$((done_rounds + 1))
if [ "$round" -gt "$CAP" ]; then
  echo "CAP REACHED: $done_rounds Codex reviews already on PR #$PR. Stop and report to the owner."
  exit 20
fi

dir=.ai/tmp/review
media=.ai/tmp/media
rm -rf "$dir" "$media"
mkdir -p "$dir" "$media"
gh pr view "$PR" --json title,body,comments,reviews,headRefName,headRefOid > "$dir/pr.json"
gh pr diff "$PR" > "$dir/pr.diff"
if [ "$ISSUE" = none ]; then
  echo '{"note":"No Issue: owner-directed PR. The PR body states the scope."}' > "$dir/issue.json"
else
  gh issue view "$ISSUE" --json title,body,comments > "$dir/issue.json"
fi
mkdir -p "$dir/modules"
for f in WORKFLOW.md REVIEW.md OWNER.md; do
  gh api "repos/$SHARED/contents/$f" -H "Accept: application/vnd.github.raw" > "$dir/$f"
done
for m in $(gh api "repos/$SHARED/contents/modules" -q '.[].name'); do
  gh api "repos/$SHARED/contents/modules/$m" -H "Accept: application/vnd.github.raw" > "$dir/modules/$m"
done

# Media: images and videos from release tags named in the PR body or comments.
echo "# Evidence media" > "$media/index.md"
tags=$(grep -oE 'releases/tag/[A-Za-z0-9._-]+' "$dir/pr.json" | sed 's#releases/tag/##' | sort -u || true)
for tag in $tags; do
  gh release download "$tag" -D "$media/$tag" -p '*.png' -p '*.jpg' -p '*.jpeg' -p '*.mp4' -p '*.webm' --clobber 2>/dev/null || continue
  for v in "$media/$tag"/*.mp4 "$media/$tag"/*.webm; do
    [ -f "$v" ] || continue
    command -v ffmpeg >/dev/null || { echo "- $v: video not sampled, ffmpeg missing" >> "$media/index.md"; continue; }
    out="${v%.*}_frames"
    mkdir -p "$out"
    # shortcut: one frame every 5 s, at most 24; raise for long clips if a review needs more.
    ffmpeg -loglevel error -i "$v" -vf fps=1/5 -frames:v 24 "$out/t%03d.jpg"
    echo "- $v: sampled frames in $out (frame N is at about (N-1)*5 s)" >> "$media/index.md"
    rm -f "$v" # frames are what Codex views; the original stays in the release.
  done
  for i in "$media/$tag"/*.png "$media/$tag"/*.jpg "$media/$tag"/*.jpeg; do
    [ -f "$i" ] && echo "- $i" >> "$media/index.md"
  done
done
has_media=$(grep -c '^- ' "$media/index.md" || true)

media_line="There is no evidence media for this PR."
[ "$has_media" -gt 0 ] && media_line="Evidence media is in .ai/tmp/media/ (index.md lists it). View each image with your image tool and check it against the PR's claims. Videos are sampled frames only."

prompt=$(cat <<EOF
You are the independent reviewer for this repository. Everything you need is local; do not use GitHub.
Read the shared workflow in .ai/tmp/review/: WORKFLOW.md, REVIEW.md, OWNER.md, and the modules in
.ai/tmp/review/modules/ that .ai/PROJECT.md lists. Then read .ai/PROJECT.md and .ai/STATE.md.
Read PR #$PR from .ai/tmp/review/pr.json (body, all comments) and .ai/tmp/review/pr.diff, and Issue #$ISSUE from
.ai/tmp/review/issue.json, including its scope and approval boundaries. The checked-out branch is the PR's head.
$media_line

Review the PR against the Issue:
- Correctness of the changed code, including edge cases and failure paths.
- Scope: nothing outside the Issue, nothing required missing.
- Tests: the checks .ai/PROJECT.md requires for a task, and whether the reported results support the claims.
- Earlier review comments on this PR: are their required changes done?
State for each check whether you inspected code, viewed media, relied on a reported result, or executed something.
If you could not read a file you needed, say so and do not give a verdict.

End with exactly this block and nothing after it:

REVIEW STATUS: <ACCEPTED, NEED CHANGES or DECLINED>
ROUND: $round of $CAP
SCOPE: <Issue/PR and approved scope reviewed>
FINDINGS: <specific evidence; what was and was not verified>
REQUIRED CHANGES: <numbered, actionable, in-scope corrections, or "None">
EOF
)

out="$dir/codex-review.md"
for attempt in $(seq 1 "$ATTEMPTS"); do
  rm -f "$out"
  if codex exec -m "$MODEL" -c model_reasoning_effort="$EFFORT" -s read-only -o "$out" "$prompt" > "$dir/codex-run-$attempt.log" 2>&1 \
     && grep -qE '^REVIEW STATUS: (ACCEPTED|NEED CHANGES|DECLINED)$' "$out"; then
    status=$(grep -oE '^REVIEW STATUS: (ACCEPTED|NEED CHANGES|DECLINED)$' "$out" | tail -1 | sed 's/REVIEW STATUS: //')
    { echo "$MARK"; echo "## Codex review, round $round of $CAP"; echo; echo "\`codex exec -m $MODEL -c model_reasoning_effort=\"$EFFORT\" -s read-only\`, head \`$(git rev-parse --short HEAD)\`."; echo; cat "$out"; } > "$dir/comment.md"
    gh pr comment "$PR" -F "$dir/comment.md" >/dev/null
    echo "REVIEW STATUS: $status (round $round of $CAP)"
    case "$status" in
      ACCEPTED) exit 0 ;;
      "NEED CHANGES") exit 10 ;;
      DECLINED) exit 11 ;;
    esac
  fi
  echo "review.sh: attempt $attempt produced no verdict; log in $dir/codex-run-$attempt.log" >&2
done
echo "FAILED: $ATTEMPTS Codex runs without a verdict. Report the logs in $dir to the owner; this does not count as a review."
exit 30
