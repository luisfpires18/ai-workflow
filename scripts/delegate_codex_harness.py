#!/usr/bin/env python3
"""Mocked repository harness and fake codex CLI for scripts/delegate_codex_test.py."""
import json, os, shutil, stat, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASH = next((p for p in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")) if p and os.path.exists(p)), "bash")

FAKE_CODEX = r'''#!/usr/bin/env bash
L=$STUB_LOG
n=$(( $(cat "$L/codex_n" 2>/dev/null || echo 0) + 1 ))
echo "$n" > "$L/codex_n"
out=; while [ $# -gt 0 ]; do [ "$1" = -o ] && out=$2; shift; done
case "${CODEX_MODE:-ok}" in
  ok)
    echo "# updated" >> src/app.py
    printf 'Updated src/app.py\nAll checks passed.\n' > "$out" ;;
  docs-ok)
    echo "Updated docs." >> README.md
    printf 'Updated README.md\n' > "$out" ;;
  docs-code)
    echo "# bad" >> src/app.py
    printf 'Edited src/app.py\n' > "$out" ;;
  prot-edit)
    echo "# bad" >> .ai/checks.sh
    printf 'Edited checks.sh\n' > "$out" ;;
  prot-new)
    mkdir -p .github/workflows
    echo "name: evil" > .github/workflows/new.yml
    printf 'Added workflow\n' > "$out" ;;
  sens-new)
    mkdir -p src/auth
    echo "pass" > src/auth/login.py
    printf 'Added auth\n' > "$out" ;;
  rename-prot)
    git mv .ai/checks.sh src/moved_checks.sh
    printf 'Renamed checks.sh\n' > "$out" ;;
  commit)
    echo "# c" >> src/app.py
    git add src/app.py
    git -c user.name=t -c user.email=t@x -c commit.gpgsign=false commit -q -m "rogue commit"
    printf 'Committed\n' > "$out" ;;
  big)
    echo "# big" >> src/app.py
    for i in $(seq 1 500); do echo "verbose log line $i"; done
    for i in $(seq 1 120); do echo "summary line $i"; done > "$out" ;;
  fail)
    echo "# partial" >> src/app.py
    echo "fatal failure" >&2; exit 3 ;;
  sleep)
    echo "# partial" >> src/app.py
    exec sleep 30 ;;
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


def write_rollout(codex_home, h5=20, week=30, age_s=10, p_delta=3600, s_delta=86400, nested=True, corrupt=False):
    sdir = codex_home / "sessions" / ("2026/12/02" if nested else "")
    sdir.mkdir(parents=True, exist_ok=True)
    f = sdir / "rollout-2026-12-02T12-00-00-abc.jsonl"
    if corrupt:
        f.write_text("{bad json\n", encoding="utf-8")
    else:
        now = int(time.time())
        rec = {"payload": {"rate_limits": {
            "primary": {"used_percent": float(h5), "window_minutes": 300, "resets_at": now + p_delta},
            "secondary": {"used_percent": float(week), "window_minutes": 10080, "resets_at": now + s_delta},
        }}}
        f.write_text(json.dumps(rec) + "\n", encoding="utf-8")
    ts = time.time() - age_s
    os.utime(f, (ts, ts))
    return f


def make_repo(tmp, standalone=False):
    repo = tmp / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / ".gitignore").write_text(".ai/tmp/\n", encoding="utf-8")
    (repo / ".ai").mkdir()
    (repo / ".ai" / "checks.sh").write_text("#!/usr/bin/env bash\necho ok\n", encoding="utf-8")
    (repo / "README.md").write_text("# repo\n", encoding="utf-8")
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("print('hi')\n", encoding="utf-8")
    if standalone:
        (repo / ".ai" / "tmp").mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "scripts" / "delegate-codex.sh", repo / ".ai" / "tmp" / "delegate-codex.sh")
        shutil.copy(ROOT / "scripts" / "review.sh", repo / ".ai" / "tmp" / "review.sh")
    else:
        (repo / "scripts").mkdir()
        shutil.copy(ROOT / "scripts" / "delegate-codex.sh", repo / "scripts" / "delegate-codex.sh")
        shutil.copy(ROOT / "scripts" / "review.sh", repo / "scripts" / "review.sh")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "init")
    return repo


def make_env(tmp, mode="ok", with_rollout=True, rollout_kw=None, extra=None):
    stubs, log, chome = tmp / "stubs", tmp / "log", tmp / "codex_home"
    rmtree(chome)
    for d in (stubs, log, chome): d.mkdir(exist_ok=True)
    (log / "codex_n").unlink(missing_ok=True)
    write_exec(stubs / "codex", FAKE_CODEX)
    if with_rollout:
        write_rollout(chome, **(rollout_kw or {}))
    env = {k: v for k, v in os.environ.items() if not (k.startswith("AI_CLAUDE_") or k.startswith("CODEX_DELEGATE_") or k == "DELEGATE_REVIEW_SH")}
    env["PATH"] = os.pathsep.join([str(stubs), os.environ.get("PATH", "")])
    env.update(STUB_LOG=posix(log), CODEX_MODE=mode, CODEX_HOME=posix(chome))
    env.update(extra or {})
    return env, log


def invoke(repo, env, *args, script="scripts/delegate-codex.sh"):
    return run_cmd([BASH, script, *args], repo, env)
