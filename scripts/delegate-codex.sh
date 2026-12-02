#!/usr/bin/env bash
# Haiku-supervised Codex CLI overflow delegation (>=85% Claude weekly usage, manual activation only).
# Exit codes: 0 OK / ELIGIBLE, 10 FALLBACK to native Claude, 2 invalid arguments.
set -euo pipefail

usage() {
  echo "usage: delegate-codex.sh --task-id <id> --risk <low|medium|high> --tier <small|standard|large> [--domain <general|docs|save|networking|security>] --prompt <file-or-text> [--plan <file>] [--worktree <dir>] [--overflow] [--check-only]" >&2
  exit 2
}

TASK_ID=""; RISK=""; TIER=""; DOMAIN="general"; PROMPT_ARG=""; PLAN_FILE=""; WORKTREE="."
OVERFLOW_FLAG=0; CHECK_ONLY=0
MODEL=${CODEX_DELEGATE_MODEL:-gpt-6.2-sol}; EFFORT=${CODEX_DELEGATE_EFFORT:-low}
TIMEOUT=${CODEX_DELEGATE_TIMEOUT:-600}; GRACE=${CODEX_DELEGATE_GRACE:-30}; MAX_AGE=${CODEX_QUOTA_MAX_AGE:-7200}

while [ $# -gt 0 ]; do
  case "$1" in
    --task-id) [ $# -ge 2 ] || usage; TASK_ID=$2; shift 2 ;;
    --risk) [ $# -ge 2 ] || usage; RISK=$2; shift 2 ;;
    --tier) [ $# -ge 2 ] || usage; TIER=$2; shift 2 ;;
    --domain) [ $# -ge 2 ] || usage; DOMAIN=$2; shift 2 ;;
    --prompt) [ $# -ge 2 ] || usage; PROMPT_ARG=$2; shift 2 ;;
    --plan) [ $# -ge 2 ] || usage; PLAN_FILE=$2; shift 2 ;;
    --worktree) [ $# -ge 2 ] || usage; WORKTREE=$2; shift 2 ;;
    --model) [ $# -ge 2 ] || usage; MODEL=$2; shift 2 ;;
    --effort) [ $# -ge 2 ] || usage; EFFORT=$2; shift 2 ;;
    --timeout) [ $# -ge 2 ] || usage; TIMEOUT=$2; shift 2 ;;
    --overflow) OVERFLOW_FLAG=1; shift ;;
    --check-only) CHECK_ONLY=1; shift ;;
    *) usage ;;
  esac
done

[[ "$TASK_ID" =~ ^[A-Za-z0-9._-]+$ ]] && [ "$TASK_ID" != "." ] && [ "$TASK_ID" != ".." ] || { echo "delegate-codex.sh: invalid --task-id" >&2; exit 2; }
case "$RISK" in low|medium|high) ;; *) echo "delegate-codex.sh: invalid --risk '$RISK'" >&2; exit 2 ;; esac
case "$TIER" in small|standard|large) ;; *) echo "delegate-codex.sh: invalid --tier '$TIER'" >&2; exit 2 ;; esac
case "$DOMAIN" in general|docs|save|networking|security) ;; *) echo "delegate-codex.sh: invalid --domain '$DOMAIN'" >&2; exit 2 ;; esac
[[ "$TIMEOUT" =~ ^[0-9]+$ ]] && [ "$TIMEOUT" -gt 0 ] || { echo "delegate-codex.sh: invalid --timeout" >&2; exit 2; }
[[ "$MAX_AGE" =~ ^[0-9]+$ ]] && [ "$MAX_AGE" -gt 0 ] || { echo "delegate-codex.sh: invalid CODEX_QUOTA_MAX_AGE" >&2; exit 2; }
[ -d "$WORKTREE" ] || { echo "delegate-codex.sh: worktree '$WORKTREE' not found" >&2; exit 2; }

PROMPT_TEXT=""
if [ -n "$PROMPT_ARG" ]; then
  if [ -f "$PROMPT_ARG" ]; then PROMPT_TEXT=$(cat "$PROMPT_ARG"); else PROMPT_TEXT=$PROMPT_ARG; fi
fi
[ "$CHECK_ONLY" -eq 1 ] || [ -n "$(printf '%s' "$PROMPT_TEXT" | tr -d '[:space:]')" ] || { echo "delegate-codex.sh: --prompt is required" >&2; exit 2; }
PLAN_TEXT=""
if [ -n "$PLAN_FILE" ]; then
  [ -f "$PLAN_FILE" ] || { echo "delegate-codex.sh: --plan '$PLAN_FILE' not found" >&2; exit 2; }
  PLAN_TEXT=$(cat "$PLAN_FILE")
  [ -n "$(printf '%s' "$PLAN_TEXT" | tr -d '[:space:]')" ] || { echo "delegate-codex.sh: --plan file is empty" >&2; exit 2; }
