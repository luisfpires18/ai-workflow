#!/usr/bin/env python3
"""Mocked tests for scripts/review.sh and scripts/review-gemini.sh (REVIEW.md "Gemini plan review").

Usage (from Git Bash, repository root):
  python scripts/review_test.py            all mocked cases; the real gh, codex and agy are never called
  python scripts/review_test.py --smoke    case 1 once with the real agy (gh and codex stay stubbed; nothing is posted)

Each case builds a temporary git repository with a bare origin and runs `bash scripts/review.sh 7 none` in it.
gh, codex and agy are stubs in a temporary folder placed first on PATH.
"""

import json
import os
import shutil
import stat
import subprocess
import sys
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


def p(path):
    return Path(path).as_posix()  # Git Bash accepts C:/... paths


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


def git(repo, *args):
    res = sh(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args], repo, ident_env())
    assert res.returncode == 0, f"git {args}: {res.stderr}"
    return res.stdout


def ident_env():
    env = dict(os.environ)
    for k in ("GIT_AUTHOR", "GIT_COMMITTER"):
        env[k + "_NAME"], env[k + "_EMAIL"] = "t", "t@example.com"
    return env


def verdict(status, req):
    return f"findings\nREVIEW STATUS: {status}\nROUND: 1 of 12\nSCOPE: s\nFINDINGS: f\nREQUIRED CHANGES: {req}\n"


FIXTURE = {
    "title": "t", "body": "plan", "headRefName": "feat", "headRefOid": "x", "reviews": [{"body": "r"}],
    "comments": [
        {"body": "<!-- codex-review -->\nold codex"}, {"body": "<!-- gemini-review -->\nold gemini"},
        {"body": "<!-- review-consolidation -->\nold consolidation"}, {"body": "## Final Claude review (x)"},
        {"body": "plain owner comment"},
    ],
}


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

        # repository with a bare origin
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
        if stale == "dir":  # a copy left by a crashed run
            git(repo, "worktree", "add", "-q", "--detach", ".ai/tmp/gemini-worktree", "HEAD")
            (repo / ".ai" / "tmp" / "gemini-worktree" / "left.txt").write_text("x", encoding="utf-8")
        elif stale == "entry":  # registered, but the folder was deleted by hand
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
        # Guard: gh and codex must be the stubs, so nothing real can ever post or spend quota.
        guard = sh([BASH, "-c", "command -v gh codex"], repo, env).stdout.split()
        assert len(guard) == 2 and all("/stubs/" in g.replace("\\", "/") for g in guard), guard

        before = git(repo, "worktree", "list", "--porcelain")
        res = sh([BASH, "scripts/review.sh", "7", "none"], repo, env)
        r.rc, r.out = res.returncode, res.stdout + res.stderr
        r.comments = [(cap / f"c{i}.md").read_text(encoding="utf-8") for i in range(len(list(cap.iterdir())))]
        r.log = log
        r.agy_calls = int((log / "agy_n").read_text()) if (log / "agy_n").exists() else 0
        r.codex_called = (log / "codex_called").exists()
        files = {f.name: f.read_text(encoding="utf-8") for f in log.iterdir()}  # read now: the folder is removed afterwards
        r.read = files.__getitem__
        # Nothing stale is left: one worktree, no Gemini folder, nothing for prune to remove.
        listing = git(repo, "worktree", "list", "--porcelain")
        r.worktree_before = before
        assert listing.count("worktree ") == 1, listing
        assert not (repo / ".ai" / "tmp" / "gemini-worktree").exists()
        assert git(repo, "worktree", "prune", "--dry-run").strip() == ""
        return r
    finally:
        if not keep:
            rmtree(tmp)


def gemini_comments(r):
    return [c for c in r.comments if c.startswith("<!-- gemini-review -->")]


