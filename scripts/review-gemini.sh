# shellcheck shell=bash
# Advisory Gemini plan review through Antigravity CLI (agy). Sourced by review.sh; REVIEW.md "Gemini plan review" describes it.
# gemini_review runs in the background and writes $dir/gemini.status (a verdict or "SKIPPED (<reason>)") and, on a verdict,
# $dir/gemini-comment.md. It never fails the caller. Uses these review.sh variables: dir media has_media prompt PR round, status_of, verdict_ok.
GWT=.ai/tmp/gemini-worktree

# Path list plus a hash of tracked and untracked content, so edits to already-changed files are caught too.
tree_state() { git status --porcelain; { git diff; git ls-files -o --exclude-standard -z | xargs -0 -r cat 2>/dev/null; } | md5sum; }

gemini_cleanup() {
  git worktree remove --force "$GWT" 2>/dev/null || rm -rf "$GWT"
  git worktree prune
  [ ! -e "$GWT" ] || echo "could not remove $GWT; the next run removes it" >&2
  return 0
}

gemini_review() {
  set +e # this runs in the background: every failure below ends as SKIPPED, never as an exit
  local T=${GEMINI_TIMEOUT:-900} st="$dir/gemini.status" py settings r la sha t0 elapsed left rc=0 files list gp media_arg='' before f
  local abs
  abs=$(pwd)/$dir # run_agy changes directory, so its redirects need an absolute path
  skip() { echo "SKIPPED ($1)" > "$st"; }
  sha=$(git rev-parse --short HEAD)

  # 1. CLI. An explicit AGY is used as given. Otherwise PATH, then the installer's folder (older Git Bash shells miss it on PATH).
  if [ -n "${AGY:-}" ]; then
    command -v "$AGY" >/dev/null || { skip "agy not found"; return 0; }
  elif command -v agy >/dev/null; then AGY=agy
  else
    la=${LOCALAPPDATA:-$HOME/AppData/Local}
    command -v cygpath >/dev/null && la=$(cygpath -u "$la")
    AGY="$la/agy/bin/agy"
    [ -x "$AGY" ] || [ -x "$AGY.exe" ] || { skip "agy not found"; return 0; }
  fi

  py=python; command -v python >/dev/null || py=python3 # on Windows python3 can be the Store alias
  # 2. Credits guard: useG1Credits true at any depth means Gemini would spend AI credits. Never written by this script.
  settings=$HOME/.gemini/antigravity-cli/settings.json
  if [ -f "$settings" ]; then
    r=$("$py" - "$settings" <<'PY' 2>/dev/null
import json, sys
def has(o):
    if isinstance(o, dict):
        return any((k == "useG1Credits" and v is True) or has(v) for k, v in o.items())
    return isinstance(o, list) and any(has(v) for v in o)
try:
    print("true" if has(json.load(open(sys.argv[1], encoding="utf-8-sig"))) else "false")
except Exception:
    print("unreadable")
PY
)
    case "$r" in
      false) ;;
      true) skip "useG1Credits is true in $settings; Gemini would spend AI credits"; return 0 ;;
      *) skip "cannot read $settings, so useG1Credits cannot be checked"; return 0 ;;
    esac
  fi

  # 3-4. Disposable detached worktree at HEAD (review.sh checked that HEAD is the PR head).
  git check-ignore -q .ai/tmp/ || { skip ".ai/tmp/ is not gitignored"; return 0; }
  gemini_cleanup
  git worktree add -q --detach "$GWT" HEAD >/dev/null 2>&1 || { skip "cannot create $GWT"; return 0; }

  # 5. Input: the review files, with pr.json stripped of reviews and of every earlier reviewer or consolidation comment.
  mkdir -p "$GWT/.ai/tmp/review"
  cp -r "$dir/pr.json" "$dir/pr.diff" "$dir/issue.json" "$dir/WORKFLOW.md" "$dir/REVIEW.md" "$dir/OWNER.md" "$dir/modules" "$GWT/.ai/tmp/review/"
  "$py" - "$dir/pr.json" "$GWT/.ai/tmp/review/pr.json" <<'PY' || { skip "cannot filter pr.json"; return 0; }
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
bad = ("<!-- codex-review -->", "<!-- gemini-review -->", "<!-- review-consolidation -->")
keep = {k: d[k] for k in ("title", "body", "headRefName", "headRefOid") if k in d}
keep["comments"] = [c for c in d.get("comments", []) if not any(b in c.get("body", "") for b in bad) and not c.get("body", "").startswith("## Final Claude review")]
json.dump(keep, open(sys.argv[2], "w", encoding="utf-8"))
PY
  # The path list is built with bash globs (no external commands): recursive, hidden files included, spaces kept.
  files_under() { local f; for f in "$1"/**; do [ -f "$f" ] && printf '%s\n' "$f"; done; }
  list=$(cd "$GWT" && shopt -s globstar dotglob nullglob && {
    files_under .ai/tmp/review
    for f in .ai/PROJECT.md .ai/STATE.md STATE.md; do [ -f "$f" ] && printf '%s\n' "$f"; done
  } | sort)
  if [ "$has_media" -gt 0 ]; then
    media_arg=$media
    list="$list
$(shopt -s globstar dotglob nullglob; files_under "$media")"
  fi
  # The prompt without the earlier-review bullets, which Gemini never sees; "view_image" becomes a plain file read.
  gp=$(printf '%s\n' "${prompt//view_image tool/file-reading tool}" | grep -v -e '^- Earlier review comments' -e '^- Review consolidation comments')
  gp="$gp

Do not run shell commands of any kind (no ls, cat, grep, find, git, python). Headless mode cannot approve them and the run fails. Read files only with your file-reading tool, and only these paths:
$list"

  # 6. Run. One attempt, plus one retry only for the command-permission denial; both share the T budget.
  run_agy() { # run_agy <prompt> <seconds>
    ( cd "$GWT" && timeout -k 10 "$(($2 + ${GEMINI_GRACE:-30}))" "$AGY" ${GEMINI_MODEL:+--model "$GEMINI_MODEL"} --mode plan --output-format json --print-timeout "$2s" ${media_arg:+--add-dir "$media_arg"} -p "$1" < /dev/null > "$abs/gemini-run.json" 2> "$abs/gemini-run.log" )
  }
  denied() { [ ! -s "$dir/gemini-review.md" ] && grep -q 'no output produced' "$dir/gemini-run.log"; }
  parse() { # writes gemini-review.md (response), gemini-usage.txt, gemini-error.txt from the run's JSON
    "$py" - "$dir" <<'PY'
import json, sys
d = sys.argv[1]
try:
    j = json.load(open(d + "/gemini-run.json", encoding="utf-8"))
except Exception:
    j = {}
j = j if isinstance(j, dict) else {}
open(d + "/gemini-review.md", "w", encoding="utf-8").write(str(j.get("response") or ""))
open(d + "/gemini-usage.txt", "w", encoding="utf-8").write(json.dumps(j["usage"], separators=(",", ":")) if j.get("usage") else "not reported")
open(d + "/gemini-error.txt", "w", encoding="utf-8").write(str(j.get("error") or ""))
PY
  }
  before=$(tree_state)
  t0=$(date +%s)
  run_agy "$gp" "$T"; rc=$?
  parse
  if [ "$rc" -ne 124 ] && denied; then
    left=$((T - ($(date +%s) - t0)))
    if [ "$left" -lt 60 ]; then rc=124
    else
      run_agy "$gp
The previous attempt was denied because it ran a shell command. Use only the file-reading tool on the listed paths." "$left"; rc=$?
      parse
    fi
  fi
  elapsed=$(($(date +%s) - t0))

  # 7. Isolation and detection only; nothing is ever reverted.
  files=$(git -C "$GWT" status --porcelain | head -5 | sed 's/^...//' | tr '\n' ' ')
  [ -z "$files" ] || { skip "Gemini modified the worktree: $files"; return 0; }
  if [ "$(tree_state)" != "$before" ]; then
    echo "review.sh: the main checkout changed during the Gemini run; check git status" >&2
    skip "main checkout changed during the Gemini run; check git status"; return 0
  fi

  # 8. Classify. The permission denial comes before quota and sign-in, so words in agy's hint cannot be misread.
  f="$dir/gemini-review.md"
  if [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then skip "timeout after ${T}s"; return 0; fi
  if denied; then skip "command permission denied"; return 0; fi
  if ! { grep -qE '^REVIEW STATUS: (ACCEPTED|NEED CHANGES|DECLINED)$' "$f" && verdict_ok "$(status_of "$f")" "$f"; }; then
    if cat "$dir/gemini-error.txt" "$dir/gemini-run.log" | grep -qiE 'quota|exhaust|429|rate limit'; then skip "quota"
    elif cat "$dir/gemini-error.txt" "$dir/gemini-run.log" | grep -qi 'authentication'; then skip "not signed in; run agy once"
    else skip "no verdict"
    fi
    return 0
  fi
  t=$(cat "$dir/gemini-usage.txt")
  { echo "<!-- gemini-review -->"; echo "## Gemini plan review (advisory), round $round"; echo
    echo "\`agy --mode plan --output-format json\`, model ${GEMINI_MODEL:-agy default}, head \`$sha\`, $elapsed s, usage $t. Advisory: Codex decides acceptance."; echo
    cat "$f"; } > "$dir/gemini-comment.md"
  status_of "$f" > "$st"
}
