#!/usr/bin/env python3
"""Self-test for the AIW-076 launch paths: fresh sessions, child environment, billing, folder lock,
result checks, Desktop registration, Milestone match, detach and the boundary gate. Fakes only, no model.

Run: python scripts/milestone-loop.py --test   (milestone_loop_test.self_test() calls launch_tests()
inside its temporary repository folder)
"""

import io
import json
import os
import re
import subprocess
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import milestone_launch as la
from milestone_closeout_test import closeout_tests
from milestone_loop_fakes import AUTH, CLEAN, DEFECTS, OK, Fake, go, merge, ml, push

UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
DONE_1 = {1: "open", 2: "closed", 3: "closed"}


def out_of(fake, title="M1: Login", **kw):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = ml.loop(title, run=fake, **{"accept": True, **kw})
    return code, buf.getvalue()


def opt(c, flag):
    return c[c.index(flag) + 1]


def summary(fake):
    return ml.section(fake.desc, "Run summary") or ""


def fail(fake, n):  # new commits, readable JSON, but the session exited non-zero
    push(fake, n)
    return 1, OK


def launch_tests():
    # 1. two issues, #2 depends on #1: two fresh sessions in order, own UUID and name, no history flags
    fake = Fake({1: "open", 2: "open", 3: "closed"}, [merge, merge])
    assert go(fake) == 0
    tasks = [c for c in fake.claude_calls if "close-out" not in c[2]]
    assert [re.search(r"#(\d+)", c[2])[1] for c in tasks] == ["1", "2"]
    ids = [opt(c, "--session-id") for c in fake.claude_calls]
    assert len(set(ids)) == 3 and all(UUID.match(i) for i in ids), ids
    assert [opt(c, "--name") for c in fake.claude_calls] == [
        "M1: Login #1 [WEB-001] Form", "M1: Login #2 [WEB-002] Submit", "M1: Login close-out 1"]
    assert all(ml.LOCK in c[2] for c in fake.claude_calls) and "CLOSEOUT: CLEAN" in fake.claude_calls[2][2]
    log = ml.run_log(fake.desc)
    assert log[0].endswith(la.BOUNDARY), log
    assert log[1].endswith(f"#1 done PR #11 merged (125 tok) session {ids[0]} desktop ok"), log
    assert log[2].endswith(f"#2 done PR #12 merged (125 tok) session {ids[1]} desktop ok"), log
    assert log[3].endswith(f"close-out 1 (0 tok) session {ids[2]} desktop ok"), log
    assert fake.registered == ids and "milestone verified" in summary(fake)

    # 2. child environment: invoking session's names gone, task names set, production names dropped
    base = {"PATH": "p", "CLAUDE_CONFIG_DIR": "c", "CLAUDE_CODE_SESSION_ID": "s", "CLAUDECODE": "1",
            "ANTHROPIC_BASE_URL": "u", "ANTHROPIC_API_KEY": "k", "PROD_TOKEN": "t", "AI_SESSION": "old"}
    assert la.child_env(base, "M1: Login", "lock-1") == {
        "PATH": "p", "CLAUDE_CONFIG_DIR": "c", "AI_ROLE": "task", "AI_SESSION": "lock-1", "MILESTONE_RUN": "M1: Login"}

    # 3. billing: the measured login passes and prints no email; each bad case refuses before any session
    code, out = out_of(Fake(DONE_1, [merge]))
    assert code == 0 and "subscriptionType max" in out and "owner@example.com" not in out and "Org" not in out
    bad = [(0, json.dumps({**AUTH, "apiKeySource": "ANTHROPIC_API_KEY"})), (0, json.dumps({**AUTH, "authMethod": "apiKey"})),
           (0, json.dumps({**AUTH, "loggedIn": False})), (0, json.dumps({k: v for k, v in AUTH.items() if k != "subscriptionType"})),
           (0, "Logged in as someone"), (1, json.dumps(AUTH)), (0, json.dumps({**AUTH, "subscriptionType": "free"})),
           (0, json.dumps({**AUTH, "subscriptionType": "api_usage"}))]
    for auth in bad:
        fake = Fake(DONE_1, [merge])
        fake.auth = auth
        code, out = out_of(fake)
        assert code == 2 and not fake.claude_calls and not fake.probes and not fake.patches and not fake.claims, auth
        assert "owner@example.com" not in out
    with redirect_stdout(io.StringIO()):  # the plan allowlist ignores case
        assert la.billing(lambda c, env=None: (0, json.dumps({**AUTH, "subscriptionType": "Team"})), {}) is None

    # 4. lock: BUSY at start refuses; the given AI_SESSION is claimed and handed to every child; BUSY mid-run stops
    fake = Fake(DONE_1, [merge])
    fake.busy_after = 0
    assert go(fake) == 2 and not fake.claude_calls and not fake.probes and not fake.patches and not fake.releases
    os.environ["AI_SESSION"] = "claude-20261203-1200"
    fake = Fake({1: "open", 2: "open", 3: "closed"}, [merge, merge])
    assert go(fake) == 0 and set(fake.claims) == {"claude-20261203-1200"} and len(fake.claims) == 4  # start + 3 sessions
    assert {e["AI_SESSION"] for e in fake.envs} == {"claude-20261203-1200"} and fake.releases == ["claude-20261203-1200"]
    os.environ["AI_SESSION"] = "test-lock"
    fake = Fake({1: "open", 2: "open", 3: "closed"}, [merge, merge])
    fake.busy_after = 2  # start and #1 claim, then BUSY before #2
    assert go(fake) == 2 and len(fake.claude_calls) == 1 and "stopped: folder lock busy" in summary(fake)

    # 5. session failure: non-zero exit with new commits is no progress; twice is stuck with an Issue comment
    fake = Fake(DONE_1, [fail, fail])
    assert go(fake) == 0
    assert fake.log() == ["#1 handoff claude session failed (1 of 2 before stuck) (125 tok)",
                          "#1 stuck claude session failed, 2 sessions in a row without progress (125 tok)"], fake.log()
    assert fake.comments and fake.comments[0][0] == 1 and "stuck" in fake.comments[0][1]
    fake = Fake(DONE_1, [lambda f, n: (push(f, n), (0, json.dumps({**json.loads(OK), "session_id": "other"})))[1], merge])
    assert go(fake) == 2 and fake.log()[0].startswith("#1 handoff claude session failed"), fake.log()
    assert ml.run_log(fake.desc)[-1].endswith("desktop failed identity") and not fake.registered  # wrong ID
    assert "pending" not in fake.desc  # the pending line is replaced by the result line

    # 6. blocked: #1 goes stuck, so open #2 (depends on #1) never starts; no close-out, the run ends and says why
    fake = Fake({1: "open", 2: "open", 3: "closed"}, [fail, fail])
    code, out = out_of(fake)
    assert code == 0 and "no startable task left" in out and "no startable task left" in summary(fake)
    assert [re.search(r"#(\d+)", c[2])[1] for c in fake.claude_calls] == ["1", "1"] and fake.closeouts == 0
    assert fake.states[2] == "open" and not any("#2 " in ln for ln in fake.log())

    closeout_tests()

    # an interrupted probe: the child may still run, so the lock stays and nothing starts, for this or another Milestone
    def probe_cut(f):
        f.alive.add(opt(f.probe_cmd, "--session-id"))
        raise KeyboardInterrupt
    fake = Fake(DONE_1, [merge])
    fake.probe = probe_cut
    previous = os.environ.get("AI_SESSION")
    os.environ["AI_SESSION"] = "test-lock"
    try:
        try:
            go(fake)
            raise AssertionError("expected the interruption")
        except KeyboardInterrupt:
            pass
        other = Fake(DONE_1, [merge])
        other.milestones, other.alive = [{"number": 7, "title": "M2: Other"}], fake.alive
        assert go(fake) == 2 and go(other, "M2") == 2 and fake.probes == 1 and not other.probes
        assert not fake.releases and not other.releases and not fake.claude_calls + other.claude_calls
    finally:
        os.environ.pop("AI_SESSION") if previous is None else os.environ.update(AI_SESSION=previous)
    fake.alive.clear()

    # a failed or malformed PR lookup is unknown: nothing starts; a merged PR is picked up once it works
    for bad in [(1, "HTTP 502"), (0, "oops"), (0, "{}"), (0, "[1]"), (0, '[{"title": "#1"}]'),
                (0, '[{"number": 11, "state": null, "headRefOid": null, "title": "#1", "body": ""}]'),
                (0, '[{"number": 11, "state": "DRAFT", "headRefOid": "a", "title": "#1", "body": ""}]')]:
        fake = Fake(DONE_1, [merge])
        merge(fake, 1)
        fake.pr_list = [bad]
        assert go(fake) == 2 and not fake.claude_calls and "stopped: PR lookup failed" in summary(fake), bad
        assert go(fake) == 0 and fake.states[1] == "closed" and fake.log() == ["#1 done PR #11 merged (0 tok)"], bad
    # lookup fails after the session: result and session ID are logged, no miss, the rerun starts no second session
    fake = Fake(DONE_1, [merge])
    fake.pr_list = [None, (1, "HTTP 502")]
    assert go(fake) == 2 and fake.log() == ["#1 paused PR lookup failed (125 tok)"], fake.log()
    sid = opt(fake.claude_calls[0], "--session-id")
    assert f"session {sid} desktop ok" in fake.desc and "pending" not in fake.desc and not fake.comments
    assert go(fake) == 0 and fake.states[1] == "closed" and [c for c in fake.claude_calls if "close-out" not in c[2]] == fake.claude_calls[:1]

    # 8. already merged: no session, Issue closed; merged but still open after the close call stops the run
    fake = Fake(DONE_1)
    merge(fake, 1)
    assert go(fake) == 0 and fake.states[1] == "closed" and fake.log() == ["#1 done PR #11 merged (0 tok)"]
    assert [opt(c, "--name") for c in fake.claude_calls] == ["M1: Login close-out 1"]
    fake = Fake(DONE_1, [merge])
    fake.close_fails = True
    assert go(fake) == 2 and "stopped: could not close #1" in summary(fake) and fake.closeouts == 0

    # 9. registration failure or timeout stops the run after logging the result; a rerun does not redo the task
    def late(sid):
        raise subprocess.TimeoutExpired("claude", 120)
    for desk, word in [(lambda sid: 1, "desktop failed 1"), (late, "desktop failed timeout")]:
        fake = Fake({1: "open", 2: "open", 3: "closed"}, [merge, merge])
        fake.desktop = desk
        assert go(fake) == 2 and len(fake.claude_calls) == 1 and fake.states == {1: "closed", 2: "open", 3: "closed"}
        assert fake.log() == ["#1 done PR #11 merged (125 tok)"] and ml.run_log(fake.desc)[1].endswith(word)
        assert "stopped: Desktop registration failed" in summary(fake)
        calls = len(fake.claude_calls)
        fake.desktop = desk  # still failing: the next run starts nothing
        assert go(fake) == 2 and len(fake.claude_calls) == calls
        fake.desktop = lambda sid: 0
        assert go(fake) == 0 and [opt(c, "--name").split()[2] for c in fake.claude_calls[1:2]] == ["#2"]
        # the same on a close-out: a clean result is not reported as verified
        fake = Fake({1: "closed", 2: "closed", 3: "closed"})
        fake.desktop = desk
        assert go(fake) == 2 and fake.closeouts == 1 and "milestone verified" not in summary(fake)
        assert go(fake) == 2 and fake.closeouts == 1  # no new close-out while its registration is unresolved
        fake.desktop = lambda sid: 0
        assert go(fake) == 0 and fake.closeouts == 2 and "milestone verified" in summary(fake)
    # merged, but the child reported another session ID: logged as a registration failure, nothing advances
    other = (0, json.dumps({**json.loads(OK), "session_id": "other"}))
    fake = Fake({1: "open", 2: "open", 3: "closed"}, [lambda f, n: (merge(f, n), other)[1], merge])
    assert go(fake) == 2 and len(fake.claude_calls) == 1 and fake.states[1] == "closed" and not fake.registered
    assert ml.run_log(fake.desc)[1].endswith("desktop failed identity")

    # the runner dies after the child merged, before the result is logged: the next run registers it, no rerun
    def died(f, n):
        merge(f, n)
        f.alive.add(opt(f.claude_calls[-1], "--session-id"))  # the child outlives the runner
        raise KeyboardInterrupt
    fake = Fake({1: "open", 2: "closed", 3: "closed"}, [died])
    try:
        go(fake)
        raise AssertionError("expected the interruption")
    except KeyboardInterrupt:
        pass
    sid = opt(fake.claude_calls[0], "--session-id")
    assert ml.run_log(fake.desc)[-1].endswith(f"session {sid} desktop failed pending for #1")
    assert not fake.releases  # the surviving child keeps the lock
    previous = os.environ.get("AI_SESSION")
    os.environ["AI_SESSION"] = fake.claims[0]  # same ID again: the lock is ours, the child is still not done
    try:
        probes = fake.probes
        assert go(fake) == 2 and not fake.registered and len(fake.claude_calls) == 1 and not fake.releases
        # the guard covers the folder: another Milestone starts no probe, session or release either
        other = Fake({1: "closed", 2: "closed", 3: "closed"})
        other.milestones, other.alive = [{"number": 7, "title": "M2: Other"}], fake.alive
        assert go(other, "M2") == 2 and not other.probes and not other.claude_calls and not other.releases
        assert go(fake, launch=lambda lock: 1 / 0) == 2 and fake.probes == probes  # --detach refuses too
    finally:
        os.environ.pop("AI_SESSION") if previous is None else os.environ.update(AI_SESSION=previous)
    fake.alive.clear()
    fake.desktop = lambda sid: 1  # cannot register: nothing advances
    assert go(fake) == 2 and fake.states[1] == "open"
    fake.desktop = lambda sid: 0
    assert go(fake) == 0 and fake.states[1] == "closed" and fake.registered[:2] == [sid, sid]
    assert [opt(c, "--name") for c in fake.claude_calls[1:]] == ["M1: Login close-out 1"]
    assert f"session {sid} desktop failed pending for #1" in fake.desc  # issue-to-session link kept

    # 10. M<n> resolves to its Milestone; an ambiguous or unknown prefix refuses
    fake = Fake(DONE_1, [merge])
    assert go(fake, "M1") == 0 and opt(fake.claude_calls[0], "--name") == "M1: Login #1 [WEB-001] Form"
    for title in ("M1", "M9"):
        fake = Fake(DONE_1, [merge])
        fake.milestones.append({"number": 8, "title": "M1: Other"})
        assert go(fake, title) == 2 and not fake.claude_calls and not fake.claims

    # 11. dry run: no flag needed, no PATCH, no claim, no claude -p, no registration
    for states in (DONE_1, {1: "closed", 2: "closed", 3: "closed"}):
        fake = Fake(states, [merge])
        assert go(fake, dry=True, accept=False) == 0
        assert not fake.patches and not fake.claims and not fake.claude_calls and not fake.probes and not fake.registered

    # 12. detach: flags per platform, retry without breakaway when Windows refuses it; --detach preflights first
    class Popen:
        def __init__(self, refuse=False):
            self.calls, self.refuse = [], refuse

        def __call__(self, argv, **kw):
            self.calls.append(kw)
            if self.refuse and kw.get("creationflags", 0) & 0x01000000:
                raise OSError("access denied")
            return type("Proc", (), {"pid": 4242})()
    p = Popen()
    assert la.detach(["x"], {}, popen=p, nt=False) == 4242 and p.calls[0]["start_new_session"] and "creationflags" not in p.calls[0]
    p = Popen()
    assert la.detach(["x"], {}, popen=p, nt=True) == 4242 and p.calls[0]["creationflags"] == 0x08000000 | 0x200 | 0x01000000
    assert p.calls[0]["stdin"] == subprocess.DEVNULL
    p = Popen(refuse=True)
    assert la.detach(["x"], {}, popen=p, nt=True) == 4242 and [c["creationflags"] for c in p.calls] == [0x09000200, 0x08000200]
    assert "breakaway from job refused" in Path(la.LOG).read_text(encoding="utf-8")
    fake, started, lock = Fake(DONE_1, [merge]), [], [".ai/tmp/session.sh"]
    assert go(fake, launch=lambda rid: started.append(rid) or 4242) == 0 and Path(la.RUNNER).read_text().split() == ["4242"]
    assert started == ["test-lock-runner"] and fake.claims == ["test-lock", "test-lock-runner"] and not fake.claude_calls
    fake(["bash", *lock, "release", "test-lock"])  # the invoking session ends: the runner keeps the folder
    assert fake.holder == "test-lock-runner"
    fake.runners, claims = {4242}, len(fake.claims)  # while it lives, a second run or launch refuses before any claim
    for rid in ("test-lock", "test-lock-runner"):
        os.environ["AI_SESSION"] = rid
        assert go(fake) == 2 and go(fake, launch=started.append) == 2 and len(fake.claims) == claims and len(started) == 1
    fake.runners.clear()
    fake(["bash", *lock, "release", "test-lock-runner"])  # it ended; its marker is stale and blocks nothing
    assert go(fake, launch=started.append) == 2 and started[-1] == "test-lock-runner"  # no PID: a rerun keeps the ID
    assert fake.holder == "test-lock-runner" and fake.releases[-1] == "test-lock-runner"  # handed back, not leaked
    os.environ["AI_SESSION"] = "test-lock"
    fake(["bash", *lock, "release", "test-lock-runner"])

    def boom(rid):
        raise OSError("refused")
    assert go(fake, launch=boom) == 2 and fake.holder == "test-lock" and fake.releases[-1] == "test-lock-runner"
    assert go(fake) == 0 and fake.holder is None and not Path(la.RUNNER).exists()  # a finished run frees both
    with redirect_stderr(io.StringIO()):
        assert ml.main(["M1", "--dry-run", "--detach"]) == 2 and ml.main(["--detach"]) == 2

    # 13. boundary gate: no flag refuses before claim; a probe the deny list did not stop refuses before any task
    fake = Fake(DONE_1, [merge])
    code, out = out_of(fake, accept=False)
    assert code == 2 and "NOT VERIFIED" in out and not fake.claims and not fake.probes and not fake.claude_calls and not fake.patches
    for res in [(0, json.dumps({"permission_denials": []})), (0, json.dumps({"result": "deleted"})), (1, "oops")]:
        fake = Fake(DONE_1, [merge])
        fake.probe = lambda f, r=res: r
        assert go(fake) == 2 and fake.probes == 1 and not fake.claude_calls and not fake.patches, res
    assert len(la.DENY) == 10 and "PowerShell(gh api --method DELETE:*)" in la.DENY
    assert json.loads(ml.flags("haiku")[-1]) == {"permissions": {"deny": la.DENY}}
