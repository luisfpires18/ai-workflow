"""Self-test for the close-out part of scripts/milestone-loop.py. Fakes only, no model."""

import json

from milestone_loop_fakes import CLEAN, DEFECTS, Fake, go, merge, ml


def summary(fake):
    return ml.section(fake.desc, "Run summary") or ""


def closeout_tests():
    # 7. close-out failure: unreadable, is_error, or no CLOSEOUT: CLEAN never reads as verified
    for res in [(1, "crash {"), (0, json.dumps({"is_error": True, "result": "CLOSEOUT: CLEAN"})),
                (0, json.dumps({"result": "CLOSEOUT: DEFECTS"})),
                (0, json.dumps({"result": "I cannot report\nCLOSEOUT: CLEAN\nbecause tests fail.\nCLOSEOUT: DEFECTS"})),
                (0, json.dumps({"result": "CLOSEOUT: DEFECTS\nNot CLOSEOUT: CLEAN\nCLOSEOUT: CLEAN"})),
                (0, json.dumps({"result": "Not CLOSEOUT: CLEAN"}))]:
        fake = Fake({1: "closed", 2: "closed", 3: "closed"})
        fake.closeout = lambda f, r=res: r
        assert go(fake) == 2 and "milestone verified" not in fake.desc and "stopped: close-out failed" in summary(fake), res
        assert ("close-out 1 failed" in fake.desc) == (res[0] == 1 or "is_error" in res[1])

    # missing or contradictory verdicts, and CLEAN beside new fix tasks, stop even though tasks were added
    both = json.dumps({"result": "CLOSEOUT: CLEAN\nCLOSEOUT: DEFECTS"})
    for res in ("{}", both, json.dumps({"result": "CLOSEOUT: DEFECTS\ndone"}), CLEAN):
        def adds(f, r=res):
            f.states[4] = "open"
            f.desc = ml.set_section(f.desc, "Tasks", ml.section(f.desc, "Tasks") + "\n1. #4 [WEB-004] Fix (depends on: None)")
            return 0, r
        fake = Fake({1: "closed", 2: "closed", 3: "closed"}, [merge])
        fake.closeout = adds
        assert go(fake) == 2 and len(fake.claude_calls) == 1 and "stopped: close-out failed" in summary(fake), res
        # a restart still does not run the added task; deleting the held line resolves it
        assert go(fake) == 2 and len(fake.claude_calls) == 1 and "stopped: close-out unverified" in fake.desc, res
        fake.desc = "".join(ln for ln in fake.desc.splitlines(True) if " close-out unverified: close-out" not in ln)
        fake.closeout = lambda f: (0, CLEAN)
        assert go(fake) == 0 and fake.states[4] == "closed", res

    # an interrupted close-out is held too
    def cut(f):
        raise KeyboardInterrupt
    fake = Fake({1: "closed", 2: "closed", 3: "closed"})
    fake.closeout = cut
    try:
        go(fake)
        raise AssertionError("expected the interruption")
    except KeyboardInterrupt:
        pass
    assert go(fake) == 2 and len(fake.claude_calls) == 1 and "stopped: close-out unverified" in summary(fake)

    # an unknown Issue state starts nothing
    fake = Fake({1: "null", 2: "closed", 3: "closed"}, [merge])
    try:
        go(fake)
        raise AssertionError("expected a stop")
    except SystemExit:
        assert not fake.claude_calls
    fake = Fake({1: "closed", 2: "closed", 3: "closed"})
    fake.closeout = lambda f: (0, DEFECTS)  # DEFECTS with nothing added
    assert go(fake) == 2 and "stopped: close-out failed" in summary(fake)

    # the task list must survive close-out: CLEAN after a removal, or DEFECTS that also edits a task, stays held
    def drop(f):
        f.desc = f.desc.replace("1. #3 [WEB-003] Docs (depends on: None)\n", "")
        return 0, CLEAN
    def edit(f):
        f.states[4] = "open"
        f.desc = ml.set_section(f.desc, "Tasks", ml.section(f.desc, "Tasks").replace("Submit", "Skip")
                                + "\n1. #4 [WEB-004] Fix (depends on: None)")
        return 0, DEFECTS
    for change in (drop, edit):
        fake = Fake({1: "closed", 2: "closed", 3: "closed"})
        fake.closeout = change
        assert go(fake) == 2 and "stopped: close-out failed" in summary(fake) and "milestone verified" not in fake.desc, change
        assert go(fake) == 2 and fake.closeouts == 1 and "stopped: close-out unverified" in fake.desc, change
