#!/usr/bin/env python3
"""Mocked tests for scripts/investigate-gemini.sh (zero live agy calls).

Run: python scripts/investigate_gemini_test.py
"""
import subprocess, tempfile
from pathlib import Path

from investigate_gemini_harness import (
    BASH, assert_clean_worktrees, create_escape_link, git, invoke, make_env, make_repo, posix, rmtree,
)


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

        # Staged content edit during run with identical porcelain status shape (`M  src/app.py`)
        (repo / "src" / "app.py").write_text('print("staged-v1")\n', encoding="utf-8")
        git(repo, "add", "src/app.py")
        before_status = git(repo, "status", "--porcelain")
        env, _ = make_env(tmp, repo, mode="write-staged")
        r = invoke(repo, env, "g4s", "scan")
        assert git(repo, "status", "--porcelain") == before_status
        assert r.returncode == 0 and "INVESTIGATE: SKIPPED (main checkout changed" in r.stdout and not (repo / ".ai/tmp/brief-g4s.md").exists()
        git(repo, "reset", "-q", "HEAD", "src/app.py")
        git(repo, "checkout", "-q", "--", "src/app.py")

        for tid, kw, expect in [
            ("g5", dict(mode="sleep", extra={"GEMINI_TIMEOUT": "1", "GEMINI_GRACE": "1"}), "INVESTIGATE: SKIPPED (timeout"),
            ("g6", dict(mode="quota"), "INVESTIGATE: SKIPPED (quota;"),
            ("g7", dict(mode="unauth"), "INVESTIGATE: SKIPPED (not signed in"),
            ("g8", dict(agy_path="agy-does-not-exist"), "INVESTIGATE: SKIPPED (agy not found"),
            ("g9", dict(localapp_agy=True), "INVESTIGATE: OK"),
        ]:
            env, _ = make_env(tmp, repo, **kw)
            assert expect in invoke(repo, env, tid, "scan").stdout, (tid, expect)

        env, log = make_env(tmp, repo, mode="denied")
        assert "INVESTIGATE: SKIPPED (command permission denied" in invoke(repo, env, "g10", "scan").stdout
        assert (log / "agy_n_0").read_text().strip() == "2"
        env, log = make_env(tmp, repo, mode="denied-once")
        assert "INVESTIGATE: OK (.ai/tmp/brief-g11.md)" in invoke(repo, env, "g11", "scan").stdout
        assert (log / "agy_n_0").read_text().strip() == "2"
        assert_clean_worktrees(repo)
    finally: rmtree(tmp)


def test_codex_and_claude_fallback_chain():
    tmp = Path(tempfile.mkdtemp(prefix="inv_fb_"))
    try:
        repo = make_repo(tmp)
        # Gemini low quota -> Tier 2 Codex read-only fallback runs inside detached worktree and caps <=80 lines
        env, log = make_env(tmp, repo, usage="low", codex_mode="big", codex_rollout=dict(h5=20, week=30))
        r = invoke(repo, env, "fb1", "scan")
        assert r.returncode == 0 and "INVESTIGATE: OK (.ai/tmp/brief-fb1.md) [fallback: codex]" in r.stdout, r.stdout + r.stderr
        lines = (repo / ".ai/tmp/brief-fb1.md").read_text(encoding="utf-8").splitlines()
        assert len(lines) == 80 and "provider: codex" in lines[2] and "fallback_from: antigravity" in lines[2]
        assert "gemini-investigate-fb1" in (log / "codex_cwd_0").read_text(encoding="utf-8")
        assert_clean_worktrees(repo)

        # Codex blocked at week >=80%, 5h >=85%, stale >2h, or worktree edit -> Tier 3 native Claude fallback
        for tid, kw, expect in [
            ("fb2", dict(usage="low", codex_rollout=dict(h5=10, week=80)), "codex weekly 80% >= 80%"),
            ("fb3", dict(usage="low", codex_rollout=dict(h5=85, week=10)), "codex 5h 85% >= 85%"),
            ("fb4", dict(usage="low", codex_rollout=dict(age_s=7500)), "codex usage stale"),
            ("fb5", dict(usage="low", codex_mode="write-wt", codex_rollout=dict(h5=10, week=10)), "Codex modified worktree"),
        ]:
            env_c, _ = make_env(tmp, repo, **kw)
            r = invoke(repo, env_c, tid, "scan")
            assert r.returncode == 0 and "INVESTIGATE: SKIPPED" in r.stdout and expect in r.stdout and "fallback: claude" in r.stdout, (tid, r.stdout)
            assert not (repo / f".ai/tmp/brief-{tid}.md").exists()
        assert_clean_worktrees(repo)
    finally: rmtree(tmp)


if __name__ == "__main__":
    test_happy_and_truncation()
    test_invalid_inputs_and_symlink_escape()
    test_concurrency_dirty_main_and_stale_worktree()
    test_guards_isolation_and_failures()
    test_codex_and_claude_fallback_chain()
    print("investigate_gemini_test: all cases passed")
