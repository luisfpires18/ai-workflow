#!/usr/bin/env bash
# Read-only repository investigation chain: Gemini (agy --mode plan) -> Codex (read-only) -> Claude (native fallback).
# Usage: bash scripts/investigate-gemini.sh <task-id> <prompt-or-issue-file> [focus-dir]
# Writes .ai/tmp/brief-<task-id>.md (<=80 lines) and prints INVESTIGATE: OK (...) or INVESTIGATE: SKIPPED (<reason>).
# Exit codes: 0 on OK or SKIPPED (fail-open), 2 on invalid arguments.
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

skip_all() { rm -f "$BRIEF"; echo "INVESTIGATE: SKIPPED ($1)"; exit 0; }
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

ensure_clean_wt() {
  git worktree remove --force "$WT" >/dev/null 2>&1 || rm -rf "$WT"
  git worktree prune >/dev/null 2>&1 || true
  git worktree add -q --detach "$WT" HEAD >/dev/null 2>&1 || return 1
  WT_CREATED=1
  if [ -n "$FOCUS_DIR" ] && ! check_focus_dir "$WT" "$FOCUS_DIR"; then
    echo "investigate-gemini.sh: focus-dir '$FOCUS_DIR' is missing, untracked, or escapes worktree" >&2; exit 2
  fi
}

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || skip_all "not inside a git repository"
git check-ignore -q .ai/tmp/ || skip_all ".ai/tmp/ is not gitignored"
mkdir -p .ai/tmp "$RUN_DIR"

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
ABS_RUN=$(pwd)/$RUN_DIR; SHA=$(git rev-parse --short HEAD)

