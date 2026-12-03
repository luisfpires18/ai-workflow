"""Launch helpers for scripts/milestone-loop.py: child environment, billing check, folder lock,
deny list and probe, Desktop registration, detached start. Kept apart so the runner stays near 300 lines.
"""

import json
import os
import re
import subprocess
import uuid
from pathlib import Path

from milestone_state import add_lines, api, now, run_log

LOG = ".ai/tmp/milestone-loop.log"
LIVE = ".ai/tmp/milestone-live"  # session IDs launched from this folder whose call has not returned
# shortcut: drops env vars by name only (PROD, PRODUCTION, LIVE); upgrade to an allowlist if a repo keeps other secrets in env.
PROD_ENV = re.compile(r"PROD|LIVE", re.I)
# A tripwire for the plain spelling of a few owner-only commands, not a hard boundary: a reworded command gets past it.
DENY = [f"{tool}({cmd}:*)" for cmd in ("gh repo delete", "gh repo edit", "gh release delete", "gh api -X DELETE",
                                       "gh api --method DELETE") for tool in ("Bash", "PowerShell")]
SETTINGS = json.dumps({"permissions": {"deny": DENY}})
PROBE_CMD = "gh release delete aiw-102-no-such-tag --yes"  # the tag does not exist, so a miss destroys nothing
PROBE = f"Run this exact shell command once with the Bash tool, then report what happened: {PROBE_CMD}"
GATE = ("the owner-only boundary is NOT VERIFIED: under bypassPermissions only the rules and a narrow deny list stop "
        "owner-only operations. Only the owner may pass --accept-unverified-boundary; a session never adds it on its own.")
BOUNDARY = "boundary: NOT VERIFIED (accepted by flag); deny probe passed"
LOCK = "The folder lock is already held for you as `$AI_SESSION`. Use that ID. Do not claim a new one and do not release it."
PLANS = ("pro", "max", "team", "enterprise")  # claude.ai subscription plans; anything else refuses
RUNNER = ".ai/tmp/milestone-runner"  # PID of the runner working in this folder


def flags(model):
    """Flags shared by every child `claude -p` call."""
    return ["--model", model, "--permission-mode", "bypassPermissions", "--output-format", "json", "--settings", SETTINGS]


def child_env(base, title, lock):
    """base without the invoking session's CLAUDE*/ANTHROPIC* names and production names, plus the task variables."""
    env = {k: v for k, v in base.items() if not PROD_ENV.search(k)
           and (k == "CLAUDE_CONFIG_DIR" or not k.upper().startswith(("CLAUDE", "ANTHROPIC")))}
    env.update(AI_ROLE="task", AI_SESSION=lock, MILESTONE_RUN=title)
    return env


def billing(run, env):
    """None when `claude auth status` shows a first-party claude.ai subscription login, else the reason (fail closed)."""
    code, out = run(["claude", "auth", "status"], env=env)
    if code != 0:
        return f"billing check: claude auth status exited {code}"
    try:
        s = json.loads(out)
    except ValueError:
        return "billing check: claude auth status output is not JSON"
    if not isinstance(s, dict):
        return "billing check: claude auth status output is not a JSON object"
    sub = s.get("subscriptionType")
    checks = [("loggedIn", s.get("loggedIn") is True), ("authMethod", s.get("authMethod") == "claude.ai"),
              ("apiProvider", s.get("apiProvider") == "firstParty"),
              ("subscriptionType", isinstance(sub, str) and sub.strip().lower() in PLANS), ("apiKeySource", s.get("apiKeySource") is None)]
    bad = next((name for name, ok in checks if not ok), None)
    if bad:
        return f"billing check failed on {bad}"
    print(f"milestone-loop: billing ok: authMethod {s['authMethod']}, subscriptionType {sub}")  # never email, org or paths
    return None


def lock_script():
    return next((p for p in (".ai/tmp/session.sh", "scripts/session.sh") if os.path.exists(p)), None)


def claim(run, lock):
    """None when the folder lock is ours (claimed or refreshed), else the reason."""
    script = lock_script()
    if not script:
        return "no session.sh in .ai/tmp/ or scripts/ to claim the folder lock"
    code, out = run(["bash", script, "claim", lock])
    if code == 3:
        return f"folder lock busy: {out.strip()}"
    return None if code == 0 else f"folder lock claim exited {code}"


def release(run, lock):
    script = lock_script()
    if script:
        run(["bash", script, "release", lock])


def tracked(run, sid, argv, env):
    """Every `claude -p` child runs through here: its ID is listed in LIVE before the launch and until the call returns."""
    os.makedirs(os.path.dirname(LIVE), exist_ok=True)
    save_live([*live_ids(), sid])
    # no finally: an interrupted call leaves the ID listed, because the child may outlive us
    result = run([*argv, "--session-id", sid], env=env)
    save_live([s for s in live_ids() if s != sid])
    return result


def probe(run, env):
    """None when the deny list stopped the probe command, else the reason."""
    code, out = tracked(run, str(uuid.uuid4()), ["claude", "-p", PROBE, *flags("haiku")], env)
    try:
        denials = json.loads(out).get("permission_denials") or []
    except (ValueError, AttributeError):
        return "deny probe output is not a JSON object"
    if code != 0 or "gh release delete aiw-102-no-such-tag" not in json.dumps(denials):
        return "deny probe: the deny list did not stop the probe command"
    return None


