#!/usr/bin/env python3
"""Mocked tests for scripts/delegate-codex.sh (zero live codex calls).

Run: python scripts/delegate_codex_test.py
"""
import os, sys, tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from delegate_codex_harness import git, invoke, make_env, make_repo, posix, rmtree


def test_overflow_activation_and_5h_non_trigger():
    tmp = Path(tempfile.mkdtemp(prefix="del_ovf_"))
    try:
        repo = make_repo(tmp)
        env, log = make_env(tmp)
        # Regular flow (<85%): overflow off -> FALLBACK, zero codex calls
        r = invoke(repo, env, "--task-id", "t1", "--risk", "low", "--tier", "small", "--prompt", "fix")
        assert r.returncode == 10 and "DELEGATE: FALLBACK" in r.stdout and not (log / "codex_n").exists(), r.stdout

        # 5h Claude quota alone NEVER triggers overflow
        env5, log = make_env(tmp, extra={"AI_CLAUDE_5H_PCT": "95"})
        r = invoke(repo, env5, "--task-id", "t1", "--risk", "low", "--tier", "small", "--prompt", "fix")
        assert r.returncode == 10 and "5h Claude quota never triggers" in r.stdout and not (log / "codex_n").exists(), r.stdout

        # AI_CLAUDE_OVERFLOW=1, --overflow, and toggle file activate; AI_CLAUDE_OVERFLOW=0 overrides toggle
        env_on, _ = make_env(tmp, extra={"AI_CLAUDE_OVERFLOW": "1"})
        assert invoke(repo, env_on, "--task-id", "t2", "--risk", "low", "--tier", "small", "--check-only").returncode == 0
        assert invoke(repo, env, "--task-id", "t2", "--risk", "low", "--tier", "small", "--overflow", "--check-only").returncode == 0
        toggle = repo / ".ai/tmp/claude-overflow"; toggle.parent.mkdir(parents=True, exist_ok=True); toggle.write_text("on\n", encoding="utf-8")
        assert invoke(repo, env, "--task-id", "t2", "--risk", "low", "--tier", "small", "--check-only").returncode == 0
        env_off, _ = make_env(tmp, extra={"AI_CLAUDE_OVERFLOW": "0"})
        assert invoke(repo, env_off, "--task-id", "t2", "--risk", "low", "--tier", "small", "--check-only").returncode == 10
    finally: rmtree(tmp)


def test_codex_quota_freshness_and_standalone_adoption():
    tmp = Path(tempfile.mkdtemp(prefix="del_q_"))
    try:
        # Standalone .ai/tmp/ adoption (no scripts/review.sh, nested rollout log)
        repo = make_repo(tmp, standalone=True)
        env, _ = make_env(tmp, rollout_kw=dict(h5=84, week=79, nested=True), extra={"AI_CLAUDE_OVERFLOW": "1"})
        r = invoke(repo, env, "--task-id", "q0", "--risk", "low", "--tier", "small", "--check-only", script=".ai/tmp/delegate-codex.sh")
        assert r.returncode == 0 and "DELEGATE: ELIGIBLE (codex 5h 84%, week 79%)" in r.stdout, r.stdout + r.stderr

        # Fail closed on week >=80%, 5h >=85%, stale >2h, past secondary/primary resets_at, missing/corrupt log
        cases = [
            ("week80", dict(with_rollout=True, rollout_kw=dict(h5=10, week=80)), "weekly usage 80% >= 80%"),
            ("h5_85", dict(with_rollout=True, rollout_kw=dict(h5=85, week=10)), "5h usage 85% >= 85%"),
            ("stale", dict(with_rollout=True, rollout_kw=dict(age_s=7500)), "stale"),
            ("past_w", dict(with_rollout=True, rollout_kw=dict(s_delta=-60)), "stale/past"),
            ("past_5", dict(with_rollout=True, rollout_kw=dict(p_delta=-60)), "stale/past"),
            ("missing", dict(with_rollout=False), "missing or unreadable"),
            ("corrupt", dict(with_rollout=True, rollout_kw=dict(corrupt=True)), "missing or unreadable"),
        ]
        for label, kw, expect in cases:
            env_c, log = make_env(tmp, extra={"AI_CLAUDE_OVERFLOW": "1"}, **kw)
            r = invoke(repo, env_c, "--task-id", label, "--risk", "low", "--tier", "small", "--prompt", "x", script=".ai/tmp/delegate-codex.sh")
            assert r.returncode == 10 and expect in r.stdout and not (log / "codex_n").exists(), (label, r.returncode, r.stdout, r.stderr)
    finally: rmtree(tmp)


