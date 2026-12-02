#!/usr/bin/env python3
"""Mocked repository harness and CLI stubs for scripts/review_test.py."""

import json
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASH = next((p for p in (r"C:\Program Files\Git\bin\bash.exe", shutil.which("bash")) if p and os.path.exists(p)), "bash")

GH = r'''#!/usr/bin/env bash
case "$1" in
  pr)
    case "$2" in
      comment) f=; while [ $# -gt 0 ]; do [ "$1" = -F ] && f=$2; shift; done
               n=$(ls "$STUB_CAP" | wc -l); cp "$f" "$STUB_CAP/c$n.md" ;;
      view) case "$*" in
              *"-q .headRefName"*) echo feat ;;
              *"-q .baseRefName"*) echo main ;;
              *"--json comments -q"*) echo "${STUB_DONE_ROUNDS:-0}" ;;
              *) cat "$STUB_FIXTURE" ;;
            esac ;;
    esac ;;
  api) case "$2" in */modules) printf 'blender.md\nmedia.md\n' ;; *) echo "# stub $2" ;; esac ;;
  release) exit 1 ;;
  *) exit 1 ;;
esac
'''
CODEX = r'''#!/usr/bin/env bash
touch "$STUB_LOG/codex_called"
out=; while [ $# -gt 0 ]; do [ "$1" = -o ] && out=$2; shift; done
case "$CODEX_MODE" in
  accept) printf 'x\nREVIEW STATUS: ACCEPTED\nROUND: 1 of 12\nSCOPE: s\nFINDINGS: f\nREQUIRED CHANGES: None\n' > "$out" ;;
  change) printf 'x\nREVIEW STATUS: NEED CHANGES\nROUND: 1 of 12\nSCOPE: s\nFINDINGS: f\nREQUIRED CHANGES: 1. fix it\n' > "$out" ;;
  decline) printf 'x\nREVIEW STATUS: DECLINED\nROUND: 1 of 12\nSCOPE: s\nFINDINGS: f\nREQUIRED CHANGES: 1. no\n' > "$out" ;;
  *) exit 1 ;;
esac
'''
AGY = r'''#!/usr/bin/env bash
L=$STUB_LOG
n=$(( $(cat "$L/agy_n" 2>/dev/null || echo 0) + 1 )); echo $n > "$L/agy_n"
realpath . > "$L/agy_cwd"
cp .ai/tmp/review/pr.json "$L/agy_pr.json" 2>/dev/null
p=; while [ $# -gt 0 ]; do [ "$1" = -p ] && p=$2; shift; done
printf '%s' "$p" > "$L/agy_prompt_$n"
denied() { echo 'jetski: no output produced -- a tool required the "command" permission that headless mode cannot prompt for, so it was auto-denied.' >&2; exit 1; }
case "$AGY_MODE" in
  accept|change) cat "$AGY_JSON" ;;
  write) echo x > gemini_wrote.txt; cat "$AGY_JSON" ;;
  sleep) exec sleep 60 ;;
  quota) echo '{"status":"error","error":"quota exhausted"}'; exit 1 ;;
  unauth) echo '{"status":"error","error":"authentication required; sign in"}'; exit 1 ;;
  denied) denied ;;
  denied-once) [ "$n" = 1 ] && denied; cat "$AGY_JSON" ;;
  crash) echo oops; exit 3 ;;
esac
'''

FIXTURE = {
    "title": "t", "body": "plan", "headRefName": "feat", "headRefOid": "x", "reviews": [{"body": "r"}],
    "comments": [
        {"body": "<!-- codex-review -->\nold codex"}, {"body": "<!-- gemini-review -->\nold gemini"},
        {"body": "<!-- review-consolidation -->\nold consolidation"}, {"body": "## Final Claude review (x)"},
        {"body": "plain owner comment"},
    ],
}


def p(path):
    return Path(path).as_posix()