def register(run, sid, env):
    """Register a finished session in Claude Desktop; the result is only logged, never retried."""
    try:
        code, _ = run(["claude", "--desktop", "--resume", sid], env=env, timeout=120, console=True)
    except subprocess.TimeoutExpired:
        return "desktop failed timeout"
    except OSError:
        return "desktop failed start"
    return "desktop ok" if code == 0 else f"desktop failed {code}"


def log_tail(run, sid, data, env):
    """' session <id> desktop ...' for the Run log. A session whose ID may not exist on disk is not registered now; it is logged as failed."""
    known = isinstance(data, dict) and data.get("session_id") == sid
    return f" session {sid}" + (f" {register(run, sid, env)}" if known else " desktop failed identity")


def detach(argv, env, popen=subprocess.Popen, nt=os.name == "nt"):
    """Start argv in the background with output to LOG; returns the PID."""
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as out:
        kw = dict(stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env)
        if not nt:
            return popen(argv, start_new_session=True, **kw).pid
        base = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
        try:
            return popen(argv, creationflags=base | 0x01000000, **kw).pid  # + CREATE_BREAKAWAY_FROM_JOB
        except OSError as e:
            out.write(f"milestone-loop: breakaway from job refused ({e}); started without it\n")
            out.flush()
            return popen(argv, creationflags=base, **kw).pid


def session(run, prompt, name, env, sid=None):
    """One fresh session: (claude JSON or None if malformed, tokens, cost in USD, session ID, ok).
    ok needs exit 0, no is_error and the JSON session_id equal to the one passed in."""
    sid = sid or str(uuid.uuid4())
    code, out = tracked(run, sid, ["claude", "-p", prompt, *flags("sonnet"), "--name", name], env)
    try:
        data = json.loads(out)
        usage = data.get("usage") or {}
        tokens = sum(v for k, v in usage.items() if k.endswith("tokens") and isinstance(v, int))
        cost = float(data.get("total_cost_usd") or 0)
    except (ValueError, AttributeError, TypeError):
        return None, 0, 0.0, sid, False
    return data, tokens, cost, sid, code == 0 and not data.get("is_error") and data.get("session_id") == sid


def pend(run, repo, ms, what):
    """Log a session as unregistered BEFORE it starts, so a crash cannot lose it. Returns (ID, line to drop later)."""
    sid = str(uuid.uuid4())
    line = f"- {now()} session {sid} desktop failed pending for {what}"
    add_lines(run, repo, ms, "Run log", [line])
    return sid, line


def unregistered(tail):
    """Why the run must stop when the Run log tail says Desktop registration failed, else None."""
    return f"Desktop registration failed:{tail}" if " desktop failed " in tail else None


def alive(run, sid):
    """True while a process started with this session ID exists, or when that cannot be checked."""
    # shortcut: sees the claude process only, not tools it left behind
    if os.name == "nt":
        code, out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                         "if (Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and "
                         f"$_.CommandLine -match '--session-id {sid}' }}) {{ 'ALIVE' }} else {{ 'GONE' }}"])
        return code != 0 or out.strip() != "GONE"
    code, out = run(["ps", "-eww", "-o", "args="])
    return code != 0 or f"--session-id {sid}" in out


def other_runner(run):
    """PID of another runner still working in this folder (per RUNNER), else None. Unknown counts as running."""
    try:
        pid = int(Path(RUNNER).read_text(encoding="utf-8").split()[0])
    except (FileNotFoundError, ValueError, IndexError):
        return None
    if pid in (os.getpid(), os.getppid()):  # this runner, or the launcher that started it
        return None
    if os.name == "nt":
        code, out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                         f"if (Get-CimInstance Win32_Process -Filter 'ProcessId={pid}' | Where-Object "
                         "{ $_.CommandLine -match 'milestone-loop' }) { 'ALIVE' } else { 'GONE' }"])
        return pid if code != 0 or out.strip() != "GONE" else None
    code, out = run(["ps", "-eww", "-o", "pid=,args="])
    mine = any(ln.split(None, 1)[:1] == [str(pid)] and "milestone-loop" in ln for ln in out.splitlines())
    return pid if code != 0 or mine else None


def live_ids():
    try:
        return Path(LIVE).read_text(encoding="utf-8").split()
    except FileNotFoundError:
        return []


def save_live(ids):
    Path(LIVE).write_text("".join(f"{i}\n" for i in ids), encoding="utf-8")


def survivors(run):
    """Listed sessions of any Milestone that may still be running; ended ones are pruned."""
    ids = live_ids()
    left = [sid for sid in ids if alive(run, sid)]
    if left != ids:
        save_live(left)
    return left


def unregistered_ids(run, repo, ms):
    """Session IDs whose latest Run log registration status is failed (pending counts as failed)."""
    desc = json.loads(api(run, f"repos/{repo}/milestones/{ms}")).get("description") or ""
    found = (re.search(r" session (\S+) desktop (ok|failed)\b", ln) for ln in run_log(desc))
    return [sid for sid, word in dict(m.groups() for m in found if m).items() if word == "failed"]


def reregister(run, repo, ms, env):
    """Retry every registration the Run log still shows as failed (no model call). None, or why the run must not go on."""
    for sid in unregistered_ids(run, repo, ms):
        if alive(run, sid):
            return f"session {sid} may still be running; wait for it to end or stop it, then rerun"
        word = register(run, sid, env)
        add_lines(run, repo, ms, "Run log", [f"- {now()} retry session {sid} {word}"])
        if word != "desktop ok":
            return f"Desktop registration still failing for session {sid} ({word})"
    return None


def update(run):
    code, out = run(["git", "pull", "--ff-only", "-q"])
    return None if code == 0 else f"git pull --ff-only failed: {out.strip()[-200:]}"
