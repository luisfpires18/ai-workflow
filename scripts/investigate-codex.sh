# shellcheck shell=bash
# Tier 2 read-only Codex investigation fallback for scripts/investigate-gemini.sh.
# Sourced by investigate-gemini.sh. Uses PY, WT, RUN_DIR, ABS_RUN, FULL_PROMPT, BRIEF, T, GRACE, GEMINI_ERR,
# ensure_clean_wt, tree_state, write_brief. Sets CODEX_ERR on skip/failure.

try_codex() {
  CODEX_ERR=""
  [ "${INVESTIGATE_CODEX_FALLBACK:-1}" != 0 ] || { CODEX_ERR="disabled"; return 1; }
  command -v codex >/dev/null 2>&1 || { CODEX_ERR="codex not found"; return 1; }
  local sdir rsh cand urc uout chome pchome max_age qv cmodel before t0 rc elapsed wt_files
  sdir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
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
