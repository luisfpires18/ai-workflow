#!/usr/bin/env bash
# Read-only repository investigation through Antigravity CLI (agy --mode plan).
# Usage: bash scripts/investigate-gemini.sh <task-id> <prompt-or-issue-file> [focus-dir]
# Writes .ai/tmp/brief-<task-id>.md (<=80 lines) and prints INVESTIGATE: OK (...) or INVESTIGATE: SKIPPED (<reason>).
# Exit codes: 0 on OK or SKIPPED (fail-open to native Claude), 2 on invalid arguments.
set -euo pipefail

usage() { echo "usage: investigate-gemini.sh <task-id> <prompt-or-issue-file> [focus-dir]" >&2; exit 2; }
[ $# -ge 2 ] && [ $# -le 3 ] || usage
TASK_ID=$1; PROMPT_ARG=$2; FOCUS_DIR=${3:-}

if [[ ! "$TASK_ID" =~ ^[A-Za-z0-9._-]+$ ]] || [ "$TASK_ID" = "." ] || [ "$TASK_ID" = ".." ]; then
  echo "investigate-gemini.sh: invalid task-id '$TASK_ID'" >&2; exit 2
fi
if [ -f "$PROMPT_ARG" ]; then PROMPT_TEXT=$(cat "$PROMPT_ARG"); else PROMPT_TEXT=$PROMPT_ARG; fi
[ -n "$(printf '%s' "$PROMPT_TEXT" | tr -d '[:space:]')" ] || { echo "investigate-gemini.sh: prompt is empty" >&2; exit 2; }

PY=python; command -v python >/dev/null 2>&1 || PY=python3

check_focus_dir() { # check_focus_dir <base-dir> <rel-dir>
  "$PY" - "$1" "$2" <<'PY'
import os, re, sys
base, rel = sys.argv[1], sys.argv[2]
if not rel or rel.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", rel): sys.exit(1)
if any(p == ".." for p in re.split(r"[\\/]+", rel.rstrip("/\\"))): sys.exit(1)
target = os.path.join(base, rel)
if not os.path.isdir(target): sys.exit(1)
rb, rt = os.path.realpath(base), os.path.realpath(target)
try: common = os.path.commonpath([rb, rt])
except ValueError: sys.exit(1)
sys.exit(0 if os.path.normcase(common) == os.path.normcase(rb) else 1)
PY
}

if [ -n "$FOCUS_DIR" ] && ! check_focus_dir "." "$FOCUS_DIR"; then
  echo "investigate-gemini.sh: invalid or escaping focus-dir '$FOCUS_DIR'" >&2; exit 2
fi

BRIEF=".ai/tmp/brief-$TASK_ID.md"
WT=".ai/tmp/gemini-investigate-$TASK_ID"
RUN_DIR=".ai/tmp/gemini-investigate-run-$TASK_ID"
WT_CREATED=0

skip() { rm -f "$BRIEF"; echo "INVESTIGATE: SKIPPED ($1)"; exit 0; }
cleanup() {
  if [ "$WT_CREATED" -eq 1 ] || [ -e "$WT" ]; then
    git worktree remove --force "$WT" >/dev/null 2>&1 || rm -rf "$WT"
    git worktree prune >/dev/null 2>&1 || true
  fi
  rm -rf "$RUN_DIR"
}
trap cleanup EXIT

tree_state() {
  git status --porcelain
  { git diff; git diff --cached; git ls-files -o --exclude-standard -z | xargs -0 -r cat 2>/dev/null; } | md5sum
}

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || skip "not inside a git repository"
git check-ignore -q .ai/tmp/ || skip ".ai/tmp/ is not gitignored"
mkdir -p .ai/tmp "$RUN_DIR"

# 1. Locate agy (AGY env -> PATH -> %LOCALAPPDATA%/agy/bin/agy).
if [ -n "${AGY:-}" ]; then
  command -v "$AGY" >/dev/null 2>&1 || skip "agy not found"
elif command -v agy >/dev/null 2>&1; then
  AGY=agy
else
  LA=${LOCALAPPDATA:-$HOME/AppData/Local}
  command -v cygpath >/dev/null 2>&1 && LA=$(cygpath -u "$LA")
  AGY="$LA/agy/bin/agy"
  [ -x "$AGY" ] || [ -x "$AGY.exe" ] || skip "agy not found"
fi

# 2. Credits guard: useG1Credits true at any depth skips. Never edits settings.
SETTINGS="$HOME/.gemini/antigravity-cli/settings.json"
if [ -f "$SETTINGS" ]; then
  CRED_STATE=$("$PY" - "$SETTINGS" <<'PY' 2>/dev/null || echo unreadable
import json, sys
def has_true(o):
    if isinstance(o, dict): return any((k == "useG1Credits" and v is True) or has_true(v) for k, v in o.items())
    return isinstance(o, list) and any(has_true(v) for v in o)
try: print("true" if has_true(json.load(open(sys.argv[1], encoding="utf-8-sig"))) else "false")
except Exception: print("unreadable")
PY
)
  case "$CRED_STATE" in
    false) ;;
    true) skip "useG1Credits is true in $SETTINGS" ;;
    *) skip "cannot read $SETTINGS, so useG1Credits cannot be checked" ;;
  esac