def test_eligibility_scope_expansion_and_safety():
    tmp = Path(tempfile.mkdtemp(prefix="del_safe_"))
    try:
        repo = make_repo(tmp)
        plan = tmp / "plan.md"; plan.write_text("Approved plan\n", encoding="utf-8")
        env, log = make_env(tmp, extra={"AI_CLAUDE_OVERFLOW": "1"})

        # Mandatory Codex review tasks & standard-without-plan rejected pre-run
        for args, expect in [
            (["--risk", "medium", "--tier", "standard", "--plan", posix(plan)], "risk 'medium'"),
            (["--risk", "high", "--tier", "small"], "risk 'high'"),
            (["--risk", "low", "--tier", "small", "--domain", "save"], "domain 'save'"),
            (["--risk", "low", "--tier", "small", "--domain", "networking"], "domain 'networking'"),
            (["--risk", "low", "--tier", "small", "--domain", "security"], "domain 'security'"),
            (["--risk", "low", "--tier", "standard"], "requires --plan"),
        ]:
            r = invoke(repo, env, "--task-id", "el", "--prompt", "x", *args)
            assert r.returncode == 10 and expect in r.stdout and not (log / "codex_n").exists(), (args, r.stdout)

        # Standard low-risk with plan succeeds; docs-only editing README.md succeeds
        r = invoke(repo, env, "--task-id", "ok_std", "--risk", "low", "--tier", "standard", "--plan", posix(plan), "--prompt", "fix")
        assert r.returncode == 0 and "DELEGATE: OK" in r.stdout and "changed_files: src/app.py" in r.stdout, r.stdout
        git(repo, "checkout", "-q", "--", ".")

        env_d, _ = make_env(tmp, mode="docs-ok", extra={"AI_CLAUDE_OVERFLOW": "1"})
        r = invoke(repo, env_d, "--task-id", "ok_doc", "--risk", "medium", "--tier", "standard", "--domain", "docs", "--prompt", "docs")
        assert r.returncode == 0 and "DELEGATE: OK" in r.stdout and "README.md" in r.stdout, r.stdout
        git(repo, "checkout", "-q", "--", ".")

        # Post-run safety: docs touching code, protected edit, untracked workflow/auth (-uall), rename protected, rogue commit
        for mode, dom, expect in [
            ("docs-code", "docs", "docs-only scope expanded"),
            ("prot-edit", "general", "protected path modified"),
            ("prot-new", "general", "protected path modified"),
            ("sens-new", "general", "sensitive path"),
            ("rename-prot", "general", "protected path modified"),
            ("commit", "general", "created commit"),
        ]:
            env_m, _ = make_env(tmp, mode=mode, extra={"AI_CLAUDE_OVERFLOW": "1"})
            r = invoke(repo, env_m, "--task-id", mode, "--risk", "low", "--tier", "small", "--domain", dom, "--prompt", "do")
            assert r.returncode == 10 and expect in r.stdout, (mode, r.returncode, r.stdout, r.stderr)
            git(repo, "reset", "-q", "--hard", "HEAD~1" if mode == "commit" else "HEAD")
            git(repo, "clean", "-fdq")
    finally: rmtree(tmp)


def test_failures_timeout_and_compact_output():
    tmp = Path(tempfile.mkdtemp(prefix="del_out_"))
    try:
        repo = make_repo(tmp)
        # Timeout & failure preserve worktree edits and return FALLBACK (exit 10)
        env_t, _ = make_env(tmp, mode="sleep", extra={"AI_CLAUDE_OVERFLOW": "1", "CODEX_DELEGATE_TIMEOUT": "1", "CODEX_DELEGATE_GRACE": "1"})
        r = invoke(repo, env_t, "--task-id", "to", "--risk", "low", "--tier", "small", "--prompt", "x")
        assert r.returncode == 10 and "codex timeout" in r.stdout and "src/app.py" in r.stdout, r.stdout
        assert "# partial" in (repo / "src/app.py").read_text(encoding="utf-8")
        git(repo, "checkout", "-q", "--", ".")

        env_f, _ = make_env(tmp, mode="fail", extra={"AI_CLAUDE_OVERFLOW": "1"})
        r = invoke(repo, env_f, "--task-id", "fl", "--risk", "low", "--tier", "small", "--prompt", "x")
        assert r.returncode == 10 and "codex exited 3" in r.stdout and "src/app.py" in r.stdout, r.stdout
        git(repo, "checkout", "-q", "--", ".")

        # Oversized 500-line stdout log + 120-line summary -> compact stdout <=25 lines, raw log saved
        env_b, _ = make_env(tmp, mode="big", extra={"AI_CLAUDE_OVERFLOW": "1"})
        r = invoke(repo, env_b, "--task-id", "big", "--risk", "low", "--tier", "small", "--prompt", "x")
        out_lines = r.stdout.splitlines()
        assert r.returncode == 0 and len(out_lines) <= 25 and "<!-- truncated to 15 lines -->" in r.stdout, (len(out_lines), r.stdout)
        raw_log = (repo / ".ai/tmp/delegate-codex-big.log").read_text(encoding="utf-8")
        assert "verbose log line 500" in raw_log and "verbose log line 500" not in r.stdout
    finally: rmtree(tmp)


if __name__ == "__main__":
    test_overflow_activation_and_5h_non_trigger()
    test_codex_quota_freshness_and_standalone_adoption()
    test_eligibility_scope_expansion_and_safety()
    test_failures_timeout_and_compact_output()
    print("delegate_codex_test: all cases passed")
