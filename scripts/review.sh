#!/usr/bin/env bash
# Runs one Codex review of a PR (and, on plan reviews, one advisory Gemini review), as REVIEW.md describes, and posts them on the PR.
# Exit codes come from Codex alone.
# Usage: review.sh <PR> [ISSUE|none] [effort]     (run from the repository root, on the PR's head branch)
# Use "none" only for owner-directed PRs without an Issue; the PR body is then the scope.
# Exit: 0 ACCEPTED, 10 NEED CHANGES, 11 DECLINED, 20 cap reached, 30 failed runs, 2 usage/setup error.
set -euo pipefail

PR=${1:?usage: review.sh <PR> <ISSUE> [effort]  |  review.sh --usage}
ISSUE=${2:-none} # no Issue: the PR body states the scope
EFFORT=${3:-} # blank: the round below sets it
CAP=12 # Codex reviews per phase (plan, then code) per PR
ATTEMPTS=3
RUN_LIMIT=900 # seconds per Codex run; a hung run becomes a failed run instead of blocking
MARK='<!-- codex-review -->'
SHARED=luisfpires18/ai-workflow

die() { echo "review.sh: $*" >&2; exit 2; }
status_of() { grep -oE '^REVIEW STATUS: (ACCEPTED|NEED CHANGES|DECLINED)$' "$1" | tail -1 | sed 's/REVIEW STATUS: //'; }
# A verdict must agree with its REQUIRED CHANGES: NEED CHANGES lists changes, ACCEPTED lists none. Otherwise the run counts as failed.
verdict_ok() { # verdict_ok <status> <file>
  local req
  req=$(sed -n '/^REQUIRED CHANGES:/,$p' "$2" | sed '1s/^REQUIRED CHANGES: *//' | tr -d '[:space:]' | tr 'A-Z' 'a-z')
  case "$1" in
    "NEED CHANGES") [ -n "$req" ] && [ "$req" != none ] && [ "$req" != none. ] ;;
    ACCEPTED) [ -z "$req" ] || [ "$req" = none ] || [ "$req" = none. ] ;;
    *) true ;;
  esac
}

# Prints Codex's plan usage from the newest session log, e.g. "CODEX USAGE: 5h 11%, week 81%".
codex_usage() {
  local log
  log=$(find "${CODEX_HOME:-$HOME/.codex}/sessions" -type f -name 'rollout-*.jsonl' -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -1 | cut -d' ' -f2-)
  [ -n "$log" ] || return 0
  python - "$log" <<'PY' || true
import json, sys
limits = None
for line in open(sys.argv[1], encoding="utf-8"):
    if '"rate_limits"' in line:
        limits = json.loads(line).get("payload", {}).get("rate_limits") or limits
if limits:
    p, s = limits.get("primary") or {}, limits.get("secondary") or {}
    print(f"CODEX USAGE: 5h {p.get('used_percent', '?'):.0f}%, week {s.get('used_percent', '?'):.0f}%")
    if s.get("resets_at"):
        import datetime
        at = datetime.datetime.fromtimestamp(s["resets_at"], datetime.timezone.utc)
        print(f"CODEX WEEK RESETS: {at:%Y-%m-%dT%H:%M:%SZ} (epoch {s['resets_at']})")
PY
}
[ "$PR" = --usage ] && { codex_usage; exit 0; }

# The folder belongs to one session at a time (scripts/session.sh). Refuse to run for another session.
# A lock untouched for 7200 s is abandoned, matching STALE in session.sh.
if [ -f .ai/tmp/session.lock ] && [ -n "${AI_SESSION:-}" ] && [ "$(cut -d' ' -f1 .ai/tmp/session.lock)" != "$AI_SESSION" ] \
   && [ $(( $(date +%s) - $(cut -d' ' -f2 .ai/tmp/session.lock) )) -lt 7200 ]; then
  die "this folder is held by session $(cut -d' ' -f1 .ai/tmp/session.lock); see scripts/session.sh"