fi

# 3. Quota guard via `agy usage` TSV (fail closed unless GEMINI_MIN_REMAINING=0).
MIN_REM=${GEMINI_MIN_REMAINING:-10}
[[ "$MIN_REM" =~ ^[0-9]+$ ]] || skip "invalid GEMINI_MIN_REMAINING=$MIN_REM"
if [ "$MIN_REM" -gt 0 ]; then
  USAGE_RC=0
  USAGE_OUT=$(timeout 30 "$AGY" usage < /dev/null 2>&1) || USAGE_RC=$?
  [ "$USAGE_RC" -eq 0 ] || skip "quota check failed (exit $USAGE_RC)"
  QUOTA_VERDICT=$("$PY" - "$MIN_REM" "$USAGE_OUT" <<'PY' 2>/dev/null || echo "fail"
import re, sys
min_rem, text = int(sys.argv[1]), sys.argv[2]
week = h5 = None
for line in text.splitlines():
    if "Gemini Models" not in line: continue
    m = re.search(r"Weekly Limit Remaining\s+(\d+)%", line)
    if m: week = int(m.group(1))
    m = re.search(r"Five Hour Limit Remaining\s+(\d+)%", line)
    if m: h5 = int(m.group(1))
if week is None or h5 is None: print("fail")
elif week < min_rem or h5 < min_rem: print(f"low:{h5}:{week}")
else: print(f"ok:{h5}:{week}")
PY
)
  case "$QUOTA_VERDICT" in
    ok:*) ;;
    low:*) IFS=: read -r _ Q5 QW <<<"$QUOTA_VERDICT"; skip "quota low (5h ${Q5}%, week ${QW}% remaining)" ;;
    *) skip "quota check failed (unparseable output)" ;;
  esac
fi

# 4. Detached read-only worktree at HEAD (stale worktree for same task-id removed first).
git worktree remove --force "$WT" >/dev/null 2>&1 || rm -rf "$WT"
git worktree prune >/dev/null 2>&1 || true
git worktree add -q --detach "$WT" HEAD >/dev/null 2>&1 || skip "cannot create worktree $WT"
WT_CREATED=1
if [ -n "$FOCUS_DIR" ] && ! check_focus_dir "$WT" "$FOCUS_DIR"; then
  echo "investigate-gemini.sh: focus-dir '$FOCUS_DIR' is missing, untracked, or escapes worktree" >&2; exit 2
fi

# 5. Build read-only investigation prompt and run agy --mode plan.
FOCUS_NOTE=""
[ -n "$FOCUS_DIR" ] && FOCUS_NOTE="Prioritize inspecting '$FOCUS_DIR/' first as your starting point; you may also read directly referenced callers or helpers elsewhere in this worktree."
FULL_PROMPT="You are performing a read-only pre-plan repository investigation.
Do not run shell commands of any kind (no ls, cat, grep, find, git, python) and do not create, edit, or delete any files. Read files only with your file-reading tool.
${FOCUS_NOTE}
Return a compact Markdown brief (under 65 lines) with four short sections:
1. Relevant files & symbols (exact paths)
2. Call paths & dependencies
3. Reusable helpers & existing patterns
4. Risks, edge cases & constraints

Task / investigation scope:
${PROMPT_TEXT}"

T=${GEMINI_TIMEOUT:-600}; GRACE=${GEMINI_GRACE:-30}
ABS_RUN=$(pwd)/$RUN_DIR; SHA=$(git rev-parse --short HEAD); MODEL_LABEL=${GEMINI_MODEL:-agy-default}

