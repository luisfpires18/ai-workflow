#!/usr/bin/env python3
"""Mocked tests for scripts/investigate-gemini.sh (zero live agy calls).

Run: python scripts/investigate_gemini_test.py
"""
import json, os, shutil, stat, subprocess, tempfile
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
  sleep) exec sleep 30 ;;
  quota) echo '{"status":"error","error":"quota exhausted"}'; exit 1 ;;
  unauth) echo '{"status":"error","error":"authentication required"}'; exit 1 ;;
  denied) denied ;;
  denied-once) [ "$n" = 1 ] && denied; cat "$AGY_JSON" ;;
  *) echo '{"status":"error","error":"boom"}'; exit 3 ;;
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
             settings=None, localapp_agy=False, tag="0", extra=None):
    log, home, la = tmp / "log", tmp / "home", tmp / "localapp"
    for d in (log, home, la): d.mkdir(exist_ok=True)
    (log / f"agy_n_{tag}").unlink(missing_ok=True)
    agy = tmp / "agy"
    write_exec(agy, FAKE_AGY)
    if localapp_agy: write_exec(la / "agy" / "bin" / "agy", FAKE_AGY)
    aj = tmp / f"agy_{tag}.json"
    aj.write_text(json.dumps({"status": "success", "response": response, "usage": {"tokens": 42}}), encoding="utf-8")
    sf = home / ".gemini" / "antigravity-cli" / "settings.json"
    if settings is not None:
        sf.parent.mkdir(parents=True, exist_ok=True)
        sf.write_text(settings, encoding="utf-8")
    else:
        sf.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not (k.startswith("GEMINI_") or k == "AGY")}
    keep_path = [e for e in os.environ.get("PATH", "").split(os.pathsep)
                 if not any(os.path.exists(os.path.join(e, n)) for n in ("agy", "agy.exe"))]
    env.update(PATH=os.pathsep.join(keep_path), HOME=posix(home), USERPROFILE=str(home), LOCALAPPDATA=str(la),
               STUB_LOG=posix(log), STUB_REPO=posix(repo), STUB_USAGE=usage, STUB_TAG=tag, AGY_MODE=mode, AGY_JSON=posix(aj))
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
    shutil.copy(ROOT / "scripts" / "investigate-gemini.sh", repo / "scripts" / "investigate-gemini.sh")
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


def test_happy_and_truncation():
    tmp = Path(tempfile.mkdtemp(prefix="inv_happy_"))
    try:
        repo = make_repo(tmp)
        env, log = make_env(tmp, repo, extra={"GEMINI_MODEL": "gemini-3-pro"})
        r = invoke(repo, env, "t1", "Inspect src/app.py")
        assert r.returncode == 0 and "INVESTIGATE: OK (.ai/tmp/brief-t1.md)" in r.stdout, r.stdout + r.stderr
        brief = (repo / ".ai/tmp/brief-t1.md").read_text(encoding="utf-8")
        for token in ("<!-- gemini-investigation -->", "status: OK", "provider: antigravity", "model: gemini-3-pro", "task: t1", "head: "):
            assert token in brief, f"missing {token!r} in:\n{brief}"
        assert_clean_worktrees(repo)

        pf = tmp / "issue.md"
        pf.write_text("Investigate src module entrypoints\n", encoding="utf-8")
        r = invoke(repo, env, "t2", posix(pf), "src")
        assert r.returncode == 0 and "INVESTIGATE: OK (.ai/tmp/brief-t2.md)" in r.stdout, r.stdout + r.stderr
        prompt_sent = (log / "prompt_0_2").read_text(encoding="utf-8")
        assert "Prioritize inspecting 'src/'" in prompt_sent and "Investigate src module entrypoints" in prompt_sent
        assert_clean_worktrees(repo)

        big = "\n".join(f"- line {i}" for i in range(1, 151))
        env_big, _ = make_env(tmp, repo, response=big)
        r = invoke(repo, env_big, "t3", "Big repo scan")
        assert r.returncode == 0 and "INVESTIGATE: OK (.ai/tmp/brief-t3.md)" in r.stdout, r.stdout + r.stderr
        lines = (repo / ".ai/tmp/brief-t3.md").read_text(encoding="utf-8").splitlines()
        assert len(lines) == 80 and lines[-1] == "<!-- truncated to 80 lines -->", (len(lines), lines[-2:])
    finally: rmtree(tmp)


def test_invalid_inputs_and_symlink_escape():
    tmp = Path(tempfile.mkdtemp(prefix="inv_bad_"))
    try:
        repo = make_repo(tmp)
        outside = tmp / "outside"; outside.mkdir()
        (repo / "untracked_dir").mkdir()
        empty_file = tmp / "empty.md"; empty_file.write_text("   \n", encoding="utf-8")
        env, _ = make_env(tmp, repo)
        for args in [("../evil", "hi"), ("..", "hi"), ("ok1", "   "), ("ok2", posix(empty_file)),
                     ("ok3", "hi", "../outside"), ("ok4", "hi", "/abs/path"), ("ok5", "hi", "missing-dir"),
                     ("ok6", "hi", "untracked_dir")]:
            r = invoke(repo, env, *args)
            assert r.returncode == 2 and not (repo / f".ai/tmp/brief-{args[0]}.md").exists(), (args, r.returncode, r.stderr)
        assert create_escape_link(repo / "esc_link", outside)
        r = invoke(repo, env, "ok7", "hi", "esc_link")
        assert r.returncode == 2 and not (repo / ".ai/tmp/brief-ok7.md").exists(), (r.returncode, r.stderr)
        assert_clean_worktrees(repo)
    finally: rmtree(tmp)


