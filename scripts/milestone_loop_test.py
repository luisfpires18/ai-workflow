#!/usr/bin/env python3
"""Self-test for scripts/milestone-loop.py with a fake gh, git, bash and claude (no network).

Run: python scripts/milestone-loop.py --test   (or this file directly)
"""

import importlib.util
import io
import json
import os
import re
import shutil
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

spec = importlib.util.spec_from_file_location("milestone_loop", Path(__file__).with_name("milestone-loop.py"))
ml = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ml)

DESC = """## Outcome
Login works.

## Tasks
Run in this order. A task starts only when its dependency is merged; closed Issues are done.
1. #1 [WEB-001] Form (depends on: None)
1. #2 [WEB-002] Submit (depends on: #1)
1. #3 [WEB-003] Docs (depends on: None)

## Open questions
- None
"""
OK = json.dumps({"usage": {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 5},
                 "total_cost_usd": 0.5, "result": "ok"})
CLEAN = json.dumps({"usage": {}, "result": "All checks pass.\nCLOSEOUT: CLEAN"})
AUTH = {"loggedIn": True, "authMethod": "claude.ai", "apiProvider": "firstParty", "subscriptionType": "max",
        "email": "owner@example.com", "orgName": "Org"}
DENIED = json.dumps({"permission_denials": [{"tool_name": "Bash", "tool_input": {"command": "gh release delete aiw-102-no-such-tag --yes"}}]})
FORBIDDEN = {"--resume", "--continue", "--fork-session", "--bg"}


def merge(fake, n):
    fake.prs[n] = {"number": 10 + n, "state": "MERGED", "headRefOid": "f" * 40, "title": f"Fix (closes #{n})", "body": ""}
    return 0, OK


def push(fake, n):
    pr = fake.prs.setdefault(n, {"number": 10 + n, "state": "OPEN", "title": "WIP", "body": f"Closes #{n}"})
    pr["headRefOid"] = str(len(fake.claude_calls)) * 40
    return 0, OK


def nothing(fake, n):
    return 0, OK


def garbage(fake, n):
    push(fake, n)  # even with a new commit, unreadable output counts as no progress
    return 1, "Error: something broke {"