def test_cases():
    # 1. plan round 1: Codex ACCEPTED, Gemini NEED CHANGES
    r = run_case(agy="change", stale="dir")
    assert r.rc == 0, (r.rc, r.out)
    assert "GEMINI: NEED CHANGES" in r.out, r.out
    assert len(r.comments) == 2 and r.comments[0].startswith("<!-- codex-review -->") and "advisory" in r.comments[1]
    assert gemini_comments(r) == [r.comments[1]]
    assert ".ai/tmp/gemini-worktree" in r.read("agy_cwd")
    seen = json.loads(r.read("agy_pr.json"))
    assert [c["body"] for c in seen["comments"]] == ["plain owner comment"] and "reviews" not in seen, seen
    # 2. Codex alone decides
    r = run_case(codex="change", agy="accept")
    assert r.rc == 10 and "GEMINI: ACCEPTED" in r.out, r.out
    # 3. round 2: no Gemini; GEMINI_RERUN=1 runs it
    r = run_case(done=1)
    assert r.rc == 0 and r.agy_calls == 0 and "not run (plan round 2" in r.out, r.out
    r = run_case(done=1, env_extra={"GEMINI_RERUN": "1"})
    assert r.rc == 0 and r.agy_calls == 1, r.out
    # 4. code phase: never
    r = run_case(phase="code", env_extra={"GEMINI_RERUN": "1"})
    assert r.rc == 0 and r.agy_calls == 0 and "not run (code phase)" in r.out, r.out
    r = run_case(env_extra={"GEMINI_REVIEW": "0"})
    assert r.agy_calls == 0 and "GEMINI_REVIEW=0" in r.out, r.out
    # 5. credits guard (nested key); unreadable settings also skip
    r = run_case(settings='{"a": {"useG1Credits": true}}')
    assert r.rc == 0 and r.agy_calls == 0 and "SKIPPED (useG1Credits" in r.out, r.out
    r = run_case(settings='{"useG1Credits": false}')
    assert r.agy_calls == 1 and len(r.comments) == 2, r.out
    r = run_case(settings="{not json")
    assert r.agy_calls == 0 and "SKIPPED (cannot read" in r.out, r.out
    # 6. Gemini writes a file
    r = run_case(agy="write")
    assert r.rc == 0 and "SKIPPED (Gemini modified" in r.out and gemini_comments(r) == [], r.out
    # 7. timeout
    r = run_case(agy="sleep", env_extra={"GEMINI_TIMEOUT": "2", "GEMINI_GRACE": "1"})
    assert r.rc == 0 and "SKIPPED (timeout" in r.out and gemini_comments(r) == [], r.out
    # 8. quota
    r = run_case(agy="quota")
    assert r.rc == 0 and "SKIPPED (quota)" in r.out and r.agy_calls == 1, r.out
    # 9. agy lookup
    r = run_case(agy_mode="missing")
    assert r.rc == 0 and "SKIPPED (agy not found)" in r.out, r.out
    r = run_case(agy_mode="localapp")
    assert r.rc == 0 and r.agy_calls == 1, r.out
    r = run_case(agy_mode="none")
    assert r.rc == 0 and "SKIPPED (agy not found)" in r.out, r.out
    # 10. Codex fails 3 times
    r = run_case(codex="fail")
    assert r.rc == 30 and r.comments == [] and r.codex_called, r.out
    # 11. command permission denied: one retry with the stricter prompt
    r = run_case(agy="denied")
    assert r.rc == 0 and r.agy_calls == 2 and "SKIPPED (command permission denied)" in r.out and gemini_comments(r) == [], r.out
    assert "previous attempt was denied" in r.read("agy_prompt_2") and "previous attempt" not in r.read("agy_prompt_1")
    r = run_case(agy="denied-once")
    assert r.rc == 0 and r.agy_calls == 2 and len(gemini_comments(r)) == 1, r.out
    # 12. prompt content
    prompt = r.read("agy_prompt_1")
    assert "Do not run shell commands" in prompt and ".ai/tmp/review/pr.json" in prompt and ".ai/tmp/review/pr.diff" in prompt
    assert "Earlier review comments" not in prompt and "view_image" not in prompt
    # the file list is built by review-gemini.sh before agy starts; the prompt only lists paths and forbids commands
    assert ".ai/PROJECT.md" in prompt and prompt.count("Do not run shell commands") == 1 and "run the following" not in prompt.lower()
    # the list comes from bash globs only: no find/ls anywhere in the helper
    helper = (Path(__file__).resolve().parent / "review-gemini.sh").read_text(encoding="utf-8")
    code = [ln.split("#", 1)[0].split() for ln in helper.splitlines()]
    assert not any(w in ("find", "ls") for ws in code for w in ws), "review-gemini.sh must not call find or ls"
    assert "globstar dotglob nullglob" in helper
    # 13. exit codes come from Codex alone
    for mode, code in (("accept", 0), ("change", 10), ("decline", 11)):
        assert run_case(codex=mode).rc == code
    r = run_case(done=12)
    assert r.rc == 20 and not r.codex_called and r.agy_calls == 0, r.out
    for mode in ("crash", "denied", "quota", "write", "unauth"):
        assert run_case(codex="accept", agy=mode).rc == 0 and run_case(codex="change", agy=mode).rc == 10
    # 14. unauthenticated agy
    for mode, code in (("accept", 0), ("change", 10)):
        r = run_case(codex=mode, agy="unauth")
        assert r.rc == code and "GEMINI: SKIPPED (not signed in; run agy once)" in r.out, r.out
        assert r.agy_calls == 1 and len(r.comments) == 1 and r.comments[0].startswith("<!-- codex-review -->")
    # 15a. a stale registered entry is pruned by a review run
    r = run_case(stale="entry")
    assert r.rc == 0 and "prunable" in r.worktree_before, r.worktree_before
    # 15d. module filtering fetches only declared modules, not names mentioned in descriptions
    r = run_case(project_md="# p\n## Shared workflow modules\n- `blender`: see media docs for captures\n")
    assert r.rc == 0 and ".ai/tmp/review/modules/blender.md" in r.read("agy_prompt_1") and "modules/media.md" not in r.read("agy_prompt_1")
    close_out_test()