write_brief() { # write_brief <provider> <model> <elapsed> <meta_extra>
  "$PY" - "$RUN_DIR/response.md" "$BRIEF" "$TASK_ID" "$1" "$2" "$SHA" "$3" "$4" <<'PY'
import sys
src, dst, task_id, prov, model, sha, elapsed, extra = sys.argv[1:9]
body = open(src, encoding="utf-8", errors="replace").read().replace("\r\n", "\n").replace("\r", "\n").splitlines()
while body and not body[-1].strip(): body.pop()
header = [
    "<!-- gemini-investigation -->",
    f"# Gemini Investigation Brief: {task_id}",
    f"status: OK | provider: {prov} | model: {model} | task: {task_id} | head: {sha} | duration: {elapsed}s | {extra}",
    "",
]
max_body = 80 - len(header)
if len(body) > max_body: body = body[: max_body - 1] + ["<!-- truncated to 80 lines -->"]
lines = header + body
assert len(lines) <= 80
open(dst, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
PY
}

# Tier 1: Gemini (agy --mode plan). Sets GEMINI_ERR on skip/failure.
try_gemini() {
  GEMINI_ERR=""
  local agy la settings cred min_rem urc uout qv q5 qw before t0 rc left elapsed wt_files
  if [ -n "${AGY:-}" ]; then
    command -v "$AGY" >/dev/null 2>&1 || { GEMINI_ERR="agy not found"; return 1; }
    agy=$AGY
  elif command -v agy >/dev/null 2>&1; then agy=agy
  else
    la=${LOCALAPPDATA:-$HOME/AppData/Local}; command -v cygpath >/dev/null 2>&1 && la=$(cygpath -u "$la")
    agy="$la/agy/bin/agy"
    [ -x "$agy" ] || [ -x "$agy.exe" ] || { GEMINI_ERR="agy not found"; return 1; }
  fi
  settings="$HOME/.gemini/antigravity-cli/settings.json"
  if [ -f "$settings" ]; then
    cred=$("$PY" - "$settings" <<'PY' 2>/dev/null || echo unreadable
import json, sys
def has_true(o):
    if isinstance(o, dict): return any((k == "useG1Credits" and v is True) or has_true(v) for k, v in o.items())
    return isinstance(o, list) and any(has_true(v) for v in o)
try: print("true" if has_true(json.load(open(sys.argv[1], encoding="utf-8-sig"))) else "false")
except Exception: print("unreadable")
PY
)
    case "$cred" in
      false) ;;
      true) GEMINI_ERR="useG1Credits is true in $settings"; return 1 ;;
      *) GEMINI_ERR="cannot read $settings, so useG1Credits cannot be checked"; return 1 ;;
    esac
  fi
  min_rem=${GEMINI_MIN_REMAINING:-10}
  [[ "$min_rem" =~ ^[0-9]+$ ]] || { GEMINI_ERR="invalid GEMINI_MIN_REMAINING=$min_rem"; return 1; }
  if [ "$min_rem" -gt 0 ]; then
    urc=0; uout=$(timeout 30 "$agy" usage < /dev/null 2>&1) || urc=$?
    [ "$urc" -eq 0 ] || { GEMINI_ERR="quota check failed (exit $urc)"; return 1; }
    qv=$("$PY" - "$min_rem" "$uout" <<'PY' 2>/dev/null || echo "fail"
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
    case "$qv" in
      ok:*) ;;
      low:*) IFS=: read -r _ q5 qw <<<"$qv"; GEMINI_ERR="quota low (5h ${q5}%, week ${qw}% remaining)"; return 1 ;;
      *) GEMINI_ERR="quota check failed (unparseable output)"; return 1 ;;
    esac
  fi
  ensure_clean_wt || { GEMINI_ERR="cannot create worktree $WT"; return 1; }
  run_agy() {
    local sec=$2 args=(--mode plan --output-format json --print-timeout "${2}s")
    [ -n "${GEMINI_MODEL:-}" ] && args=(--model "$GEMINI_MODEL" "${args[@]}")
    ( cd "$WT" && timeout -k 10 "$((sec + GRACE))" "$agy" "${args[@]}" -p "$1" < /dev/null > "$ABS_RUN/run.json" 2> "$ABS_RUN/run.log" )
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
  before=$(tree_state); t0=$(date +%s); rc=0
  run_agy "$FULL_PROMPT" "$T" || rc=$?
  parse_run
  if [ "$rc" -ne 124 ] && denied; then
    left=$((T - ($(date +%s) - t0)))
    if [ "$left" -lt 60 ]; then rc=124
    else rc=0; run_agy "$FULL_PROMPT

The previous attempt was denied because it ran a shell command. Use only the file-reading tool." "$left" || rc=$?; parse_run
    fi
  fi
  elapsed=$(($(date +%s) - t0))
  wt_files=$(git -C "$WT" status --porcelain | head -5 | sed 's/^...//' | tr '\n' ' ')
  [ -z "$wt_files" ] || { GEMINI_ERR="Gemini modified the worktree: $wt_files"; return 1; }
  [ "$(tree_state)" = "$before" ] || { GEMINI_ERR="main checkout changed during Gemini investigation"; return 1; }
  [ "$rc" -ne 124 ] && [ "$rc" -ne 137 ] || { GEMINI_ERR="timeout after ${T}s"; return 1; }
  denied && { GEMINI_ERR="command permission denied"; return 1; }
  if [ "$rc" -ne 0 ] || [ -z "$(tr -d '[:space:]' < "$RUN_DIR/response.md")" ]; then
    if cat "$RUN_DIR/error.txt" "$RUN_DIR/run.log" 2>/dev/null | grep -qiE 'quota|exhaust|429|rate limit'; then GEMINI_ERR="quota"
    elif cat "$RUN_DIR/error.txt" "$RUN_DIR/run.log" 2>/dev/null | grep -qi 'authentication'; then GEMINI_ERR="not signed in; run agy once"
    elif [ "$rc" -ne 0 ]; then GEMINI_ERR="agy failed (exit $rc)"
    else GEMINI_ERR="no output"
    fi
    return 1
  fi
  write_brief "antigravity" "${GEMINI_MODEL:-agy-default}" "$elapsed" "usage: $(cat "$RUN_DIR/usage.txt")"
  echo "INVESTIGATE: OK ($BRIEF)"
  return 0
}

