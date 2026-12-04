#!/usr/bin/env python3
"""Self-test for scripts/context-hook.py (kept separate so both files stay well under 300 lines)."""
import importlib.util, json, os, shutil, tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("context_hook", Path(__file__).with_name("context-hook.py"))
ch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ch)


def self_test():
    d = tempfile.mkdtemp()
    try:
        def fixture(name, total, model="claude-sonnet-4-5", side=None):
            p = os.path.join(d, name)
            with open(p, "w", encoding="utf-8") as f:
                f.write(json.dumps({"type": "assistant", "message": {"model": model, "usage": {"input_tokens": 1}}}) + "\n")
                f.write(json.dumps({"type": "assistant", "message": {"model": model, "usage": {
                    "input_tokens": 2, "cache_read_input_tokens": total - 12, "cache_creation_input_tokens": 10}}}) + "\n")
                if side:
                    f.write(json.dumps({"type": "assistant", "isSidechain": True, "message": {"model": model, "usage": {"input_tokens": side}}}) + "\n")
                f.write(json.dumps({"type": "user", "message": {"content": "hi"}}) + "\n")
            return p

        def run(path, event="PreToolUse", tool="Read", inp=None, cwd="", **env):
            payload = {"transcript_path": path, "hook_event_name": event, "tool_name": tool, "tool_input": inp or {}}
            if cwd:
                payload["cwd"] = cwd
            return ch.decide(payload, env)

        T, F = {"AI_ROLE": "task"}, "Native auto-compaction will run"
        os.mkdir(os.path.join(d, ".git"))
        sub = os.path.join(d, "scripts")
        os.mkdir(sub)
        # 200k window: warn 60k, stop 70k, hard 100k
        lo, w2, s2, b2 = fixture("lo", 50000), fixture("w2", 66000), fixture("s2", 75000, side=190000), fixture("b2", 105000)
        assert ch.context_size(s2) == (75000, "claude-sonnet-4-5")
        assert run(lo, "UserPromptSubmit", **T) == (0, "", "")
        assert "Context is 66k (33%). Commit and push WIP" in run(w2, "UserPromptSubmit", **T)[1]
        assert run(w2) == (0, "", "")
        m2 = run(s2)[1]
        assert F in m2 and run(s2)[0] == 0 and "start_session" not in m2 and "fresh session" not in m2
        assert all(x in m2 for x in ("Done", "Left", "Next", "Open findings", "Issue-PR", "Checkpoint"))
        assert run(b2, tool="Edit", inp={"file_path": "src/a.ts"}, cwd=d)[0] == 2
        assert run(b2, tool="Write", inp={"file_path": ".ai/HANDOFF.md"}, cwd=d)[0] == 0
        # past the cap a session can still start its successor (and load that tool's schema), nothing else
        assert run(b2, tool="mcp__ccd_session__start_session", inp={"title": "t", "prompt": "p"})[0] == 0
        assert run(b2, tool="ToolSearch", inp={"query": "select:mcp__ccd_session__start_session"})[0] == 0
        assert run(b2, tool="ToolSearch", inp={"query": "select:Read"})[0] == 2
        assert run(b2, tool="SendMessage", inp={"to": "x", "message": "m"})[0] == 2
        assert "start_session" in run(b2, tool="Read", inp={"file_path": "a"})[2]
        assert run(b2, tool="Edit", inp={"file_path": os.path.join(d, ".ai", "STATE.md")}, cwd=d)[0] == 0
        assert run(b2, tool="Edit", inp={"file_path": os.path.join(d, ".ai", "STATE.md")}, cwd=sub)[0] == 0  # root allowed from subdir
        assert run(b2, tool="Edit", inp={"file_path": os.path.join(sub, ".ai", "STATE.md")}, cwd=sub)[0] == 2  # nested rejected from subdir
        assert run(b2, tool="Write", inp={"file_path": ".ai/HANDOFF.md"})[0] == 2  # missing cwd fails closed
        assert run(b2, tool="Write", inp={"file_path": "repo/.ai/HANDOFF.md"})[0] == 2  # missing cwd + nested
        assert run(b2, tool="Write", inp={"file_path": "backup.ai/STATE.md"}, cwd=d)[0] == 2
        assert run(b2, tool="Write", inp={"file_path": "../other/.ai/STATE.md"}, cwd=d)[0] == 2
        assert run(b2, tool="Edit", inp={"file_path": os.path.join(d, "sub", ".ai", "STATE.md")}, cwd=d)[0] == 2
        if os.path.normcase("STATE.md") != os.path.normcase("state.md"):
            assert run(b2, tool="Edit", inp={"file_path": os.path.join(d, ".ai", "state.md")}, cwd=d)[0] == 2
        assert run(b2, event="UserPromptSubmit")[0] == 0  # never blocks prompt so /compact works

        # Handoff Bash allowlist vs bypass attempts
        for ok_cmd in (
            "git status",
            "git add -A && git commit -m 'wip [AIW-071]'",
            "git worktree list && git worktree prune",
            "gh pr comment 12 --body 'Done:\n- step 1\nLeft:\n- step 2'",
            "gh api -X PATCH repos/o/r/milestones/1 -f \"description=## Run log\n- #1 done\"",
            "gh api --method=PATCH repos/o/r/milestones/4 --raw-field description=ok",
            "bash .ai/tmp/session.sh release claude-20261202-1200",
        ):
            assert run(b2, tool="Bash", inp={"command": ok_cmd})[0] == 0, ok_cmd

        for bad_cmd in (
            "python -c 'open(\"src/a.ts\",\"w\").write(\"x\")'",
            "cat src/a.ts",
            "git status && python scripts/build.py",
            "git status || python scripts/build.py",
            "git status & python scripts/build.py",
            "(python scripts/build.py)",
            "git -c core.pager=python status",
            "git diff --output=src/a.ts",
            "git diff --ext-diff",
            "git add -p src/a.ts",
            "git commit -e",
            "git commit -m *",
            "git add *.py",
            "git add ~",
            "gh pr comment 12 --body *",
            "gh pr comment 12 --body {a,b}",
            "git branch -D feat",
            "git status # '\npython scripts/build.py\n#'",
            "git push",
            "git push origin",
            "git push --delete origin feat",
            "git push -d origin feat",
            "git push origin :feat",
            "git push origin +feat:feat",
            "git push origin +HEAD:main",
            "REF=+HEAD:main git push origin $REF",
            "GIT_SSH_COMMAND=evil git push origin feat",
            "git push origin $REF",
            "git push origin *",
            "git push origin ?feat",
            "git push origin [a-z]*",
            "/tmp/git status",
            "/tmp/gh pr view 1",
            "./bash .ai/tmp/session.sh release claude-1",
            "git push --force origin feat",
            "git push --force-with-lease origin feat",
            "git worktree remove --force ../wt",
            "git status | cat",
            "echo x > src/a.ts",
            "git commit -m \"$(cat src/a.ts)\"",
            "gh pr merge 12",
            "gh pr comment 12 --editor",
            "gh pr view 12 --web",
            "gh api -X DELETE repos/o/r/milestones/1",
            "gh api -X PATCH repos/o/r/milestones/1 -F description=@/etc/passwd",
            "gh api -X PATCH repos/o/r/milestones/1 -X DELETE",
            "gh api -X PATCH repos/o/r/milestones/1 -XDELETE",
            "gh api -X PATCH --method=DELETE repos/o/r/milestones/1",
            "gh api repos/o/r/milestones/1",
            "gh api -X PATCH repos/o/r/issues/1 -f body=x",
            "bash .ai/tmp/session.sh claim x",
            "bash /tmp/session.sh release x",
            "bash ../evil/session.sh release x",
        ):
            assert run(b2, tool="Bash", inp={"command": bad_cmd})[0] == 2, bad_cmd

        # 1M window: absolute caps win (warn 110k, stop 140k, hard 180k)
        ok1 = fixture("ok1", 100000, model="claude-opus-5-5")
        w1 = fixture("w1", 120000, model="claude-sonnet-5-5")
        s1 = fixture("s1", 150000, model="claude-sonnet-4-5[1m]")
        h1 = fixture("h1", 190000, model="claude-opus-5-5")
        assert run(ok1, **T) == (0, "", "") and run(ok1) == (0, "", "")
        assert "Context is 120k (12%)" in run(w1, **T)[1] and run(w1) == (0, "", "")
        assert F in run(s1)[1] and run(s1)[0] == 0
        assert run(h1, tool="Read", **T)[0] == 2 and run(h1, tool="Bash", inp={"command": "git commit -m wip"}, **T)[0] == 0
        assert run(h1, tool="Read", AI_CONTEXT_HARD="0", **T)[0] == 0

        # explicit overrides: pct and absolute (absolute wins)
        assert run(w1, AI_CONTEXT_WARN_PCT="20", **T) == (0, "", "")
        assert run(h1, AI_CONTEXT_STOP_PCT="30", AI_CONTEXT_HARD="0") == (0, "", "")
        assert run(w1, AI_CONTEXT_WARN="400000", AI_CONTEXT_WARN_PCT="1", **T) == (0, "", "")
        assert run(os.path.join(d, "missing.jsonl")) == (0, "", "")
        from context_hook_roles_test import roles_test
        roles_test(ch)
        print("ok")
        return 0
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(self_test())