fi

PY=python; command -v python >/dev/null 2>&1 || PY=python3
fallback() {
  echo "DELEGATE: FALLBACK ($1)"
  echo "provider: codex | model: $MODEL | effort: $EFFORT | task: $TASK_ID | exit: 10"
  [ -n "${2:-}" ] && echo "changed_files: $2"
  exit 10
}

# 1. Manual overflow activation gate (never triggered by 5h Claude quota or token estimates).
WT_TOP=$(git -C "$WORKTREE" rev-parse --show-toplevel 2>/dev/null || echo "$WORKTREE")
OVERFLOW_ON=0
TOGGLE_FILE="$WT_TOP/.ai/tmp/claude-overflow"
if [ "${AI_CLAUDE_OVERFLOW:-}" = "0" ]; then OVERFLOW_ON=0
elif [ "$OVERFLOW_FLAG" -eq 1 ] || [ "${AI_CLAUDE_OVERFLOW:-}" = "1" ]; then OVERFLOW_ON=1
elif [ -f "$TOGGLE_FILE" ]; then
  case "$(tr -d '[:space:]' < "$TOGGLE_FILE" | tr 'A-Z' 'a-z')" in 1|on|true|yes) OVERFLOW_ON=1 ;; esac
fi
if [ "$OVERFLOW_ON" -ne 1 ]; then
  [ -z "${AI_CLAUDE_5H_PCT:-}" ] || fallback "overflow not active; 5h Claude quota never triggers overflow"
  fallback "overflow not active (set AI_CLAUDE_OVERFLOW=1, --overflow, or .ai/tmp/claude-overflow)"
fi

# 2. Task eligibility gate (WORKFLOW.md Review rules: first match wins; no Fable-for-Codex substitution).
case "$DOMAIN" in
  save|networking|security) fallback "mandatory Codex code review required for domain '$DOMAIN'" ;;
  docs) ;;
  general)
    [ "$RISK" = "low" ] || fallback "mandatory Codex code review required for risk '$RISK'"
    [ "$TIER" = "small" ] || [ -n "$PLAN_FILE" ] || fallback "standard/large low-risk delegation requires --plan after Fable plan + Codex plan review" ;;
esac

# 3. Git worktree & codex CLI presence.
git -C "$WORKTREE" rev-parse --is-inside-work-tree >/dev/null 2>&1 || fallback "worktree '$WORKTREE' is not a git repo"
WORKTREE=$(git -C "$WORKTREE" rev-parse --show-toplevel)
git -C "$WORKTREE" check-ignore -q .ai/tmp/ || fallback ".ai/tmp/ is not gitignored in worktree"
command -v codex >/dev/null 2>&1 || fallback "codex CLI not found"

# 4. Codex quota & freshness gate (review.sh --usage + recursive rollout-*.jsonl with rate_limits).
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
REVIEW_SH=${DELEGATE_REVIEW_SH:-}
if [ -z "$REVIEW_SH" ]; then
  for cand in "$SCRIPT_DIR/review.sh" "$WORKTREE/.ai/tmp/review.sh" "$WORKTREE/scripts/review.sh"; do
    if [ -f "$cand" ]; then REVIEW_SH="$cand"; break; fi
  done
fi
[ -n "$REVIEW_SH" ] && [ -f "$REVIEW_SH" ] || fallback "review.sh not found for Codex usage check"
USAGE_RC=0
USAGE_OUT=$(timeout 30 bash "$REVIEW_SH" --usage < /dev/null 2>&1) || USAGE_RC=$?
[ "$USAGE_RC" -eq 0 ] || fallback "codex usage missing or unreadable (usage check exit $USAGE_RC)"

CODEX_HOME_RAW=${CODEX_HOME:-$HOME/.codex}
PY_CODEX_HOME=$CODEX_HOME_RAW
command -v cygpath >/dev/null 2>&1 && PY_CODEX_HOME=$(cygpath -m "$CODEX_HOME_RAW")

