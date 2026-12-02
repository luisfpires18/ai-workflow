#!/usr/bin/env python3
"""Mocked repository harness and fake agy CLI for scripts/investigate_gemini_test.py."""
import json, os, shutil, stat, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASH = next((p for p in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")) if p and os.path.exists(p)), "bash")

FAKE_AGY = r'''#!/usr/bin/env bash
L=$STUB_LOG
if [ "$1" = "usage" ]; then
  echo 1 >> "$L/usage_calls"
  case "${STUB_USAGE:-ok}" in
    ok)
      printf 'Gemini Models\tWeekly Limit Remaining\t63%%\t2026-12-09T09:00:00Z\n'
      printf 'Gemini Models\tFive Hour Limit Remaining\t85%%\t2026-12-02T19:00:00Z\n' ;;
    low)
      printf 'Gemini Models\tWeekly Limit Remaining\t5%%\t2026-12-09T09:00:00Z\n'
      printf 'Gemini Models\tFive Hour Limit Remaining\t85%%\t2026-12-02T19:00:00Z\n' ;;
    bad) echo "unexpected format" ;;
    fail) echo "network error" >&2; exit 1 ;;
  esac
  exit 0
fi
n=$(( $(cat "$L/agy_n_${STUB_TAG:-0}" 2>/dev/null || echo 0) + 1 ))
echo "$n" > "$L/agy_n_${STUB_TAG:-0}"
p=; while [ $# -gt 0 ]; do [ "$1" = -p ] && p=$2; shift; done
printf '%s' "$p" > "$L/prompt_${STUB_TAG:-0}_$n"
denied() { echo 'jetski: no output produced -- a tool required the "command" permission' >&2; exit 1; }
case "${AGY_MODE:-ok}" in
  ok) cat "$AGY_JSON" ;;
  slow-ok) sleep 0.4; cat "$AGY_JSON" ;;
  write-wt) echo bad > wt_dirty.txt; cat "$AGY_JSON" ;;
  write-main) echo bad > "$STUB_REPO/main_dirty.txt"; cat "$AGY_JSON" ;;
  write-staged)
    printf 'print("staged-v2")\n' > "$STUB_REPO/src/app.py"
    git -C "$STUB_REPO" add src/app.py
    cat "$AGY_JSON" ;;
  sleep) exec sleep 30 ;;
  quota) echo '{"status":"error","error":"quota exhausted"}'; exit 1 ;;
  unauth) echo '{"status":"error","error":"authentication required"}'; exit 1 ;;
  denied) denied ;;
  denied-once) [ "$n" = 1 ] && denied; cat "$AGY_JSON" ;;
  *) echo '{"status":"error","error":"boom"}'; exit 3 ;;
esac
'''


FAKE_CODEX = r'''#!/usr/bin/env bash
L=$STUB_LOG
n=$(( $(cat "$L/codex_n_${STUB_TAG:-0}" 2>/dev/null || echo 0) + 1 ))
echo "$n" > "$L/codex_n_${STUB_TAG:-0}"
pwd > "$L/codex_cwd_${STUB_TAG:-0}"
out=; while [ $# -gt 0 ]; do [ "$1" = -o ] && out=$2; shift; done
case "${CODEX_INV_MODE:-ok}" in
  ok) printf '## Codex fallback brief\n- src/app.py\n' > "$out" ;;
  big) for i in $(seq 1 120); do echo "- codex line $i"; done > "$out" ;;
  write-wt) echo bad > codex_wt_dirty.txt; printf 'brief\n' > "$out" ;;
  fail) echo "codex error" >&2; exit 1 ;;
esac
'''


def posix(path): return Path(path).as_posix()


def write_exec(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def rmtree(path):
    def fix(fn, target, _):
        os.chmod(target, stat.S_IWRITE)
        fn(target)
    if Path(path).exists():
        shutil.rmtree(path, onerror=fix)


def run_cmd(args, cwd, env=None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")


def git(repo, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@x", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@x")
    r = run_cmd(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args], repo, env)
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout


def make_env(tmp, repo, agy_path=None, usage="ok", mode="ok", response="## Findings\n- src/app.py\n",
             settings=None, localapp_agy=False, tag="0", extra=None, codex_mode="ok", codex_rollout=None):
    import time
    log, home, la, stubs, chome = tmp / "log", tmp / "home", tmp / "localapp", tmp / "stubs", tmp / f"chome_{tag}"
    rmtree(chome)
    for d in (log, home, la, stubs, chome / "sessions"): d.mkdir(parents=True, exist_ok=True)
    for f in (log / f"agy_n_{tag}", log / f"codex_n_{tag}"): f.unlink(missing_ok=True)
    agy = tmp / "agy"
    write_exec(agy, FAKE_AGY)
    write_exec(stubs / "codex", FAKE_CODEX)
    if localapp_agy: write_exec(la / "agy" / "bin" / "agy", FAKE_AGY)
    if codex_rollout:
        sdir = chome / "sessions" / "2026/12/02"; sdir.mkdir(parents=True, exist_ok=True)
        now = int(time.time())
        rec = {"payload": {"rate_limits": {
            "primary": {"used_percent": float(codex_rollout.get("h5", 10)), "resets_at": now + codex_rollout.get("p_delta", 3600)},
            "secondary": {"used_percent": float(codex_rollout.get("week", 20)), "resets_at": now + codex_rollout.get("s_delta", 86400)},
        }}}
        rf = sdir / "rollout-2026-12-02.jsonl"; rf.write_text(json.dumps(rec) + "\n", encoding="utf-8")
        ts = time.time() - codex_rollout.get("age_s", 10); os.utime(rf, (ts, ts))
    aj = tmp / f"agy_{tag}.json"
    aj.write_text(json.dumps({"status": "success", "response": response, "usage": {"tokens": 42}}), encoding="utf-8")
    sf = home / ".gemini" / "antigravity-cli" / "settings.json"
    if settings is not None:
        sf.parent.mkdir(parents=True, exist_ok=True)
        sf.write_text(settings, encoding="utf-8")
    else:
        sf.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not (k.startswith(("GEMINI_", "INVESTIGATE_")) or k == "AGY")}
    keep_path = [e for e in os.environ.get("PATH", "").split(os.pathsep)
                 if not any(os.path.exists(os.path.join(e, n)) for n in ("agy", "agy.exe", "codex", "codex.exe", "codex.cmd"))]
    env.update(PATH=os.pathsep.join([str(stubs)] + keep_path), HOME=posix(home), USERPROFILE=str(home), LOCALAPPDATA=str(la),
               STUB_LOG=posix(log), STUB_REPO=posix(repo), STUB_USAGE=usage, STUB_TAG=tag, AGY_MODE=mode, AGY_JSON=posix(aj),
               CODEX_INV_MODE=codex_mode, CODEX_HOME=posix(chome))
    if agy_path is not None: env["AGY"] = agy_path
    elif not localapp_agy: env["AGY"] = posix(agy)
    env.update(extra or {})
    return env, log


def make_repo(tmp):
    repo = tmp / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / ".gitignore").write_text(".ai/tmp/\n", encoding="utf-8")
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("print('hi')\n", encoding="utf-8")
    (repo / "scripts").mkdir()
    for name in ("investigate-gemini.sh", "investigate-codex.sh", "review.sh"):
        shutil.copy(ROOT / "scripts" / name, repo / "scripts" / name)
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "init")
    return repo


def create_escape_link(link_path, target_dir):
    try:
        os.symlink(target_dir, link_path, target_is_directory=True)
        return True
    except OSError:
        if os.name == "nt":
            return subprocess.run(["cmd", "/c", "mklink", "/J", str(link_path), str(target_dir)], capture_output=True).returncode == 0
        return False


def invoke(repo, env, *args): return run_cmd([BASH, "scripts/investigate-gemini.sh", *args], repo, env)
def assert_clean_worktrees(repo): assert git(repo, "worktree", "list", "--porcelain").count("worktree ") == 1