def close_out_test():
    """15b/c: the WORKFLOW.md Close-out step 4 commands, run on four worktrees."""
    tmp = Path(tempfile.mkdtemp(prefix="closeout"))
    try:
        repo = tmp / "repo"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        (repo / "a.txt").write_text("a", encoding="utf-8")
        git(repo, "add", "a.txt")
        git(repo, "commit", "-q", "-m", "base")
        paths = {n: tmp / n for n in ("clean", "dirty", "other")}
        for n, d in paths.items():
            git(repo, "worktree", "add", "-q", "--detach", str(d), "HEAD")
        (paths["dirty"] / "new.txt").write_text("x", encoding="utf-8")
        # Step 4: only the paths this task created; clean ones go, dirty ones are reported.
        script = r'''
git worktree list > /dev/null
for w in "$@"; do
  if [ -z "$(git -C "$w" status --porcelain)" ]; then git worktree remove "$w"; else echo "KEPT $w has changes"; git -C "$w" status --porcelain; fi
done
git worktree prune
'''
        res = sh([BASH, "-c", script, "x", p(paths["clean"]), p(paths["dirty"])], repo, ident_env())
        assert res.returncode == 0, res.stderr
        assert f"KEPT {p(paths['dirty'])} has changes" in res.stdout and "new.txt" in res.stdout, res.stdout
        listing = git(repo, "worktree", "list", "--porcelain")
        assert p(paths["clean"]).lower() not in listing.replace("\\", "/").lower()
        for keep in (paths["dirty"], paths["other"], repo):
            assert p(keep).lower() in listing.replace("\\", "/").lower(), (keep, listing)
        assert git(repo, "worktree", "prune", "--dry-run").strip() == ""
    finally:
        rmtree(tmp)
    text = (ROOT / "WORKFLOW.md").read_text(encoding="utf-8")
    section = text.split("## Close-out", 1)[1].split("\n## ", 1)[0]
    for needle in ("git worktree remove", "git worktree prune", "status --porcelain"):
        assert needle in section, needle


def smoke():
    """Case 1 with the real agy and the real HOME. gh and codex stay stubbed: nothing is posted, no Codex quota is used."""
    before = subprocess.run(["git", "worktree", "list"], cwd=ROOT, capture_output=True, text=True).stdout
    r = run_case(agy="real", agy_mode="real", real=True, env_extra={"GEMINI_TIMEOUT": "600"}, keep=False)
    print(r.out)
    print("COMMENTS:", len(r.comments))
    for c in gemini_comments(r):
        print(c)
    assert "SKIPPED (command permission denied)" not in r.out, "agy still hits the command-permission denial"
    gc = gemini_comments(r)
    assert gc and "REVIEW STATUS:" in gc[0], "no parsed Gemini REVIEW STATUS block; see the GEMINI line above"
    after = subprocess.run(["git", "worktree", "list"], cwd=ROOT, capture_output=True, text=True).stdout
    assert before == after, (before, after)
    print("smoke passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--smoke"]:
        smoke()
    else:
        test_cases()
        print("review_test: all cases passed")