def test_concurrency_dirty_main_and_stale_worktree():
    tmp = Path(tempfile.mkdtemp(prefix="inv_conc_"))
    try:
        repo = make_repo(tmp)
        (repo / "src" / "app.py").write_text("print('dirty')\n", encoding="utf-8")
        (repo / "notes.tmp").write_text("untracked\n", encoding="utf-8")
        git(repo, "worktree", "add", "-q", "--detach", ".ai/tmp/gemini-investigate-task-a", "HEAD")
        env_a, _ = make_env(tmp, repo, mode="slow-ok", response="brief for A", tag="a")
        env_b, _ = make_env(tmp, repo, mode="slow-ok", response="brief for B", tag="b")
        p1 = subprocess.Popen([BASH, "scripts/investigate-gemini.sh", "task-a", "Scope A"], cwd=repo, env=env_a, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        p2 = subprocess.Popen([BASH, "scripts/investigate-gemini.sh", "task-b", "Scope B"], cwd=repo, env=env_b, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out1, err1 = p1.communicate(timeout=30); out2, err2 = p2.communicate(timeout=30)
        assert p1.returncode == 0 and "INVESTIGATE: OK (.ai/tmp/brief-task-a.md)" in out1, out1 + err1
        assert p2.returncode == 0 and "INVESTIGATE: OK (.ai/tmp/brief-task-b.md)" in out2, out2 + err2
        b_a = (repo / ".ai/tmp/brief-task-a.md").read_text(encoding="utf-8")
        b_b = (repo / ".ai/tmp/brief-task-b.md").read_text(encoding="utf-8")
        assert "task: task-a" in b_a and "brief for A" in b_a and "task: task-b" in b_b and "brief for B" in b_b
        assert_clean_worktrees(repo)
    finally: rmtree(tmp)


def test_guards_isolation_and_failures():
    tmp = Path(tempfile.mkdtemp(prefix="inv_guard_"))
    try:
        repo = make_repo(tmp)
        stale_brief = repo / ".ai/tmp/brief-g1.md"; stale_brief.parent.mkdir(parents=True, exist_ok=True)
        for content in ('{"a":{"useG1Credits":true}}', "{bad"):
            stale_brief.write_text("stale\n", encoding="utf-8")
            env, log = make_env(tmp, repo, settings=content)
            r = invoke(repo, env, "g1", "scan")
            assert r.returncode == 0 and "INVESTIGATE: SKIPPED" in r.stdout and not stale_brief.exists() and not (log / "agy_n_0").exists()

        for u_mode, expect in (("low", "quota low"), ("fail", "quota check failed"), ("bad", "quota check failed")):
            env, log = make_env(tmp, repo, usage=u_mode)
            r = invoke(repo, env, "g2", "scan")
            assert r.returncode == 0 and f"INVESTIGATE: SKIPPED ({expect}" in r.stdout and not (log / "agy_n_0").exists()
        env, _ = make_env(tmp, repo, usage="low", extra={"GEMINI_MIN_REMAINING": "0"})
        assert "INVESTIGATE: OK" in invoke(repo, env, "g2", "scan").stdout

        env, _ = make_env(tmp, repo, mode="write-wt")
        r = invoke(repo, env, "g3", "scan")
        assert r.returncode == 0 and "INVESTIGATE: SKIPPED (Gemini modified" in r.stdout and not (repo / ".ai/tmp/brief-g3.md").exists()
        assert_clean_worktrees(repo)

        env, _ = make_env(tmp, repo, mode="write-main")
        r = invoke(repo, env, "g4", "scan")
        assert r.returncode == 0 and "INVESTIGATE: SKIPPED (main checkout changed" in r.stdout and not (repo / ".ai/tmp/brief-g4.md").exists()
        (repo / "main_dirty.txt").unlink(missing_ok=True)

        for tid, kw, expect in [
            ("g5", dict(mode="sleep", extra={"GEMINI_TIMEOUT": "1", "GEMINI_GRACE": "1"}), "INVESTIGATE: SKIPPED (timeout"),
            ("g6", dict(mode="quota"), "INVESTIGATE: SKIPPED (quota)"),
            ("g7", dict(mode="unauth"), "INVESTIGATE: SKIPPED (not signed in"),
            ("g8", dict(agy_path="agy-does-not-exist"), "INVESTIGATE: SKIPPED (agy not found)"),
            ("g9", dict(localapp_agy=True), "INVESTIGATE: OK"),
        ]:
            env, _ = make_env(tmp, repo, **kw)
            assert expect in invoke(repo, env, tid, "scan").stdout, (tid, expect)

        env, log = make_env(tmp, repo, mode="denied")
        assert "INVESTIGATE: SKIPPED (command permission denied)" in invoke(repo, env, "g10", "scan").stdout
        assert (log / "agy_n_0").read_text().strip() == "2"
        env, log = make_env(tmp, repo, mode="denied-once")
        assert "INVESTIGATE: OK (.ai/tmp/brief-g11.md)" in invoke(repo, env, "g11", "scan").stdout
        assert (log / "agy_n_0").read_text().strip() == "2"
        assert_clean_worktrees(repo)
    finally: rmtree(tmp)


if __name__ == "__main__":
    test_happy_and_truncation()
    test_invalid_inputs_and_symlink_escape()
    test_concurrency_dirty_main_and_stale_worktree()
    test_guards_isolation_and_failures()
    print("investigate_gemini_test: all cases passed")
