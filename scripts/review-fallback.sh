# shellcheck shell=bash
# Provider fallback chain for scripts/review.sh: Codex -> Gemini (agy --mode plan) -> Claude (fable/opus read-only).
# Sourced by review.sh. Uses review.sh variables: dir media has_media prompt PR round phase PHASE_TAG CAP, status_of, verdict_ok, codex_usage.

FWT=.ai/tmp/gemini-worktree

fb_tree_state() {
  git status --porcelain
  { git diff; git diff --cached; git ls-files -o --exclude-standard -z | xargs -0 -r cat 2>/dev/null; } | md5sum
}

fb_wt_cleanup() {
  git worktree remove --force "$FWT" 2>/dev/null || rm -rf "$FWT"
  git worktree prune 2>/dev/null || true
}

# Returns 0 if Codex weekly usage is >=97% and its reset epoch is still in the future.
codex_week_exhausted() {
  local py u
  py=python; command -v python >/dev/null 2>&1 || py=python3
  u=$(codex_usage 2>/dev/null || true)
  [ -n "$u" ] || return 1
  "$py" - "$u" <<'PY' 2>/dev/null
import re, sys, time
text = sys.argv[1]
mu = re.search(r"CODEX USAGE:\s*5h\s+\d+%,\s*week\s+(\d+)%", text)
mr = re.search(r"CODEX WEEK RESETS:.*?\(epoch\s+(\d+)\)", text)
if mu and mr and int(mu.group(1)) >= 97 and int(mr.group(1)) > time.time():
    sys.exit(0)
sys.exit(1)
PY
}

