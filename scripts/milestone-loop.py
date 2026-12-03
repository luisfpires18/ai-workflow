#!/usr/bin/env python3
"""Work through a GitHub Milestone's tasks, one unattended Claude session at a time.

Usage (from the repository root, on the integration branch, clean tree):
  python scripts/milestone-loop.py "<M<n>|milestone title>" --accept-unverified-boundary [--detach]
  python scripts/milestone-loop.py "<M<n>|milestone title>" --dry-run
  python scripts/milestone-loop.py --test

Picks the first open, non-stuck task in `## Tasks` whose dependencies are closed, continues via the
`review.sh` provider fallback chain (`Codex -> Gemini -> Claude`) at >=97% Codex weekly usage
(unless `MILESTONE_STRICT_CODEX=1` is set to pause), checks billing and claims the folder lock (AI_SESSION),
runs one fresh `claude -p` session (own --session-id and --name), registers it in Claude Desktop, then logs
to `## Run log`: merged -> done, new commits -> handoff, 2 runs without progress -> stuck.
--accept-unverified-boundary: owner only; without it a real run refuses (owner-only boundary NOT VERIFIED).
--detach: preflight here, then continue in the background (log .ai/tmp/milestone-loop.log). --dry-run changes nothing.
When every task is closed, a close-out session verifies the milestone and may add fix tasks (max 3 close-outs).
Exit 0 when done or paused, 2 when it refuses to run or stops on a failure.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from milestone_launch import (BOUNDARY, GATE, LOG, PROD_ENV, billing, child_env, claim, detach, flags,  # noqa: E402,F401
                              log_tail, probe, release)

PAUSE_AT = 97
REVIEW = ".ai/tmp/review.sh"
LOG_LINE = re.compile(r"^- \S+ #(\d+) (done|handoff|stuck|paused)\b")
TASK_LINE = re.compile(r"^\d+\.\s+#(\d+)\s+(.*?)\s*\(depends on:\s*(.*?)\)\s*$")
LOCK = "The folder lock is already held for you as `$AI_SESSION`. Use that ID. Do not claim a new one and do not release it."
PROMPT = ("Continue #{n} from its latest handoff comment (or start it if none) per WORKFLOW.md, REVIEW.md, and OWNER.md. "
          "Pass explicit `model` on every Agent call per WORKFLOW.md (`fable` else `opus` for plan/revision/consolidation/final cap review). "
          "End with the PR merged after Codex ACCEPTED, or a handoff comment on #{n} (Done / Left / Next). " + LOCK)
CLOSEOUT = ("All tasks in Milestone {t!r} are closed. Run close-out (WORKFLOW.md): full check and .ai/PROJECT.md Milestone checks. "
            "Open a template fix Issue in this Milestone and add it to ## Tasks for each defect (do not fix here); if clean, append ## Run summary. "
            + LOCK + " Finish with one line: `CLOSEOUT: CLEAN` or `CLOSEOUT: DEFECTS`.")
CLOSEOUTS = 3  # close-out rounds per run, so a defect that keeps coming back cannot loop forever


def sh(cmd, env=None, timeout=None, console=False):
    exe = shutil.which(cmd[0]) or cmd[0]  # Windows: finds claude.cmd / gh.exe
    if console:  # Desktop registration: own console (Windows), no pipes for Desktop to inherit
        flag = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        res = subprocess.run([exe, *cmd[1:]], env=env, timeout=timeout, creationflags=flag,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res.returncode, ""
    res = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return res.returncode, res.stdout if res.returncode == 0 else res.stdout + res.stderr


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def api(run, *args):
    code, out = run(["gh", "api", *args])
    if code != 0:
        raise SystemExit(f"milestone-loop: gh api {' '.join(args[:3])} failed: {out.strip()}")
    return out


def heading(name):
    return re.compile(rf"^## {re.escape(name)}[ \t]*\n(.*?)(?=^## |\Z)", re.M | re.S)


def section(desc, name):
    m = heading(name).search(desc)
    return m.group(1) if m else None


def set_section(desc, name, body):
    """desc with `## name` holding body; every other section stays as it was."""
    block = f"## {name}\n{body.strip()}\n"
    pat = heading(name)
    if pat.search(desc):
        return pat.sub(lambda _: block + "\n", desc, count=1).rstrip() + "\n"
    return desc.rstrip() + "\n\n" + block


def parse_tasks(desc):
    """[(issue, title, [dependency issues])] in run order."""
    tasks = []
    for line in (section(desc, "Tasks") or "").splitlines():
        m = TASK_LINE.match(line.strip())
        if m:
            tasks.append((int(m[1]), m[2], [int(d) for d in re.findall(r"#(\d+)", m[3])]))
    return tasks


def run_log(desc):
    return [ln for ln in (section(desc, "Run log") or "").splitlines() if ln.startswith("- ")]


def stuck_issues(desc):
    return {int(m[1]) for m in map(LOG_LINE.match, run_log(desc)) if m and m[2] == "stuck"}


def pick(tasks, state, stuck):
    """First open, non-stuck task whose dependencies are all closed; state(n) is 'open' or 'closed'."""
    for n, title, deps in tasks:
        if n not in stuck and state(n) == "open" and all(state(d) == "closed" for d in deps):
            return n, title
    return None


def add_lines(run, repo, ms, name, lines):
    """Append lines to a section of the Milestone description, re-read just before writing."""
    desc = json.loads(api(run, f"repos/{repo}/milestones/{ms}")).get("description") or ""
    old = [ln for ln in (section(desc, name) or "").splitlines() if ln.strip()]
    api(run, "-X", "PATCH", f"repos/{repo}/milestones/{ms}", "-f",
        "description=" + set_section(desc, name, "\n".join(old + lines)))


def codex_usage(run):
    """(weekly percent, reset time) or (None, None) when unknown."""
    if not os.path.exists(REVIEW):
        return None, None
    _, out = run(["bash", REVIEW, "--usage"])
    pct, reset = re.search(r"week (\d+)%", out), re.search(r"CODEX WEEK RESETS: (\S+)", out)
    return (int(pct[1]) if pct else None), (reset[1] if reset else "unknown")


def find_pr(run, repo, n):
    """Newest PR that names #n in its title or body, or None."""
    code, out = run(["gh", "pr", "list", "--repo", repo, "--state", "all", "--search", f"{n} in:title,body",
                     "--json", "number,state,headRefOid,title,body"])
    try:
        prs = json.loads(out) if code == 0 else []
    except ValueError:
        prs = []
    return next((p for p in prs if re.search(rf"#{n}\b", f"{p.get('title')} {p.get('body')}")), None)


