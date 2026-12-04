#!/usr/bin/env python3
"""Role caps, child transcript selection, compaction reset and hard-cap gate/push checks for
scripts/context-hook.py (run by `python scripts/context-hook.py --test`)."""
import json, os, shutil, subprocess, tempfile, time


def _write(p, totals, side=False, model="claude-sonnet-4-5"):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        for n in totals:
            f.write(json.dumps({"type": "assistant", "isSidechain": side, "message": {"model": model, "usage": {"input_tokens": n}}}) + "\n")
    return p


def roles_test(ch):
    d = tempfile.mkdtemp()
    try:
        def run(path, tool="Read", inp=None, cwd="", extra=None, **env):
            data = {"transcript_path": path, "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp or {}, "cwd": cwd}
            data.update(extra or {})
            return ch.decide(data, env)

        # compaction/reset: the newest usage line wins
        comp = _write(os.path.join(d, "comp.jsonl"), [150000, 20000])
        assert ch.context_size(comp)[0] == 20000 and run(comp, AI_ROLE="task") == (0, "", "")

        # child transcript selection (real layout from the 2026-12-04 payload probe)
        parent = _write(os.path.join(d, "s1.jsonl"), [190000])  # parent past the hard cap
        _write(os.path.join(d, "s1", "subagents", "agent-a1.jsonl"), [5000, 66000], side=True)
        child = {"session_id": "s1", "agent_id": "a1", "agent_type": "general-purpose"}
        code, out, _ = run(parent, extra=child)
        assert code == 0 and "Context is 66k" in out and "Commit WIP" not in out  # child measured, task role
        assert ch.context_size(os.path.join(d, "s1", "subagents", "agent-a1.jsonl")) is None  # parent mode skips sidechain
        assert run(parent, extra=dict(child, agent_id="zz")) == (0, "", "")  # missing child: fail open, not parent
        for bad in ({"session_id": ""}, {"session_id": ".."}, {"agent_id": "a/../b"}, {"agent_id": "a\\b"}):
            assert run(parent, extra=dict(child, **bad)) == (0, "", ""), bad
        assert run(parent)[0] == 2  # parent's own call still blocked

        # roles: defaults equal today's caps; role env beats generic; hard default never relaxed
        w66 = _write(os.path.join(d, "w66.jsonl"), [66000])
        for r in ("task", "mechanical", "planning", "implementation", "complex", "consolidation"):
            assert "Context is 66k" in run(w66, AI_ROLE=r)[1], r
        assert run(w66, AI_ROLE="master") == (0, "", "") and run(w66, AI_ROLE="weird") == (0, "", "")
        assert run(w66, AI_ROLE="planning", AI_CONTEXT_WARN_PLANNING="70000") == (0, "", "")
        assert run(w66, AI_ROLE="planning", AI_CONTEXT_WARN_PLANNING_PCT="40", AI_CONTEXT_WARN="1") == (0, "", "")
        assert run(w66, AI_ROLE="planning", AI_CONTEXT_WARN_PLANNING="70000", AI_CONTEXT_WARN_PLANNING_PCT="1") == (0, "", "")
        assert "Context is 66k" in run(w66, AI_ROLE="master", AI_CONTEXT_STOP_MASTER="60000")[1]
        big = _write(os.path.join(d, "big.jsonl"), [190000], model="claude-opus-5-5")  # 1M window: abs 180k wins
        for r in ("task", "master", "planning", "complex"):
            assert run(big, AI_ROLE=r)[0] == 2, r
        assert run(big, AI_ROLE="task", AI_CONTEXT_HARD_TASK="0")[0] == 0
        assert run(_write(os.path.join(d, "p.jsonl"), [101000]), AI_ROLE="complex")[0] == 2  # 200k: 50% = 100k

        # hard cap: gate alone touches marker; push alone only after a PASS for HEAD
        repo = os.path.join(d, "repo")
        os.mkdir(repo)
        g = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True).stdout.strip()
        g("init", "-q", "-b", "feat")
        g("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x")
        sha, tmp = g("rev-parse", "--short=12", "HEAD"), os.path.join(repo, ".ai", "tmp")
        hard = lambda cmd: run(big, tool="Bash", inp={"command": cmd}, cwd=repo)[0]
        push = "git push -u origin feat"
        assert hard(push) == 2  # no gate entry
        assert hard("python .ai/tmp/gate.py") == 0 and os.path.exists(os.path.join(tmp, "gate-pending"))
        for bad in ("python .ai/tmp/gate.py --x", "python gate.py", "python .ai/tmp/gate.py; git push origin feat",
                    "python .ai/tmp/gate.py && git push origin feat"):
            assert hard(bad) == 2, bad

        def entry(stamp, s, verdict):
            os.makedirs(os.path.join(tmp, "gate-history"), exist_ok=True)
            open(os.path.join(tmp, "gate-history", f"{stamp}-{s}-{verdict}.log"), "w").close()
            with open(os.path.join(tmp, "gate.log"), "w") as f:
                f.write(f"GATE: {verdict}\n")

        time.sleep(0.05)
        entry("20261204T000001Z", sha, "PASS")
        assert hard(push) == 0 and hard("git push origin feat") == 0
        for bad in ("git -C . push origin feat", "git push origin HEAD:feat", "git push origin other", "git push upstream feat",
                    "git add -A && git commit -m x && git push -u origin feat", "git commit -m x; git push origin feat",
                    "git push origin feat && git status", "git push --all origin feat"):
            assert hard(bad) == 2, bad
        entry("20261204T000002Z", sha, "FAIL")
        assert hard(push) == 2 and hard("git add -A && git commit -m x") == 0
        entry("20261204T000003Z", "nohead", "FAIL")
        assert hard(push) == 2
        entry("20261204T000004Z", "0123456789ab", "PASS")  # PASS for another commit
        assert hard(push) == 2
        entry("20261204T000005Z", sha, "PASS")
        assert hard(push) == 0
        with open(os.path.join(tmp, "gate.log"), "w") as f:
            f.write("GATE: FAIL: x\n")
        assert hard(push) == 2
        entry("20261204T000006Z", sha, "PASS")
        time.sleep(0.05)
        assert hard("python3 .ai/tmp/gate.py") == 0  # gate restarted, then crashed before logging
        assert hard(push) == 2 and hard("git commit -m wip") == 0
    finally:
        shutil.rmtree(d, ignore_errors=True)