fi
command -v gh >/dev/null || die "gh not found"
codex_avail=1
command -v codex >/dev/null || codex_avail=0
[ "$codex_avail" = 1 ] || [ "${REVIEW_FALLBACK:-1}" != 0 ] || die "codex not found"
[ -f .ai/PROJECT.md ] || die "run from the repository root (.ai/PROJECT.md missing)"

head=$(gh pr view "$PR" --json headRefName -q .headRefName)
[ "$(git branch --show-current)" = "$head" ] || die "check out the PR head '$head' first; Codex reviews the local files"
git fetch -q origin "+refs/heads/$head:refs/remotes/origin/$head" # explicit refspec: works in single-branch and shallow clones too
base_ref=$(gh pr view "$PR" --json baseRefName -q .baseRefName)
git fetch -q origin "+refs/heads/$base_ref:refs/remotes/origin/$base_ref"
# The diff comes from git: gh pr diff refuses PRs with more than 300 files (HTTP 406).
pr_diff() { # pr_diff [git diff options]
  if git merge-base "origin/$base_ref" HEAD >/dev/null 2>&1; then git diff "$@" "origin/$base_ref...HEAD"
  else gh pr diff "$PR" "$@"; fi # shortcut: shallow clones lack the merge base; gh still caps at 300 files
}
[ "$(git rev-parse HEAD)" = "$(git rev-parse "origin/$head")" ] || die "local '$head' differs from origin; push or pull first"

dir=.ai/tmp/review
media="$(pwd -W 2>/dev/null || pwd)/.ai/tmp/media" # absolute, in Windows form under Git Bash, so Codex's view_image can open it
rm -rf "$dir" "$media"
mkdir -p "$dir" "$media"
gh pr view "$PR" --json title,body,comments,reviews,headRefName,headRefOid > "$dir/pr.json"
pr_diff > "$dir/pr.diff"
# No code diff yet: a plan PR. Codex then reviews the plan in the PR body, not code it cannot find.
plan_only=0
[ -s "$dir/pr.diff" ] || plan_only=1
# The cap is per phase: plan reviews and code reviews each get CAP rounds; the count restarts at the first code push.
# Only runs that produced a verdict count. Comments from before phase tags existed count toward neither phase.
phase=code
[ "$plan_only" = 1 ] && phase=plan
PHASE_TAG="<!-- phase: $phase -->"
done_rounds=$(gh pr view "$PR" --json comments -q "[.comments[].body | select((startswith(\"$MARK\") or startswith(\"<!-- fallback-review: gemini -->\") or startswith(\"<!-- fallback-review: claude -->\")) and contains(\"$PHASE_TAG\"))] | length")
round=$((done_rounds + 1))
if [ "$round" -gt "$CAP" ]; then
  echo "CAP REACHED: $done_rounds Codex $phase reviews already on PR #$PR. Run the final Claude review (REVIEW.md \"At the cap\")."
  exit 20
fi
# Gemini (advisory, scripts/review-gemini.sh) reviews plans in round 1, or again with GEMINI_RERUN=1; never code.
gemini_run=0
if [ "${GEMINI_REVIEW:-1}" = 0 ]; then gemini_note="not run (GEMINI_REVIEW=0)"
elif [ "$phase" != plan ]; then gemini_note="not run (code phase)"
elif [ "$round" -gt 1 ] && [ "${GEMINI_RERUN:-0}" != 1 ]; then gemini_note="not run (plan round $round; GEMINI_RERUN=1 reruns it)"
else gemini_run=1
fi
# Owner direction 2026-11-27: rounds 1-3 Luna low; 4-9 Terra low; 10-12 Sol medium.
if [ "$round" -le 3 ]; then MODEL=gpt-6-luna; RL=low
elif [ "$round" -le 9 ]; then MODEL=gpt-6.1-terra; RL=low
else MODEL=gpt-6.2-sol; RL=medium
fi
EFFORT=${EFFORT:-$RL}
issue_ref="Issue #$ISSUE"
if [ "$ISSUE" = none ]; then
  issue_ref="the scope note (no Issue: the PR body states the scope)"
  echo '{"note":"No Issue: owner-directed PR. The PR body states the scope."}' > "$dir/issue.json"
else
  gh issue view "$ISSUE" --json title,body,comments > "$dir/issue.json"
