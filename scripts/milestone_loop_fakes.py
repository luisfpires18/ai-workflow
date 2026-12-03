"""Fake gh, git, bash and claude (no network) shared by the milestone-loop self-tests, plus the runner module `ml`."""

import importlib.util
import io
import json
import re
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
DEFECTS = json.dumps({"usage": {}, "result": "One defect.\nCLOSEOUT: DEFECTS"})
AUTH = {"loggedIn": True, "authMethod": "claude.ai", "apiProvider": "firstParty", "subscriptionType": "max",
        "email": "owner@example.com", "orgName": "Org"}
DENIED = json.dumps({"permission_denials": [{"tool_name": "Bash", "tool_input": {"command": "gh release delete aiw-102-no-such-tag --yes"}}]})
FORBIDDEN = {"--resume", "--continue", "--fork-session", "--bg"}


def merge(fake, n):
    fake.prs[n] = {"number": 10 + n, "state": "MERGED", "headRefOid": "f" * 40, "title": "Fix", "body": f"Issue: #{n}\nTier: Small"}
    return 0, OK


def push(fake, n):
    pr = fake.prs.setdefault(n, {"number": 10 + n, "state": "OPEN", "title": "WIP", "body": f"Issue: #{n}"})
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
        self.pull = (0, "")
        self.pr_list = []  # queued replies for `gh pr list`; None or an empty queue answers from self.prs
        self.alive, self.runners, self.holder = set(), set(), None  # live session IDs, live runner PIDs, lock holder
        self.desktop, self.registered = (lambda sid: 0), []

    def __call__(self, cmd, env=None, timeout=None, console=False):
        c = list(cmd)
        if c[:2] == ["bash", ".ai/tmp/session.sh"]:
            if c[2] == "release":  # like session.sh: only the holder's own ID frees the folder
                self.releases.append(c[3])
                self.holder = None if self.holder == c[3] else self.holder
                return 0, "RELEASED\n"
            self.claims.append(c[3])
            if self.holder not in (None, c[3]) or self.busy_after is not None and len(self.claims) > self.busy_after:
                return 3, "BUSY: session other holds this folder.\n"
            self.holder = c[3]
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
        if c[0] in ("powershell", "ps"):
            if c[0] == "ps":
                if "pid=,args=" in c:
                    return 0, "".join(f" {p} python scripts/milestone-loop.py M1\n" for p in self.runners)
                return 0, "".join(f"claude -p x --session-id {s}\n" for s in self.alive)
            live = [s for s in self.alive if s in c[-1]] + [p for p in self.runners if f"ProcessId={p}'" in c[-1]]
            return 0, "ALIVE\n" if live else "GONE\n"
        if c[:2] == ["git", "pull"]:
            return self.pull
        if c[:3] == ["gh", "repo", "view"]:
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
            reply = self.pr_list.pop(0) if self.pr_list else None
            return reply or (0, json.dumps(list(self.prs.values())))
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
                assert c[3:-2] == ml.flags("haiku") and c[-2] == "--session-id", c
                self.probe_cmd = c
                self.probes += 1
                return self.probe(self)
            i = c.index("--session-id")
            assert c[3:i - 2] == ml.flags("sonnet") and c[i - 2] == "--name" and len(c) == i + 2 and not FORBIDDEN & set(c), c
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