def write_exec(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def rmtree(path):
    def fix(fn, target, _):
        os.chmod(target, stat.S_IWRITE)
        fn(target)
    shutil.rmtree(path, onerror=fix)


def sh(args, cwd, env=None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")


def ident_env():
    env = dict(os.environ)
    for k in ("GIT_AUTHOR", "GIT_COMMITTER"):
        env[k + "_NAME"], env[k + "_EMAIL"] = "t", "t@example.com"
    return env


def git(repo, *args):
    res = sh(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args], repo, ident_env())
    assert res.returncode == 0, f"git {args}: {res.stderr}"
    return res.stdout


def verdict(status, req):
    return f"findings\nREVIEW STATUS: {status}\nROUND: 1 of 12\nSCOPE: s\nFINDINGS: f\nREQUIRED CHANGES: {req}\n"


def gemini_comments(r):
    return [c for c in r.comments if c.startswith("<!-- gemini-review -->")]


class Result:
    pass


def run_case(phase="plan", done=0, codex="accept", agy="accept", env_extra=None, settings=None, agy_mode="explicit",
             stale=None, real=False, keep=False, project_md="# p\n"):
    """Runs review.sh in a fresh temporary repository and returns what happened."""
    tmp = Path(tempfile.mkdtemp(prefix="reviewtest"))
    r = Result()
    try:
        stubs, log, cap, home, la = tmp / "stubs", tmp / "log", tmp / "cap", tmp / "home", tmp / "localapp"
        for d in (stubs, log, cap, home, la, tmp / "codex" / "sessions"):
            d.mkdir(parents=True)
        write_exec(stubs / "gh", GH)
        write_exec(stubs / "codex", CODEX)
        write_exec(tmp / "agy", AGY)
        if agy_mode == "localapp":
            write_exec(la / "agy" / "bin" / "agy", AGY)
        (tmp / "fixture.json").write_text(json.dumps(FIXTURE), encoding="utf-8")
        (tmp / "accept.json").write_text(json.dumps({"status": "success", "response": verdict("ACCEPTED", "None"), "usage": {"tokens": 5}}), encoding="utf-8")
        (tmp / "change.json").write_text(json.dumps({"status": "success", "response": verdict("NEED CHANGES", "1. fix"), "usage": {"tokens": 5}}), encoding="utf-8")
        if settings is not None:
            (home / ".gemini" / "antigravity-cli").mkdir(parents=True)
            (home / ".gemini" / "antigravity-cli" / "settings.json").write_text(settings, encoding="utf-8")

        origin, repo = tmp / "origin.git", tmp / "repo"
        sh(["git", "init", "-q", "--bare", "-b", "main", str(origin)], tmp)
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        (repo / ".ai").mkdir()
        (repo / ".ai" / "PROJECT.md").write_text(project_md, encoding="utf-8")
        (repo / ".gitignore").write_text(".ai/tmp/\n", encoding="utf-8")
        for name in ("review.sh", "review-gemini.sh"):
            (repo / "scripts").mkdir(exist_ok=True)
            shutil.copy(ROOT / "scripts" / name, repo / "scripts" / name)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "base")
        git(repo, "remote", "add", "origin", str(origin))
        git(repo, "push", "-q", "origin", "main")
        git(repo, "checkout", "-q", "-b", "feat")
        if phase == "plan":
            git(repo, "commit", "-q", "--allow-empty", "-m", "plan")
        else:
            (repo / "src.txt").write_text("changed\n", encoding="utf-8")
            git(repo, "add", "src.txt")
            git(repo, "commit", "-q", "-m", "code")
        git(repo, "push", "-q", "-u", "origin", "feat")
        if stale == "dir":
            git(repo, "worktree", "add", "-q", "--detach", ".ai/tmp/gemini-worktree", "HEAD")
            (repo / ".ai" / "tmp" / "gemini-worktree" / "left.txt").write_text("x", encoding="utf-8")
        elif stale == "entry":
            git(repo, "worktree", "add", "-q", "--detach", ".ai/tmp/gemini-worktree", "HEAD")
            rmtree(repo / ".ai" / "tmp" / "gemini-worktree")

        env = {k: v for k, v in os.environ.items() if not (k.startswith("GEMINI_") or k in ("AGY", "MILESTONE_RUN", "AI_SESSION"))}
        env.update(ident_env())
        keep_path = [e for e in os.environ.get("PATH", "").split(os.pathsep)
                     if real or not any(os.path.exists(os.path.join(e, n)) for n in ("agy", "agy.exe"))]
        env["PATH"] = os.pathsep.join([str(stubs)] + keep_path)
        env.update(STUB_LOG=p(log), STUB_CAP=p(cap), STUB_FIXTURE=p(tmp / "fixture.json"), STUB_DONE_ROUNDS=str(done),
                   CODEX_MODE=codex, AGY_MODE=agy, AGY_JSON=p(tmp / ("change.json" if agy == "change" else "accept.json")),
                   CODEX_HOME=p(tmp / "codex"))
        if not real:
            env.update(HOME=p(home), USERPROFILE=str(home), LOCALAPPDATA=str(la))
        if agy_mode == "explicit":
            env["AGY"] = p(tmp / "agy")
        elif agy_mode == "missing":
            env["AGY"] = "agy-missing"
        env.update(env_extra or {})
        guard = sh([BASH, "-c", "command -v gh codex"], repo, env).stdout.split()
        assert len(guard) == 2 and all("/stubs/" in g.replace("\\", "/") for g in guard), guard

        before = git(repo, "worktree", "list", "--porcelain")
        res = sh([BASH, "scripts/review.sh", "7", "none"], repo, env)
        r.rc, r.out = res.returncode, res.stdout + res.stderr
        r.comments = [(cap / f"c{i}.md").read_text(encoding="utf-8") for i in range(len(list(cap.iterdir())))]
        r.log = log
        r.agy_calls = int((log / "agy_n").read_text()) if (log / "agy_n").exists() else 0
        r.codex_called = (log / "codex_called").exists()
        files = {f.name: f.read_text(encoding="utf-8") for f in log.iterdir()}
        r.read = files.__getitem__
        listing = git(repo, "worktree", "list", "--porcelain")
        r.worktree_before = before
        assert listing.count("worktree ") == 1, listing
        assert not (repo / ".ai" / "tmp" / "gemini-worktree").exists()
        assert git(repo, "worktree", "prune", "--dry-run").strip() == ""
        return r
    finally:
        if not keep:
            rmtree(tmp)