fi
mkdir -p "$dir/modules"
for f in WORKFLOW.md REVIEW.md OWNER.md; do
  gh api "repos/$SHARED/contents/$f" -H "Accept: application/vnd.github.raw" > "$dir/$f"
done
# Fetch only modules explicitly declared in .ai/PROJECT.md "Shared workflow modules" (ignores words in descriptions).
mod_names=$(sed -n '/^## Shared workflow modules/,/^## /p' .ai/PROJECT.md | sed '1d;$ { /^## /d; }' | tr -d '\r' | while IFS= read -r line; do
  line=${line#"${line%%[![:space:]]*}"}
  [ -z "$line" ] && continue
  case "$line" in
    -*) line=${line#-}; line=${line#"${line%%[![:space:]]*}"}; line=${line%%:*}; line=${line%% *}; printf '%s\n' "${line//\`/}" ;;
    *) printf '%s\n' "$line" | tr ',' '\n' | sed 's/`//g; s/^[[:space:]]*//; s/[[:space:]]*$//' ;;
  esac
done)
if [ -n "$mod_names" ]; then
  for m in $(gh api "repos/$SHARED/contents/modules" -q '.[].name' | tr -d '\r'); do
    if printf '%s\n' "$mod_names" | grep -qxF "${m%.md}"; then
      gh api "repos/$SHARED/contents/modules/$m" -H "Accept: application/vnd.github.raw" > "$dir/modules/$m"
    fi
  done
fi