def session(run, prompt, name, env):
    """One fresh session: (claude JSON or None if malformed, tokens, cost in USD, session ID, ok).
    ok needs exit 0, no is_error and the JSON session_id equal to the one passed in."""
    sid = str(uuid.uuid4())
    code, out = run(["claude", "-p", prompt, *flags("sonnet"), "--session-id", sid, "--name", name], env=env)
    try:
        data = json.loads(out)
        usage = data.get("usage") or {}
        tokens = sum(v for k, v in usage.items() if k.endswith("tokens") and isinstance(v, int))
        cost = float(data.get("total_cost_usd") or 0)
    except (ValueError, AttributeError, TypeError):
        return None, 0, 0.0, sid, False
    return data, tokens, cost, sid, code == 0 and not data.get("is_error") and data.get("session_id") == sid


def unsafe(run):
    """Why the loop must not run here, or None."""
    try:
        m = re.search(r"^Integration branch: `([^`]+)`", open(".ai/PROJECT.md", encoding="utf-8").read(), re.M)
    except OSError:
        m = None
    if not m:
        return "no integration branch in .ai/PROJECT.md (run from the repository root)"
    base = m[1]
    branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"])[1].strip()
    if branch != base:
        return f"current branch is {branch!r}, not the integration branch {base!r}"
    code, dirty = run(["git", "status", "--porcelain"])
    if code != 0 or dirty.strip():
        return "the working tree is not clean"
    return None