class Fake:
    def __init__(self, states=None, sessions=(), week=50, branch="dev", dirty=""):
        self.desc, self.states = DESC, dict(states or {1: "open", 2: "open", 3: "open"})
        self.prs, self.sessions, self.comments, self.claude_calls, self.patches = {}, list(sessions), [], [], 0
        self.usage = f"CODEX USAGE: 5h 10%, week {week}%\nCODEX WEEK RESETS: 2026-12-01T00:00:00Z (epoch 1)\n"
        self.branch, self.dirty = branch, dirty
        self.closeouts, self.closeout = 0, lambda f: (0, CLEAN)  # default: milestone passes
        self.milestones = [{"number": 3, "title": "M0"}, {"number": 7, "title": "M1: Login"}]
        self.auth, self.probe, self.probes, self.envs = (0, json.dumps(AUTH)), lambda f: (0, DENIED), 0, []
        self.claims, self.releases, self.busy_after, self.close_fails = [], [], None, False
        self.desktop, self.registered = (lambda sid: 0), []

    def __call__(self, cmd, env=None, timeout=None, console=False):
        c = list(cmd)
        if c[:2] == ["bash", ".ai/tmp/session.sh"]:
            if c[2] == "release":
                self.releases.append(c[3])
                return 0, "RELEASED\n"
            self.claims.append(c[3])
            if self.busy_after is not None and len(self.claims) > self.busy_after:
                return 3, "BUSY: session other holds this folder.\n"
            return 0, f"CLAIMED by {c[3]}\n"
        if c == ["claude", "auth", "status"]:
            return self.auth
        if c[:3] == ["claude", "--desktop", "--resume"]:
            assert console and timeout == 120 and env["AI_ROLE"] == "task", (console, timeout)
            self.registered.append(c[3])
            return self.desktop(c[3]), ""
        if c[:2] == ["git", "rev-parse"]:
            return 0, self.branch + "\n"
        if c[:2] == ["git", "status"]:
            return 0, self.dirty
        if c[:2] == ["git", "pull"] or c[:3] == ["gh", "repo", "view"]:
            return 0, "o/r\n"
        if c[:2] == ["gh", "api"]:
            a = c[2:]
            if a[0].startswith("repos/o/r/milestones?"):
                return 0, json.dumps(self.milestones)
            if a == ["repos/o/r/milestones/7"]:
                return 0, json.dumps({"number": 7, "description": self.desc})
            if a[:3] == ["-X", "PATCH", "repos/o/r/milestones/7"] and a[3] == "-f":
                self.desc, self.patches = a[4].split("=", 1)[1], self.patches + 1
                return 0, "{}"
            m = re.fullmatch(r"repos/o/r/issues/(\d+)", a[0])
            if m:
                return 0, self.states[int(m[1])] + "\n"
        if c[:3] == ["gh", "pr", "list"]:
            return 0, json.dumps(list(self.prs.values()))
        if c[:3] == ["gh", "issue", "close"]:
            if not self.close_fails:
                self.states[int(c[3])] = "closed"
            return 0, ""
        if c[:3] == ["gh", "issue", "comment"]:
            self.comments.append((int(c[3]), c[-1]))
            return 0, ""
        if c[:2] == ["bash", ml.REVIEW] and c[2] == "--usage":
            return 0, self.usage
        if c[:2] == ["claude", "-p"]:
            assert not any(ml.PROD_ENV.search(k) for k in env), "production env leaked"
            assert not [k for k in env if k.startswith(("CLAUDE", "ANTHROPIC")) and k != "CLAUDE_CONFIG_DIR"], "session env leaked"
            assert env["AI_ROLE"] == "task" and env["AI_SESSION"] and env["MILESTONE_RUN"] == "M1: Login"
            self.envs.append(env)
            if c[4] == "haiku":
                assert c[3:] == ml.flags("haiku"), c
                self.probes += 1
                return self.probe(self)
            i = c.index("--session-id")
            assert c[3:i] == ml.flags("sonnet") and c[i + 2] == "--name" and len(c) == i + 4 and not FORBIDDEN & set(c), c
            self.claude_calls.append(c)
            if "close-out" in c[2]:
                self.closeouts += 1
                code, out = self.closeout(self)
            else:
                code, out = self.sessions.pop(0)(self, int(re.search(r"#(\d+)", c[2])[1]))
            try:  # a real session echoes its --session-id
                data = json.loads(out)
                out = json.dumps({"session_id": c[i + 1], **data}) if isinstance(data, dict) else out
            except ValueError:
                pass
            return code, out
        raise AssertionError(f"unexpected command: {c}")

    def log(self):
        """Task lines without time and session tail."""
        return [re.sub(r" session \S+( desktop .*)?$", "", re.sub(r"^- \S+ ", "", ln))
                for ln in ml.run_log(self.desc) if ml.LOG_LINE.match(ln)]


def go(fake, title="M1: Login", **kw):
    with redirect_stdout(io.StringIO()):
        return ml.loop(title, run=fake, **{"accept": True, **kw})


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
            return 0, "{}"
        fake.closeout = add_fix
        fake.prs = {}
        assert go(fake) == 0 and fake.closeouts == 2 and fake.states[4] == "closed", fake.log()

        # a defect that keeps coming back stops after 3 close-outs
        fake = Fake({1: "closed", 2: "closed", 3: "closed"}, [merge] * 5)
        def again(f):
            k = 4 + f.closeouts
            f.states[k] = "open"
            f.desc = ml.set_section(f.desc, "Tasks", ml.section(f.desc, "Tasks") + f"\n1. #{k} [WEB-00{k}] Fix (depends on: None)")
            return 0, "{}"
        fake.closeout = again
        assert go(fake) == 0 and fake.closeouts == 3, fake.log()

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
        assert go(fake) == 0
        assert fake.log()[0] == "#1 handoff claude output was not valid JSON (1 of 2 before stuck) (0 tok)", fake.log()
        assert "note by a person" in fake.desc, "text in the Run log must stay"
        assert ml.session(lambda c, env=None: (0, "[1, 2]"), "p", "n", {})[0] is None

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
