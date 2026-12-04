#!/usr/bin/env python3
"""Threshold ordering for the managed autoCompactWindow (trigger = 100000 - 29000) and the session-hierarchy doc checks."""
import json, os, re, shutil, tempfile
from pathlib import Path

from context_hook_test import ch

ROOT = Path(__file__).resolve().parent.parent
TRIGGER = 100000 - 29000
OVERSHOOT = 15100  # window 100000 probes, first compact_boundary preTokens vs trigger 71000: 83454 (+12454, probe4), 85563 (+14563, probe5); see docs/evidence/aiw090-compaction-probe.md. Max rounded up with margin


def compact_test():
    d = tempfile.mkdtemp()
    try:
        def at(total, model):
            p = os.path.join(d, f"t{total}{model}")
            line = {"type": "assistant", "message": {"model": model, "usage": {"input_tokens": total}}}
            Path(p).write_text(json.dumps(line) + "\n", encoding="utf-8")
            return p

        def run(total, model):
            payload = {"transcript_path": at(total, model), "hook_event_name": "PreToolUse", "tool_name": "Edit",
                       "tool_input": {"file_path": "src/a.ts"}, "cwd": d}
            return ch.decide(payload, {})

        lim = lambda w: tuple(ch.limit(k, w, {}) for k in ("AI_CONTEXT_WARN", "AI_CONTEXT_STOP", "AI_CONTEXT_HARD"))
        # 200k: compaction lands past stop and, even with the observed overshoot, before hard
        assert lim(200000) == (60000, 70000, 100000)
        assert lim(200000)[1] < TRIGGER and lim(200000)[2] - (TRIGGER + OVERSHOOT) >= 10000  # measured headroom 100000 - 85563 = 14437
        code, out, err = run(TRIGGER, "claude-sonnet-4-5")
        assert code == 0 and err == "" and "start_session" not in out and "Native auto-compaction will run" in out
        code, out, err = run(100000, "claude-sonnet-4-5")
        assert code == 2 and "start_session" in err  # #126 hard cap unchanged
        # 1M: compaction fires before the first hook threshold
        assert lim(1000000) == (110000, 140000, 180000) and TRIGGER < lim(1000000)[0]
        assert run(TRIGGER, "claude-opus-5-5") == (0, "", "")
        # the setting never reaches the hook: its window comes from the model, so 100000 stays a documented what-if
        assert lim(100000) == (30000, 35000, 50000) and ch.window("claude-sonnet-4-5", TRIGGER, {}) == 200000
        docs_test()
        return 0
    finally:
        shutil.rmtree(d, ignore_errors=True)


def docs_test():
    read = lambda n: (ROOT / n).read_text(encoding="utf-8")
    wf = read("WORKFLOW.md")
    sec = wf[wf.index("## Session hierarchy"):]
    for s in ("autoCompactWindow", "100000", "#123", "--accept-unverified-boundary", "Reuse first"):
        assert s in sec, s
    assert "Only the owner gives `--accept-unverified-boundary`" in wf
    for s in ("continues fresh", "/compact", "switch between the two mid-run", "stay the default until"):
        assert s not in wf, s
    for n in ("OWNER.md", "SETUP.md", "README.md"):
        assert "successor" not in read(n).lower(), n
    assert "becomes the default path" not in read("SETUP.md")
    assert "`milestone-loop.py` overnight" not in read("CHATGPT-PROJECT.md")
    for n in ("sync_machine_claude.py", "sync_machine_apply.py", "sync_machine_journal.py", "context-hook.py"):
        assert not re.search(r"Attempt:|handoff_ready|ack_step", read(f"scripts/{n}")), n  # no successor machinery
