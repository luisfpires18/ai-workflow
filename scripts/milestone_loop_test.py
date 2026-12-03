#!/usr/bin/env python3
"""Self-test for scripts/milestone-loop.py with a fake gh, git, bash and claude (no network).

Run: python scripts/milestone-loop.py --test   (or this file directly)
"""

import json
import os
import shutil
import tempfile
from pathlib import Path

from milestone_loop_fakes import CLEAN, DEFECTS, DESC, Fake, garbage, go, merge, ml, nothing, push

def self_test():
    # picking order and dependencies
    tasks = ml.parse_tasks(DESC)
    assert tasks == [(1, "[WEB-001] Form", []), (2, "[WEB-002] Submit", [1]), (3, "[WEB-003] Docs", [])], tasks
    st = {1: "closed", 2: "open", 3: "open"}
    assert ml.pick(tasks, st.get, set()) == (2, "[WEB-002] Submit")
    assert ml.pick(tasks, {1: "open", 2: "open", 3: "open"}.get, set())[0] == 1
    assert ml.pick(tasks, {1: "open", 2: "open", 3: "open"}.get, {1})[0] == 3  # #2 waits on stuck #1
    assert ml.pick(tasks, {1: "closed", 2: "closed", 3: "closed"}.get, set()) is None

    # Run log round trip: other sections stay, lines parse back, stuck is read from the log
    d = ml.set_section(DESC, "Run log", "- 2026-11-25T10:00Z #1 handoff x (5 tok)")
    d = ml.set_section(d, "Run log", "\n".join(ml.run_log(d) + ["- 2026-11-25T11:00Z #1 stuck y (0 tok)"]))
    assert ml.run_log(d) == ["- 2026-11-25T10:00Z #1 handoff x (5 tok)", "- 2026-11-25T11:00Z #1 stuck y (0 tok)"]
    assert ml.stuck_issues(d) == {1} and ml.parse_tasks(d) == tasks
    assert d.startswith(DESC.rstrip()) and "## Open questions\n- None" in d
    mid = ml.set_section(d, "Tasks", "1. #9 [WEB-009] New (depends on: None)")
    assert ml.parse_tasks(mid) == [(9, "[WEB-009] New", [])] and ml.run_log(mid) == ml.run_log(d)
    assert "## Outcome\nLogin works." in mid and "## Open questions\n- None" in mid

    tmp, cwd, lock = tempfile.mkdtemp(), os.getcwd(), os.environ.get("AI_SESSION")
    os.chdir(tmp)
    os.environ["AI_SESSION"] = "test-lock"
    try:
        os.makedirs(".ai/tmp")
        Path(".ai/PROJECT.md").write_text("# P\nIntegration branch: `dev`\n")
        Path(ml.REVIEW).write_text("echo fake\n")
        Path(".ai/tmp/session.sh").write_text("echo fake\n")

        # safety: dirty tree or wrong branch refuses, before any GitHub call
        for fake in (Fake(dirty=" M a.py\n"), Fake(branch="feature/x")):
            assert go(fake) == 2 and fake.patches == 0 and not fake.claude_calls

        # done: one session merges, Issue closed, then nothing left
        fake = Fake({1: "open", 2: "closed", 3: "closed"}, [merge])
        assert go(fake) == 0
        assert fake.states[1] == "closed" and fake.log() == ["#1 done PR #11 merged (125 tok)"], fake.log()
        assert "done" in ml.section(fake.desc, "Run summary") and "$0.50" in fake.desc
        assert fake.desc.startswith(DESC.rstrip()), "rest of the description must stay"

        assert fake.closeouts == 1 and "close-out 1" in ml.section(fake.desc, "Run log")
        assert "milestone verified" in ml.section(fake.desc, "Run summary")

        # close-out finds a defect: adds fix task #4, the loop runs it, then a second close-out passes
        fake = Fake({1: "closed", 2: "closed", 3: "closed", 4: "open"}, [merge])
        def add_fix(f):
            f.desc = ml.set_section(f.desc, "Tasks", ml.section(f.desc, "Tasks") + "\n1. #4 [WEB-004] Fix (depends on: None)")
            f.closeout = lambda f: (0, CLEAN)
            return 0, DEFECTS
        fake.closeout = add_fix
        fake.prs = {}
        assert go(fake) == 0 and fake.closeouts == 2 and fake.states[4] == "closed", fake.log()

        # a defect that keeps coming back stops after 3 close-outs
        fake = Fake({1: "closed", 2: "closed", 3: "closed"}, [merge] * 5)
        def again(f):
            k = 4 + f.closeouts
            f.states[k] = "open"
            f.desc = ml.set_section(f.desc, "Tasks", ml.section(f.desc, "Tasks") + f"\n1. #{k} [WEB-00{k}] Fix (depends on: None)")
            return 0, DEFECTS
        fake.closeout = again
        assert go(fake) == 0 and fake.closeouts == 3, fake.log()

        # a failed pull starts no session, neither a task nor a close-out
        for states in ({1: "open", 2: "closed", 3: "closed"}, {1: "closed", 2: "closed", 3: "closed"}):
            fake = Fake(states, [merge])
            fake.pull = (1, "fatal: Not possible to fast-forward")
            assert go(fake) == 2 and not fake.claude_calls and not fake.closeouts, fake.log()

        # progress then done on the same Issue
        fake = Fake({1: "open", 2: "closed", 3: "closed"}, [push, merge])
        assert go(fake) == 0
        assert [ln.split(" ")[1] for ln in fake.log()] == ["handoff", "done"], fake.log()

        # stuck after 2 sessions without progress, then the loop moves on (#2 waits on #1, #3 runs)
        fake = Fake(sessions=[nothing, nothing, merge])
        assert go(fake) == 0
        log = fake.log()
        assert log[0] == "#1 handoff no new commits (1 of 2 before stuck) (125 tok)", log
        assert log[1].startswith("#1 stuck no new commits") and log[2].startswith("#3 done"), log
        assert fake.comments and fake.comments[0][0] == 1 and "stuck" in fake.comments[0][1]
        assert len(fake.claude_calls) == 3 and fake.states[2] == "open"

        # a later run skips the task the Run log marks stuck
        again = Fake({1: "open", 2: "open", 3: "closed"})
        again.desc = fake.desc
        assert go(again) == 0 and not again.claude_calls

        # >=97% weekly Codex usage continues via fallback chain by default; MILESTONE_STRICT_CODEX=1 pauses
        fake = Fake({1: "open", 2: "closed", 3: "closed"}, [merge], week=97)
        os.environ.pop("MILESTONE_STRICT_CODEX", None)
        assert go(fake) == 0 and fake.states[1] == "closed" and fake.log() == ["#1 done PR #11 merged (125 tok)"], fake.log()
        os.environ["MILESTONE_STRICT_CODEX"] = "1"
        try:
            fake = Fake(sessions=[merge], week=97)
            assert go(fake) == 0 and not fake.claude_calls
            assert fake.log() == ["#1 paused Codex week 97%, resets 2026-12-01T00:00:00Z (0 tok)"], fake.log()
            assert go(Fake({1: "open", 2: "closed", 3: "closed"}, [merge], week=96)) == 0
        finally:
            os.environ.pop("MILESTONE_STRICT_CODEX", None)

        # malformed claude JSON is no progress, not a crash
        fake = Fake({1: "open", 2: "closed", 3: "closed"}, [garbage, merge])
        fake.desc += "\n## Run log\nnote by a person\n"
        assert go(fake) == 2 and len(fake.claude_calls) == 1  # unreadable output: no ID to trust, stop
        assert ml.run_log(fake.desc)[-1].endswith("desktop failed identity")
        assert go(fake) == 0  # the retry registers it, then the task runs again
        assert fake.log()[0] == "#1 handoff claude output was not valid JSON (1 of 2 before stuck) (0 tok)", fake.log()
        assert "note by a person" in fake.desc, "text in the Run log must stay"
        assert ml.session(lambda c, env=None: (0, "[1, 2]"), "p", "n", {})[0] is None

        # an unrelated merged PR that only mentions #1 neither closes #1 nor skips its session
        fake = Fake({1: "open", 2: "closed", 3: "closed"}, [merge])
        fake.prs["x"] = {"number": 50, "state": "MERGED", "headRefOid": "e" * 40, "title": "Docs for #1",
                         "body": "Issue: #12\nSee #1 and closes #1 later."}
        assert go(fake) == 0 and len(fake.claude_calls) == 2 and fake.log() == ["#1 done PR #11 merged (125 tok)"], fake.log()

        # a pending registration is retried before the probe: a failing probe cannot block it, and #1 stays done
        fake = Fake({1: "open", 2: "open", 3: "closed"}, [merge, merge])
        fake.desktop = lambda sid: 1
        assert go(fake) == 2 and fake.states[1] == "closed"
        sid = fake.registered[0]
        fake.desktop, fake.probe = (lambda sid: 0), (lambda f: (0, json.dumps({"permission_denials": []})))
        assert go(fake) == 2 and fake.registered == [sid, sid] and len(fake.claude_calls) == 1
        assert fake.log() == ["#1 done PR #11 merged (125 tok)"] and f"retry session {sid} desktop ok" in fake.desc

        # dry run changes nothing
        fake = Fake(sessions=[merge])
        assert go(fake, dry=True) == 0 and fake.patches == 0 and not fake.claude_calls

        from milestone_launch_test import launch_tests  # AIW-076 cases, own file to stay under 300 lines
        launch_tests()
    finally:
        os.chdir(cwd)
        if lock is None:
            os.environ.pop("AI_SESSION", None)
        else:
            os.environ["AI_SESSION"] = lock
        shutil.rmtree(tmp, ignore_errors=True)
    print("milestone-loop: self-test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