QUOTA_CHECK=$("$PY" - "$PY_CODEX_HOME" "$MAX_AGE" "$USAGE_OUT" <<'PY' 2>/dev/null || echo "fail:usage parser error"
import glob, json, os, re, sys, time
codex_home, max_age, usage_out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
now = time.time()
m_u = re.search(r"CODEX USAGE:\s*5h\s+(\d+(?:\.\d+)?)%,\s*week\s+(\d+(?:\.\d+)?)%", usage_out)
m_r = re.search(r"CODEX WEEK RESETS:.*?\(epoch\s+(\d+)\)", usage_out)
if not m_u or not m_r: print("fail:codex usage missing or unreadable"); sys.exit(0)
u5, uw, w_reset = float(m_u.group(1)), float(m_u.group(2)), int(m_r.group(1))
logs = sorted(glob.glob(os.path.join(codex_home, "sessions", "**", "rollout-*.jsonl"), recursive=True), key=os.path.getmtime, reverse=True)
if not logs: print("fail:codex rollout log missing"); sys.exit(0)
newest, limits = None, None
for log in logs:
    try:
        found = None
        for line in open(log, encoding="utf-8"):
            if '"rate_limits"' in line: found = json.loads(line).get("payload", {}).get("rate_limits") or found
        if isinstance(found, dict): newest, limits = log, found; break
    except Exception:
        print("fail:codex rollout log unreadable"); sys.exit(0)
if not newest or not isinstance(limits, dict): print("fail:codex rate_limits missing in rollout log"); sys.exit(0)
age = now - os.path.getmtime(newest)
if age > max_age: print(f"fail:codex usage log stale ({int(age)}s > {max_age}s)"); sys.exit(0)
p, s = limits.get("primary") or {}, limits.get("secondary") or {}
try:
    p_pct, s_pct, p_res, s_res = float(p["used_percent"]), float(s["used_percent"]), int(p["resets_at"]), int(s["resets_at"])
except Exception:
    print("fail:codex rate_limits fields incomplete"); sys.exit(0)
if w_reset <= now or s_res <= now or p_res <= now: print("fail:codex resets_at is stale/past"); sys.exit(0)
eff_w, eff_5 = max(uw, s_pct), max(u5, p_pct)
if eff_w >= 80: print(f"fail:codex weekly usage {eff_w:.0f}% >= 80%"); sys.exit(0)
if eff_5 >= 85: print(f"fail:codex 5h usage {eff_5:.0f}% >= 85%"); sys.exit(0)
print(f"ok:{eff_5:.0f}:{eff_w:.0f}")
PY
)
case "$QUOTA_CHECK" in
  ok:*) ;;
  fail:*) fallback "${QUOTA_CHECK#fail:}" ;;
  *) fallback "codex usage check failed" ;;
esac
if [ "$CHECK_ONLY" -eq 1 ]; then
  IFS=: read -r _ Q5 QW <<<"$QUOTA_CHECK"
  echo "DELEGATE: ELIGIBLE (codex 5h ${Q5}%, week ${QW}%)"
  echo "provider: codex | model: $MODEL | effort: $EFFORT | task: $TASK_ID | exit: 0"
  exit 0
fi

# 5. Pre-run snapshot + Codex exec inside assigned worktree.
TMP_DIR="$WORKTREE/.ai/tmp"; mkdir -p "$TMP_DIR"
RAW_LOG="$TMP_DIR/delegate-codex-$TASK_ID.log"
OUT_MSG="$TMP_DIR/delegate-codex-$TASK_ID.out.md"
SNAP_FILE="$TMP_DIR/delegate-codex-$TASK_ID.snap.json"
trap 'rm -f "$OUT_MSG" "$SNAP_FILE"' EXIT

BEFORE_HEAD=$(git -C "$WORKTREE" rev-parse HEAD)
"$PY" - "$WORKTREE" "$SNAP_FILE" <<'PY'
import hashlib, json, os, subprocess, sys
wt, dst = sys.argv[1], sys.argv[2]
st = subprocess.check_output(["git", "-C", wt, "status", "--porcelain", "-uall"], text=True, encoding="utf-8", errors="replace")
snap = {}
for line in st.splitlines():
    if len(line) < 4: continue
    path = line[3:].split(" -> ")[-1].strip('"')
    full = os.path.join(wt, path)
    hw = hashlib.sha256(open(full, "rb").read()).hexdigest() if os.path.isfile(full) else "MISSING"
    hs = hashlib.sha256(subprocess.check_output(["git", "-C", wt, "diff", "--cached", "--", path])).hexdigest()
    snap[path] = [line[:2], hw, hs]
json.dump(snap, open(dst, "w", encoding="utf-8"))
PY

FULL_PROMPT="Delegated low-risk implementation worker inside assigned worktree (task $TASK_ID).
Rules: edit only files strictly in scope; never touch .ai/checks.sh, .ai/PROJECT.md, .claude/settings.json, or .github/workflows/; never run git commit, git push, gh pr merge, or post PR approvals/reviews. If work needs medium/high-risk or sensitive changes, stop without editing. End with <=12 lines: changed files, checks, unresolved findings.

Task prompt:
${PROMPT_TEXT}"
[ -n "$PLAN_TEXT" ] && FULL_PROMPT="${FULL_PROMPT}

Approved plan:
${PLAN_TEXT}"

ABS_WT=$(cd "$WORKTREE" && pwd)
ABS_OUT="$ABS_WT/.ai/tmp/delegate-codex-$TASK_ID.out.md"
ABS_LOG="$ABS_WT/.ai/tmp/delegate-codex-$TASK_ID.log"
rm -f "$ABS_OUT" "$ABS_LOG"