def loop(title, dry=False, run=sh, accept=False, launch=None):
    why = unsafe(run)
    if why:
        print(f"milestone-loop: refusing to run: {why}")
        return 2
    repo = run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"])[1].strip()
    hits = [m for m in json.loads(api(run, f"repos/{repo}/milestones?state=all&per_page=100"))
            if m["title"] == title or m["title"].startswith(title + ":")]
    if len(hits) != 1:
        print(f"milestone-loop: {len(hits)} Milestones match {title!r} in {repo}; need exactly one")
        return 2
    ms, title = hits[0]["number"], hits[0]["title"]
    lock = os.environ.get("AI_SESSION") or datetime.now(timezone.utc).strftime("milestone-%Y%m%d-%H%M%S")
    env = child_env(os.environ, title, lock)
    if not dry and not accept:
        print(f"milestone-loop: refusing to run: {GATE}")
        return 2
    why = billing(run, env) or (None if dry else claim(run, lock))
    if why:
        print(f"milestone-loop: refusing to run: {why}")
        return 2
    if launch:
        return launch(lock)  # the background copy claims the same ID again and releases it at the end
    try:
        return work(run, repo, ms, title, dry, env, lock)
    finally:
        if not dry:
            release(run, lock)


def work(run, repo, ms, title, dry, env, lock):
    if not dry:
        why = probe(run, env)
        if why:
            print(f"milestone-loop: refusing to run: {why}")
            return 2
        add_lines(run, repo, ms, "Run log", [f"- {now()} {BOUNDARY}"])
    heads, misses, kinds = {}, Counter(), Counter()
    tokens_total, cost_total, closeouts, seen, ran, clean = 0, 0.0, 0, 0, 0, False

    def ready():  # before every session: a login change or a lost folder stops the run
        return billing(run, env) or claim(run, lock)

    while True:
        desc = json.loads(api(run, f"repos/{repo}/milestones/{ms}")).get("description") or ""
        states = {}

        def state(n):
            if n not in states:
                states[n] = api(run, f"repos/{repo}/issues/{n}", "--jq", ".state").strip()
            return states[n]

        task = pick(parse_tasks(desc), state, stuck_issues(desc))
        if not task:
            stop, tasks = "no startable task left", parse_tasks(desc)
            if closeouts and len(tasks) == seen:
                stop = "milestone verified: close-out added no fix task" if clean else "stopped: close-out failed"
                break
            if dry:
                print(f"milestone-loop: {stop}")
                return 0
            if closeouts >= CLOSEOUTS or any(state(n) == "open" for n, _, _ in tasks):
                break  # open tasks left means blocked or stuck: the owner decides
            why = ready()
            if why:
                stop = f"stopped: {why}"
                break
            seen, closeouts = len(tasks), closeouts + 1
            data, tokens, cost, sid, ok = session(run, CLOSEOUT.format(t=title), f"{title} close-out {closeouts}", env)
            tokens_total, cost_total = tokens_total + tokens, cost_total + cost
            clean = ok and "CLOSEOUT: CLEAN" in str(data.get("result"))
            word = "" if ok else " failed"
            add_lines(run, repo, ms, "Run log", [f"- {now()} close-out {closeouts}{word} ({tokens} tok)" + log_tail(run, sid, data, env)])
            print(f"milestone-loop: close-out {closeouts}{word}")
            if not ok:
                stop = "stopped: close-out failed"
                break
            continue
        n = task[0]
        pct, reset = codex_usage(run)
        if pct is not None and pct >= PAUSE_AT:
            if os.environ.get("MILESTONE_STRICT_CODEX") == "1":
                if not dry:
                    add_lines(run, repo, ms, "Run log", [f"- {now()} #{n} paused Codex week {pct}%, resets {reset} (0 tok)"])
                print(f"milestone-loop: paused, Codex weekly usage {pct}%, resets {reset}")
                return 0
            print(f"milestone-loop: Codex week {pct}% >= {PAUSE_AT}%; continuing via review fallback chain (Gemini -> Claude)")
        if dry:
            print(f"milestone-loop: next task #{n} {task[1]}\nPROMPT: {PROMPT.format(n=n)}")
            return 0
        run(["git", "pull", "--ff-only", "-q"])
        pr = find_pr(run, repo, n)
        heads.setdefault(n, (pr or {}).get("headRefOid"))
        data, tokens, ok, tail = None, 0, False, ""
        if not (pr and pr.get("state") == "MERGED"):  # already merged (e.g. after a crash): close it, run nothing
            why = ready()
            if why:
                stop = f"stopped: {why}"
                break
            print(f"milestone-loop: session for #{n} {task[1]}")
            data, tokens, cost, sid, ok = session(run, PROMPT.format(n=n), f"{title} #{n} {task[1]}", env)
            tokens_total, cost_total, ran = tokens_total + tokens, cost_total + cost, ran + 1
            tail = log_tail(run, sid, data, env)
            pr = find_pr(run, repo, n)
        head = (pr or {}).get("headRefOid")
        merged = bool(pr and pr.get("state") == "MERGED")
        if merged:
            run(["gh", "issue", "close", str(n), "--repo", repo])
            kind, note, misses[n] = "done", f"PR #{pr['number']} merged", 0
        elif ok and head and head != heads[n]:
            kind, note, misses[n], heads[n] = "handoff", f"PR #{pr['number']} at {head[:7]}", 0, head
        else:
            misses[n] += 1
            why = "claude output was not valid JSON" if data is None else "no new commits" if ok else "claude session failed"
            if misses[n] >= 2:
                kind, note = "stuck", f"{why}, 2 sessions in a row without progress"
                run(["gh", "issue", "comment", str(n), "--repo", repo, "--body",
                     f"milestone-loop marked this task stuck: {note}. A person needs to look at it."])
            else:
                kind, note = "handoff", f"{why} (1 of 2 before stuck)"
        add_lines(run, repo, ms, "Run log", [f"- {now()} #{n} {kind} {note} ({tokens} tok){tail}"])
        kinds[kind] += 1
        print(f"milestone-loop: #{n} {kind}: {note}")
        if merged and api(run, f"repos/{repo}/issues/{n}", "--jq", ".state").strip() != "closed":
            stop = f"stopped: could not close #{n}"
            break
        why = unsafe(run)
        if why:
            stop = f"stopped: {why}"
            break
    add_lines(run, repo, ms, "Run summary", [
        f"- {now()} {ran} sessions: {kinds['done']} done, {kinds['handoff']} handoff, {kinds['stuck']} stuck; "
        f"{tokens_total} tok, ${cost_total:.2f}; {stop}"])
    print(f"milestone-loop: {stop}")
    return 2 if stop.startswith("stopped") else 0


def main(argv):
    if argv == ["--test"]:
        from milestone_loop_test import self_test  # kept in its own file so each stays under 300 lines
        return self_test()
    opts = {"--dry-run", "--detach", "--accept-unverified-boundary"}
    titles = [a for a in argv if a not in opts]
    if len(titles) != 1 or titles[0].startswith("-") or {"--dry-run", "--detach"} <= set(argv):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    launch = None
    if "--detach" in argv:
        me = [sys.executable, "-u", os.path.abspath(__file__), *[a for a in argv if a != "--detach"]]

        def launch(lock):
            pid = detach(me, {**os.environ, "AI_SESSION": lock})
            print(f"milestone-loop: runner started in the background, PID {pid}, log {LOG}. "
                  "This session no longer owns the folder: stop or work read-only.")
            return 0
    return loop(titles[0], "--dry-run" in argv, accept="--accept-unverified-boundary" in argv, launch=launch)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