# Tier 2: Codex read-only fallback (protects review quota: week <80%, 5h <85%, fresh <=2h).
try_codex() {
  CODEX_ERR=""
  [ "${INVESTIGATE_CODEX_FALLBACK:-1}" != 0 ] || { CODEX_ERR="disabled"; return 1; }
  command -v codex >/dev/null 2>&1 || { CODEX_ERR="codex not found"; return 1; }
  local sdir rsh cand urc uout chome pchome max_age qv cmodel before t0 rc elapsed wt_files
  sdir=$(cd "$(dirname "$0")" && pwd)
  rsh=${INVESTIGATE_REVIEW_SH:-}
  if [ -z "$rsh" ]; then
    for cand in "$sdir/review.sh" ".ai/tmp/review.sh" "scripts/review.sh"; do [ -f "$cand" ] && { rsh=$cand; break; }; done
  fi
  [ -n "$rsh" ] && [ -f "$rsh" ] || { CODEX_ERR="review.sh not found"; return 1; }
  urc=0; uout=$(timeout 30 bash "$rsh" --usage < /dev/null 2>&1) || urc=$?
  [ "$urc" -eq 0 ] || { CODEX_ERR="codex usage missing or unreadable"; return 1; }
  chome=${CODEX_HOME:-$HOME/.codex}; pchome=$chome
  command -v cygpath >/dev/null 2>&1 && pchome=$(cygpath -m "$chome")
  max_age=${CODEX_QUOTA_MAX_AGE:-7200}
  qv=$("$PY" - "$pchome" "$max_age" "$uout" <<'PY' 2>/dev/null || echo "fail:usage parser error"
import glob, json, os, re, sys, time
chome, max_age, uout = sys.argv[1], int(sys.argv[2]), sys.argv[3]
now = time.time()
mu = re.search(r"CODEX USAGE:\s*5h\s+(\d+(?:\.\d+)?)%,\s*week\s+(\d+(?:\.\d+)?)%", uout)
mr = re.search(r"CODEX WEEK RESETS:.*?\(epoch\s+(\d+)\)", uout)
if not mu or not mr: print("fail:codex usage missing or unreadable"); sys.exit(0)
u5, uw, w_res = float(mu.group(1)), float(mu.group(2)), int(mr.group(1))
logs = sorted(glob.glob(os.path.join(chome, "sessions", "**", "rollout-*.jsonl"), recursive=True), key=os.path.getmtime, reverse=True)
newest, lim = None, None
for log in logs:
    try:
        found = None
        for ln in open(log, encoding="utf-8"):
            if '"rate_limits"' in ln: found = json.loads(ln).get("payload", {}).get("rate_limits") or found
        if isinstance(found, dict): newest, lim = log, found; break
    except Exception: print("fail:codex rollout unreadable"); sys.exit(0)
if not newest or not lim: print("fail:codex rollout missing"); sys.exit(0)
if now - os.path.getmtime(newest) > max_age: print("fail:codex usage stale"); sys.exit(0)
p, s = lim.get("primary") or {}, lim.get("secondary") or {}
try: p5, sw, pr, sr = float(p["used_percent"]), float(s["used_percent"]), int(p["resets_at"]), int(s["resets_at"])
except Exception: print("fail:codex rate_limits incomplete"); sys.exit(0)
if w_res <= now or sr <= now or pr <= now: print("fail:codex resets_at past"); sys.exit(0)
if max(uw, sw) >= 80: print(f"fail:codex weekly {max(uw, sw):.0f}% >= 80%"); sys.exit(0)
if max(u5, p5) >= 85: print(f"fail:codex 5h {max(u5, p5):.0f}% >= 85%"); sys.exit(0)
print("ok")
PY
)
  [ "$qv" = ok ] || { CODEX_ERR="${qv#fail:}"; return 1; }
  ensure_clean_wt || { CODEX_ERR="cannot create worktree $WT"; return 1; }
  cmodel=${INVESTIGATE_CODEX_MODEL:-gpt-6.1-terra}
  rm -f "$RUN_DIR/response.md"
  before=$(tree_state); t0=$(date +%s); rc=0
  ( cd "$WT" && timeout -k 10 "$((T + GRACE))" codex exec -m "$cmodel" -c 'model_reasoning_effort="low"' -s read-only -o "$ABS_RUN/response.md" "$FULL_PROMPT" < /dev/null > "$ABS_RUN/codex.log" 2>&1 ) || rc=$?
  elapsed=$(($(date +%s) - t0))
  wt_files=$(git -C "$WT" status --porcelain | head -5 | sed 's/^...//' | tr '\n' ' ')
  [ -z "$wt_files" ] || { CODEX_ERR="Codex modified worktree: $wt_files"; return 1; }
  [ "$(tree_state)" = "$before" ] || { CODEX_ERR="main checkout changed during Codex investigation"; return 1; }
  [ "$rc" -ne 124 ] && [ "$rc" -ne 137 ] || { CODEX_ERR="codex timeout after ${T}s"; return 1; }
  if [ "$rc" -ne 0 ] || [ ! -s "$RUN_DIR/response.md" ] || [ -z "$(tr -d '[:space:]' < "$RUN_DIR/response.md")" ]; then
    CODEX_ERR="codex failed (exit $rc)"; return 1
  fi
  write_brief "codex" "$cmodel" "$elapsed" "fallback_from: antigravity ($GEMINI_ERR)"
  echo "INVESTIGATE: OK ($BRIEF) [fallback: codex]"
  return 0
}

if try_gemini; then exit 0; fi
if try_codex; then exit 0; fi
skip_all "$GEMINI_ERR; codex fallback: $CODEX_ERR; fallback: claude"