run_agy() { # run_agy <prompt> <seconds>
  local sec=$2 args=(--mode plan --output-format json --print-timeout "${2}s")
  [ -n "${GEMINI_MODEL:-}" ] && args=(--model "$GEMINI_MODEL" "${args[@]}")
  ( cd "$WT" && timeout -k 10 "$((sec + GRACE))" "$AGY" "${args[@]}" -p "$1" < /dev/null > "$ABS_RUN/run.json" 2> "$ABS_RUN/run.log" )
}
parse_run() {
  "$PY" - "$RUN_DIR" <<'PY'
import json, sys
d = sys.argv[1]
try: j = json.load(open(d + "/run.json", encoding="utf-8"))
except Exception: j = {}
j = j if isinstance(j, dict) else {}
open(d + "/response.md", "w", encoding="utf-8").write(str(j.get("response") or ""))
open(d + "/usage.txt", "w", encoding="utf-8").write(json.dumps(j["usage"], separators=(",", ":")) if j.get("usage") else "not reported")
open(d + "/error.txt", "w", encoding="utf-8").write(str(j.get("error") or ""))
PY
}
denied() { [ ! -s "$RUN_DIR/response.md" ] && grep -q 'no output produced' "$RUN_DIR/run.log" 2>/dev/null; }

BEFORE=$(tree_state); T0=$(date +%s); RC=0
run_agy "$FULL_PROMPT" "$T" || RC=$?
parse_run
if [ "$RC" -ne 124 ] && denied; then
  LEFT=$((T - ($(date +%s) - T0)))
  if [ "$LEFT" -lt 60 ]; then RC=124
  else
    RC=0
    run_agy "$FULL_PROMPT

The previous attempt was denied because it ran a shell command. Use only the file-reading tool." "$LEFT" || RC=$?
    parse_run
  fi
fi
ELAPSED=$(($(date +%s) - T0))

# 6. Isolation checks: detached worktree must be clean and main checkout unchanged.
WT_FILES=$(git -C "$WT" status --porcelain | head -5 | sed 's/^...//' | tr '\n' ' ')
[ -z "$WT_FILES" ] || skip "Gemini modified the worktree: $WT_FILES"
[ "$(tree_state)" = "$BEFORE" ] || skip "main checkout changed during Gemini investigation"

# 7. Classify outcome and emit deterministic <=80-line brief.
[ "$RC" -ne 124 ] && [ "$RC" -ne 137 ] || skip "timeout after ${T}s"
denied && skip "command permission denied"
if [ "$RC" -ne 0 ] || [ -z "$(tr -d '[:space:]' < "$RUN_DIR/response.md")" ]; then
  if cat "$RUN_DIR/error.txt" "$RUN_DIR/run.log" 2>/dev/null | grep -qiE 'quota|exhaust|429|rate limit'; then skip "quota"
  elif cat "$RUN_DIR/error.txt" "$RUN_DIR/run.log" 2>/dev/null | grep -qi 'authentication'; then skip "not signed in; run agy once"
  elif [ "$RC" -ne 0 ]; then skip "agy failed (exit $RC)"
  else skip "no output"
  fi
fi

USAGE_TEXT=$(cat "$RUN_DIR/usage.txt")
"$PY" - "$RUN_DIR/response.md" "$BRIEF" "$TASK_ID" "$MODEL_LABEL" "$SHA" "$ELAPSED" "$USAGE_TEXT" <<'PY'
import sys
src, dst, task_id, model, sha, elapsed, usage = sys.argv[1:8]
body = open(src, encoding="utf-8", errors="replace").read().replace("\r\n", "\n").replace("\r", "\n").splitlines()
while body and not body[-1].strip(): body.pop()
header = [
    "<!-- gemini-investigation -->",
    f"# Gemini Investigation Brief: {task_id}",
    f"status: OK | provider: antigravity | model: {model} | task: {task_id} | head: {sha} | duration: {elapsed}s | usage: {usage}",
    "",
]
max_body = 80 - len(header)
if len(body) > max_body: body = body[: max_body - 1] + ["<!-- truncated to 80 lines -->"]
lines = header + body
assert len(lines) <= 80
open(dst, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
PY
echo "INVESTIGATE: OK ($BRIEF)"