# Backup 1: read-only Gemini acting reviewer in detached worktree. Sets FB_EXIT or FB_GEMINI_ERR.
fallback_gemini() {
  local codex_reason=$1 T=${GEMINI_TIMEOUT:-900} GRACE=${GEMINI_GRACE:-30} MIN_REM=${GEMINI_FALLBACK_MIN:-1}
  local py agy la settings r uout urc qv abs before t0 rc left elapsed files f sha t status
  FB_GEMINI_ERR=""
  py=python; command -v python >/dev/null 2>&1 || py=python3
  if [ -n "${AGY:-}" ]; then
    command -v "$AGY" >/dev/null 2>&1 || { FB_GEMINI_ERR="agy not found"; return 1; }
    agy=$AGY
  elif command -v agy >/dev/null 2>&1; then
    agy=agy
  else
    la=${LOCALAPPDATA:-$HOME/AppData/Local}
    command -v cygpath >/dev/null 2>&1 && la=$(cygpath -u "$la")
    agy="$la/agy/bin/agy"
    [ -x "$agy" ] || [ -x "$agy.exe" ] || { FB_GEMINI_ERR="agy not found"; return 1; }
  fi
  settings=$HOME/.gemini/antigravity-cli/settings.json
  if [ -f "$settings" ]; then
    r=$("$py" - "$settings" <<'PY' 2>/dev/null || echo unreadable
import json, sys
def has(o):
    if isinstance(o, dict): return any((k == "useG1Credits" and v is True) or has(v) for k, v in o.items())
    return isinstance(o, list) and any(has(v) for v in o)
try: print("true" if has(json.load(open(sys.argv[1], encoding="utf-8-sig"))) else "false")
except Exception: print("unreadable")
PY
)
    [ "$r" = false ] || { FB_GEMINI_ERR="useG1Credits guard ($r)"; return 1; }
  fi
  if [ "$MIN_REM" -gt 0 ]; then
    urc=0
    uout=$(timeout 30 "$agy" usage < /dev/null 2>&1) || urc=$?
    [ "$urc" -eq 0 ] || { FB_GEMINI_ERR="agy usage failed (exit $urc)"; return 1; }
    qv=$("$py" - "$MIN_REM" "$uout" <<'PY' 2>/dev/null || echo fail
import re, sys
mmin, text = int(sys.argv[1]), sys.argv[2]
wk = h5 = None
for ln in text.splitlines():
    if "Gemini Models" not in ln: continue
    m = re.search(r"Weekly Limit Remaining\s+(\d+)%", ln)
    if m: wk = int(m.group(1))
    m = re.search(r"Five Hour Limit Remaining\s+(\d+)%", ln)
    if m: h5 = int(m.group(1))
print("ok" if wk is not None and h5 is not None and wk >= mmin and h5 >= mmin else "low")
PY
)
    [ "$qv" = ok ] || { FB_GEMINI_ERR="quota exhausted or unreadable"; return 1; }
  fi
  git check-ignore -q .ai/tmp/ || { FB_GEMINI_ERR=".ai/tmp/ not gitignored"; return 1; }
  fb_wt_cleanup
  git worktree add -q --detach "$FWT" HEAD >/dev/null 2>&1 || { FB_GEMINI_ERR="cannot create worktree"; return 1; }
  mkdir -p "$FWT/.ai/tmp/review"
  cp -r "$dir/pr.json" "$dir/pr.diff" "$dir/issue.json" "$dir/WORKFLOW.md" "$dir/REVIEW.md" "$dir/OWNER.md" "$dir/modules" "$FWT/.ai/tmp/review/"

  local list gp media_arg=''
  files_under_fb() { local x; for x in "$1"/**; do [ -f "$x" ] && printf '%s\n' "$x"; done; }
  list=$(cd "$FWT" && shopt -s globstar dotglob nullglob && {
    files_under_fb .ai/tmp/review
    for x in .ai/PROJECT.md .ai/STATE.md STATE.md; do [ -f "$x" ] && printf '%s\n' "$x"; done
  } | sort)
  if [ "$has_media" -gt 0 ]; then
    media_arg=$media
    list="$list
$(shopt -s globstar dotglob nullglob; files_under_fb "$media")"
  fi
  gp="${prompt//view_image tool/file-reading tool}

Do not run shell commands of any kind (no ls, cat, grep, find, git, python). Read files only with your file-reading tool, and only these paths:
$list"
  abs=$(pwd)/$dir
  run_fb_agy() {
    local sec=$2 args=(--mode plan --output-format json --print-timeout "${2}s")
    [ -n "${GEMINI_MODEL:-}" ] && args=(--model "$GEMINI_MODEL" "${args[@]}")
    [ -n "$media_arg" ] && args+=(--add-dir "$media_arg")
    ( cd "$FWT" && timeout -k 10 "$((sec + GRACE))" "$agy" "${args[@]}" -p "$1" < /dev/null > "$abs/fb-gemini-run.json" 2> "$abs/fb-gemini-run.log" )
  }
  parse_fb_agy() {
    "$py" - "$dir" <<'PY'
import json, sys
d = sys.argv[1]
try: j = json.load(open(d + "/fb-gemini-run.json", encoding="utf-8"))
except Exception: j = {}
j = j if isinstance(j, dict) else {}
open(d + "/fb-gemini-review.md", "w", encoding="utf-8").write(str(j.get("response") or ""))
open(d + "/fb-gemini-usage.txt", "w", encoding="utf-8").write(json.dumps(j["usage"], separators=(",", ":")) if j.get("usage") else "not reported")
open(d + "/fb-gemini-error.txt", "w", encoding="utf-8").write(str(j.get("error") or ""))
PY
  }
  before=$(fb_tree_state); t0=$(date +%s); rc=0
  run_fb_agy "$gp" "$T" || rc=$?
  parse_fb_agy
  if [ "$rc" -ne 124 ] && [ ! -s "$dir/fb-gemini-review.md" ] && grep -q 'no output produced' "$dir/fb-gemini-run.log" 2>/dev/null; then
    left=$((T - ($(date +%s) - t0)))
    if [ "$left" -lt 60 ]; then rc=124
    else rc=0; run_fb_agy "$gp
The previous attempt was denied because it ran a shell command. Use only the file-reading tool on the listed paths." "$left" || rc=$?; parse_fb_agy
    fi
  fi
  elapsed=$(($(date +%s) - t0))
  files=$(git -C "$FWT" status --porcelain | head -5 | sed 's/^...//' | tr '\n' ' ')
  fb_wt_cleanup
  [ -z "$files" ] || { FB_GEMINI_ERR="Gemini modified worktree: $files"; return 1; }
  [ "$(fb_tree_state)" = "$before" ] || { FB_GEMINI_ERR="main checkout changed"; return 1; }
  [ "$rc" -ne 124 ] && [ "$rc" -ne 137 ] || { FB_GEMINI_ERR="timeout after ${T}s"; return 1; }
  f="$dir/fb-gemini-review.md"
  if [ "$rc" -ne 0 ] || ! { grep -qE '^REVIEW STATUS: (ACCEPTED|NEED CHANGES|DECLINED)$' "$f" && verdict_ok "$(status_of "$f")" "$f"; }; then
    FB_GEMINI_ERR="no valid verdict (exit $rc)"; return 1
  fi
  sha=$(git rev-parse --short HEAD); t=$(cat "$dir/fb-gemini-usage.txt"); status=$(status_of "$f")
  { echo "<!-- fallback-review: gemini -->"; echo "$PHASE_TAG"; echo "## Gemini fallback $phase review, round $round of $CAP"; echo
    echo "Fallback from Codex ($codex_reason). \`agy --mode plan --output-format json\`, model ${GEMINI_MODEL:-agy default}, head \`$sha\`, $elapsed s, usage $t."; echo
    cat "$f"; } > "$dir/comment.md"
  gh pr comment "$PR" -F "$dir/comment.md" >/dev/null
  echo "GEMINI: acting reviewer (fallback from Codex: $codex_reason)"
  echo "REVIEW PROVIDER: gemini (fallback)"
  echo "REVIEW STATUS: $status (round $round of $CAP)"
  codex_usage
  case "$status" in ACCEPTED) FB_EXIT=0 ;; "NEED CHANGES") FB_EXIT=10 ;; DECLINED) FB_EXIT=11 ;; esac
  return 0
}

# Backup 2: read-only Claude acting reviewer (fable -> opus).
fallback_claude() {
  local codex_reason=$1 gemini_reason=$2 cbin=${CLAUDE_BIN:-claude} model=${CLAUDE_FALLBACK_MODEL:-fable} alt=${CLAUDE_FALLBACK_ALT:-opus}
  local T=${CLAUDE_FALLBACK_TIMEOUT:-600} before rc f sha status
  FB_CLAUDE_ERR=""
  [ "${CLAUDE_FALLBACK:-1}" != 0 ] || { FB_CLAUDE_ERR="disabled (CLAUDE_FALLBACK=0)"; return 1; }
  command -v "$cbin" >/dev/null 2>&1 || { FB_CLAUDE_ERR="claude CLI not found"; return 1; }
  before=$(fb_tree_state); rc=0
  timeout -k 10 "$((T + 30))" "$cbin" -p --model "$model" --fallback-model "$alt" --permission-mode plan --tools Read,Glob,Grep "$prompt" < /dev/null > "$dir/fb-claude-review.md" 2> "$dir/fb-claude-run.log" || rc=$?
  [ "$(fb_tree_state)" = "$before" ] || { FB_CLAUDE_ERR="checkout modified during Claude fallback"; return 1; }
  [ "$rc" -ne 124 ] && [ "$rc" -ne 137 ] || { FB_CLAUDE_ERR="timeout after ${T}s"; return 1; }
  f="$dir/fb-claude-review.md"
  if [ "$rc" -ne 0 ] || ! { grep -qE '^REVIEW STATUS: (ACCEPTED|NEED CHANGES|DECLINED)$' "$f" && verdict_ok "$(status_of "$f")" "$f"; }; then
    FB_CLAUDE_ERR="no valid verdict (exit $rc)"; return 1
  fi
  sha=$(git rev-parse --short HEAD); status=$(status_of "$f")
  { echo "<!-- fallback-review: claude -->"; echo "$PHASE_TAG"; echo "## Claude fallback $phase review ($model), round $round of $CAP"; echo
    echo "Fallback from Codex ($codex_reason) and Gemini ($gemini_reason), head \`$sha\`. Same-family read-only review: Low/Medium risk may merge on ACCEPTED; **High-risk tasks (auth, payments, saves, networking, security, migrations) must pause for owner approval.**"; echo
    cat "$f"; } > "$dir/comment.md"
  gh pr comment "$PR" -F "$dir/comment.md" >/dev/null
  echo "GEMINI: SKIPPED ($gemini_reason)"
  echo "REVIEW PROVIDER: claude (fallback)"
  echo "REVIEW STATUS: $status (round $round of $CAP)"
  codex_usage
  case "$status" in ACCEPTED) FB_EXIT=0 ;; "NEED CHANGES") FB_EXIT=10 ;; DECLINED) FB_EXIT=11 ;; esac
  return 0
}

# Runs Gemini -> Claude fallback chain. Sets FB_EXIT (0/10/11/30) and returns 0 when a verdict posted, 1 otherwise.
fallback_review() {
  local codex_reason=$1
  FB_EXIT=30
  if fallback_gemini "$codex_reason"; then return 0; fi
  if fallback_claude "$codex_reason" "$FB_GEMINI_ERR"; then return 0; fi
  echo "FAILED: Codex ($codex_reason), Gemini ($FB_GEMINI_ERR), and Claude ($FB_CLAUDE_ERR) produced no verdict."
  return 1
}