# Media: images and videos from release tags named in the PR body or comments.
echo "# Evidence media" > "$media/index.md"
# index_folder <dir> <origin>: lists images and turns videos into sampled frames.
index_folder() {
  local d=$1 origin=$2 v i out
  while IFS= read -r v; do
    if ! command -v ffmpeg >/dev/null; then echo "- $v ($origin): video not sampled, ffmpeg missing" >> "$media/index.md"; continue; fi
    out="${v%.*}_frames"
    mkdir -p "$out"
    # shortcut: one frame every 5 s, at most 24; raise for long clips if a review needs more.
    ffmpeg -loglevel error -i "$v" -vf fps=1/5 -frames:v 24 "$out/t%03d.jpg"
    echo "- $v ($origin): sampled frames in $out (frame N is at about (N-1)*5 s)" >> "$media/index.md"
    rm -f "$v" # frames are what Codex views; the original stays in its release or the repository.
  done < <(find "$d" -type f \( -iname '*.mp4' -o -iname '*.webm' -o -iname '*.mov' \))
  while IFS= read -r i; do
    echo "- $i ($origin)" >> "$media/index.md"
  done < <(find "$d" -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.gif' -o -iname '*.webp' \) ! -path '*_frames/*')
}
# 1. Release assets from tags linked in the PR body or comments.
tags=$(grep -oE 'releases/tag/[A-Za-z0-9._-]+' "$dir/pr.json" | sed 's#releases/tag/##' | sort -u || true)
for tag in $tags; do
  gh release download "$tag" -D "$media/release/$tag" -p '*.png' -p '*.jpg' -p '*.jpeg' -p '*.mp4' -p '*.webm' --clobber 2>/dev/null || continue
  index_folder "$media/release/$tag" "release $tag"
done
# 2. Media the PR adds or changes in the repository (copied from the checked-out head).
{ pr_diff --name-only | grep -iE '\.(png|jpe?g|gif|webp|mp4|webm|mov)$' || true; } | while IFS= read -r f; do
  [ -f "$f" ] || continue # deleted by the PR
  mkdir -p "$media/pr/$(dirname "$f")"
  cp "$f" "$media/pr/$f"
done
[ -d "$media/pr" ] && index_folder "$media/pr" "committed in the PR"
# Images pasted into PR comments (github.com/user-attachments) cannot be downloaded here; evidence goes in a draft release (modules/media.md).
has_media=$(grep -c '^- ' "$media/index.md" || true)

milestone_line=""
[ -n "${MILESTONE_RUN:-}" ] && milestone_line="Milestone run \"$MILESTONE_RUN\": owner checks are deferred to milestone end (do not block on them, but require the PR to list them)."
media_line="No evidence media."
[ "$has_media" -gt 0 ] && media_line="Evidence media is listed in $media/index.md (absolute paths; video frames in _frames folders). Inspect every image with your view_image tool directly (never a browser or computer use) and verify PR claims. Videos are sampled frames only."

if [ "$plan_only" = 1 ]; then
  review_items="- Plan (PR body, no code diff yet): verify Issue scope, acceptance criteria, files, reused components/helpers, splits >=300 lines, verification commands, and REVIEW.md \"Plan-only PRs\". Do not ask for code or tests.
- Scope: nothing outside Issue, nothing required missing.
- Earlier review comments on this PR: verify all required changes are addressed.
- Review consolidation comments (<!-- review-consolidation -->): verify accepted Gemini findings are reflected and rejections have technical reasons (Gemini is advisory; you decide)."
else
  review_items="- Correctness: changed code, edge cases, failure paths.
- Scope: nothing outside Issue, nothing required missing.
- Tests: .ai/PROJECT.md task checks and whether reported output supports claims.
- Earlier review comments on this PR: verify all required changes are addressed.
- File size (WORKFLOW.md \"Keep files small\"): code/markup >500 lines is a required change; near 300 lines and grown should split (Markdown, generated, vendored, lock, skills/, mods/ exempt)."
  # Frontend checks only when the diff touches web source files outside vendored folders.
  if grep -iE '^diff --git a/.* b/.*\.(tsx|jsx|ts|js|mjs|vue|svelte|razor|cshtml|css|scss)$' "$dir/pr.diff" | grep -qvE ' b/(mods|skills)/'; then
    review_items="$review_items
- Frontend UI (.tsx/.jsx/.vue/.svelte/.razor): WORKFLOW.md \"Reuse before you build\" (search .ai/PROJECT.md \"Shared code\" for reusable/extensible components; flag forks/duplicates), shared layout across same-kind screens, props/state (no derived state copies, stable keys, effect deps/cleanup), loading/empty/error states, accessibility.
- Frontend non-UI (hooks/utils/stores/API/types): helper/hook duplication, hook rules, async races/unhandled rejections/unmount cancellation, import side effects, API type match. Review non-browser .ts/.js under correctness only."
  fi
fi
prompt=$(cat <<EOF
Independent read-only reviewer. All inputs are local; do not query GitHub.
Read .ai/tmp/review/ (WORKFLOW.md, REVIEW.md, OWNER.md, listed modules/), .ai/PROJECT.md, its state file (default .ai/STATE.md), PR #$PR (.ai/tmp/review/pr.json, .ai/tmp/review/pr.diff), and $issue_ref (.ai/tmp/review/issue.json). Checked-out branch is PR head.
$media_line

Review against Issue:
$review_items
Tag each check: code inspection, viewed media, reported result, or executed. If a needed file is unreadable, report it without a verdict.
All files are UTF-8 (decode as UTF-8, e.g. python -X utf8 or Get-Content -Encoding utf8; mojibake is a local decoding error).
$milestone_line

End with exactly this block and nothing after it:

REVIEW STATUS: <ACCEPTED, NEED CHANGES or DECLINED>
ROUND: $round of $CAP
SCOPE: <Issue/PR and approved scope reviewed>
FINDINGS: <specific evidence; verified vs not verified>
REQUIRED CHANGES: <numbered, actionable, in-scope corrections, or "None">
EOF
)

# Load provider fallback chain (Codex -> Gemini -> Claude). Adopting repos fetch it into .ai/tmp/ like review-gemini.sh.
fb_helper="$(dirname "$0")/review-fallback.sh"
if [ "$(basename "$(dirname "$0")")" != scripts ]; then
  fb_helper=.ai/tmp/review-fallback.sh
  gh api "repos/$SHARED/contents/scripts/review-fallback.sh" -H "Accept: application/vnd.github.raw" > "$fb_helper" 2>/dev/null || rm -f "$fb_helper"
fi
[ -f "$fb_helper" ] && . "$fb_helper"
codex_skip=""
if [ "$codex_avail" = 0 ]; then codex_skip="codex not found"
elif declare -F codex_week_exhausted >/dev/null && codex_week_exhausted; then codex_skip="codex weekly usage >=97%"
fi
if [ -n "$codex_skip" ] && [ "${REVIEW_FALLBACK:-1}" != 0 ] && declare -F fallback_review >/dev/null; then
  fallback_review "$codex_skip" || true
  exit "$FB_EXIT"
fi

# Gemini starts in parallel. Adopting repos run this file as .ai/tmp/review.sh and fetch the helper from $SHARED each time.
gemini_pid=
if [ "$gemini_run" = 1 ]; then
  helper="$(dirname "$0")/review-gemini.sh"
  if [ "$(basename "$(dirname "$0")")" != scripts ]; then
    helper=.ai/tmp/review-gemini.sh
    gh api "repos/$SHARED/contents/scripts/review-gemini.sh" -H "Accept: application/vnd.github.raw" > "$helper" 2>/dev/null || rm -f "$helper"
  fi
  if [ -f "$helper" ]; then
    . "$helper"
    trap gemini_cleanup EXIT
    gemini_review & gemini_pid=$!
  else gemini_note="SKIPPED (helper unavailable)"
  fi
fi
# gemini_finish <post>: waits for Gemini, posts its comment only when Codex's round counts, prints the GEMINI: line.
gemini_finish() {
  if [ -n "$gemini_pid" ]; then
    wait "$gemini_pid" || true
    gemini_pid=
    gemini_note=$(cat "$dir/gemini.status" 2>/dev/null || echo "SKIPPED (no result)")
    if [ "$1" = 1 ] && [ -f "$dir/gemini-comment.md" ]; then
      gh pr comment "$PR" -F "$dir/gemini-comment.md" >/dev/null || gemini_note="SKIPPED (posting failed; comment in $dir/gemini-comment.md)"
    elif [ "$1" = 0 ] && declare -F gemini_cleanup >/dev/null; then
      gemini_cleanup
    fi
  fi
  [ "$1" = 1 ] && echo "GEMINI: $gemini_note"
  return 0
}
out="$dir/codex-review.md"
# Windows shells default to the ANSI codepage; make Python and other tools Codex runs decode UTF-8.
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 LC_ALL=C.UTF-8 LANG=C.UTF-8
for attempt in $(seq 1 "$ATTEMPTS"); do
  rm -f "$out"
  if timeout "$RUN_LIMIT" codex exec -m "$MODEL" -c model_reasoning_effort="$EFFORT" -s read-only -o "$out" "$prompt" < /dev/null > "$dir/codex-run-$attempt.log" 2>&1 \
     && grep -qE '^REVIEW STATUS: (ACCEPTED|NEED CHANGES|DECLINED)$' "$out" && verdict_ok "$(status_of "$out")" "$out"; then
    status=$(status_of "$out")
    { echo "$MARK"; echo "$PHASE_TAG"; echo "## Codex $phase review, round $round of $CAP"; echo; echo "\`codex exec -m $MODEL -c model_reasoning_effort=\"$EFFORT\" -s read-only\`, head \`$(git rev-parse --short HEAD)\`."; echo; cat "$out"; } > "$dir/comment.md"
    gh pr comment "$PR" -F "$dir/comment.md" >/dev/null
    gemini_finish 1
    echo "REVIEW STATUS: $status (round $round of $CAP)"
    codex_usage
    case "$status" in
      ACCEPTED) exit 0 ;;
      "NEED CHANGES") exit 10 ;;
      DECLINED) exit 11 ;;
    esac
  fi
  echo "review.sh: attempt $attempt produced no verdict; log in $dir/codex-run-$attempt.log" >&2
done
gemini_finish 0
if [ "${REVIEW_FALLBACK:-1}" != 0 ] && declare -F fallback_review >/dev/null; then
  fallback_review "Codex failed $ATTEMPTS attempts" || true
  exit "$FB_EXIT"
fi
echo "GEMINI: $gemini_note"
echo "FAILED: $ATTEMPTS Codex runs without a verdict. Report the logs in $dir to the owner; this does not count as a review."
exit 30