export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 LC_ALL=C.UTF-8 LANG=C.UTF-8
RC=0
( cd "$ABS_WT" && timeout -k 10 "$((TIMEOUT + GRACE))" codex exec -m "$MODEL" -c "model_reasoning_effort=\"$EFFORT\"" -s workspace-write -o "$ABS_OUT" "$FULL_PROMPT" < /dev/null > "$ABS_LOG" 2>&1 ) || RC=$?

# 6. Post-run safety & scope-expansion checks (preserve worktree state on fallback).
AFTER_HEAD=$(git -C "$WORKTREE" rev-parse HEAD)
POST_INFO=$("$PY" - "$WORKTREE" "$SNAP_FILE" "$DOMAIN" <<'PY'
import hashlib, json, os, re, subprocess, sys
wt, snap_path, domain = sys.argv[1], sys.argv[2], sys.argv[3]
before = json.load(open(snap_path, encoding="utf-8"))
st = subprocess.check_output(["git", "-C", wt, "status", "--porcelain", "-uall"], text=True, encoding="utf-8", errors="replace")
PROTECTED = (".ai/checks.sh", ".ai/PROJECT.md", ".claude/settings.json", ".github/workflows/")
SENSITIVE = re.compile(r"(^|/)(auth|security|secrets?|payments?|billing|migrations?|saves?|network(ing)?|netcode|deploy)([/_.-]|$)", re.I)
DOCS_EXT = (".md", ".txt", ".rst")
changed, bad_prot, bad_sens, bad_nondoc = [], [], [], []
for line in st.splitlines():
    if len(line) < 4: continue
    paths = [p.strip('"') for p in line[3:].split(" -> ")]
    path = paths[-1]
    full = os.path.join(wt, path)
    hw = hashlib.sha256(open(full, "rb").read()).hexdigest() if os.path.isfile(full) else "MISSING"
    hs = hashlib.sha256(subprocess.check_output(["git", "-C", wt, "diff", "--cached", "--", path])).hexdigest()
    if before.get(path) != [line[:2], hw, hs]:
        changed.append(path)
        for p in paths:
            if any(p == pr or (pr.endswith("/") and p.startswith(pr)) for pr in PROTECTED): bad_prot.append(p)
            elif domain == "docs" and not p.lower().endswith(DOCS_EXT): bad_nondoc.append(p)
            elif domain != "docs" and SENSITIVE.search(p): bad_sens.append(p)
print("CHANGED:" + (",".join(changed) if changed else "none"))
print("PROT:" + ",".join(sorted(set(bad_prot))))
print("SENS:" + ",".join(sorted(set(bad_sens))))
print("NONDOC:" + ",".join(sorted(set(bad_nondoc))))
PY
)
CHANGED_CSV=$(printf '%s\n' "$POST_INFO" | sed -n 's/^CHANGED://p')
BAD_PROT=$(printf '%s\n' "$POST_INFO" | sed -n 's/^PROT://p')
BAD_SENS=$(printf '%s\n' "$POST_INFO" | sed -n 's/^SENS://p')
BAD_NONDOC=$(printf '%s\n' "$POST_INFO" | sed -n 's/^NONDOC://p')

[ "$AFTER_HEAD" = "$BEFORE_HEAD" ] || fallback "codex created commit(s); external workers may not commit or merge" "$CHANGED_CSV"
[ -z "$BAD_PROT" ] || fallback "protected path modified: $BAD_PROT" "$CHANGED_CSV"
[ -z "$BAD_NONDOC" ] || fallback "docs-only scope expanded to non-doc path: $BAD_NONDOC" "$CHANGED_CSV"
[ -z "$BAD_SENS" ] || fallback "scope expanded into sensitive path: $BAD_SENS" "$CHANGED_CSV"
[ "$RC" -ne 124 ] && [ "$RC" -ne 137 ] || fallback "codex timeout after ${TIMEOUT}s" "$CHANGED_CSV"
[ "$RC" -eq 0 ] || fallback "codex exited $RC (log: $RAW_LOG)" "$CHANGED_CSV"

echo "DELEGATE: OK"
echo "provider: codex | model: $MODEL | effort: $EFFORT | task: $TASK_ID | exit: 0"
echo "changed_files: $CHANGED_CSV"
echo "raw_log: $RAW_LOG"
"$PY" - "$OUT_MSG" <<'PY'
import os, sys
p = sys.argv[1]
lines = [l for l in (open(p, encoding="utf-8", errors="replace").read().replace("\r\n", "\n").splitlines() if os.path.isfile(p) else []) if l.strip()]
if not lines: print("summary: none")
else:
    print("summary:")
    for l in (lines[:14] + ["<!-- truncated to 15 lines -->"] if len(lines) > 15 else lines): print("  " + l)
PY
