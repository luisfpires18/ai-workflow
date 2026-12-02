#!/usr/bin/env python3
"""Work through a GitHub Milestone's tasks, one unattended Claude session at a time.

Usage (from the repository root, on the integration branch, clean tree):
  python scripts/milestone-loop.py "<milestone title>" [--dry-run]
  python scripts/milestone-loop.py --test

Picks the first open, non-stuck task in `## Tasks` whose dependencies are closed, continues via the
`review.sh` provider fallback chain (`Codex -> Gemini -> Claude`) at >=97% Codex weekly usage
(unless `MILESTONE_STRICT_CODEX=1` is set to pause), runs one `claude -p` session (AI_ROLE=task),
then logs to `## Run log`: merged -> done, new commits -> handoff, 2 runs without progress -> stuck.
--dry-run prints the next task and prompt and changes nothing.
When every task is closed, one close-out session verifies the milestone and may add fix tasks,
which the loop then runs (at most 3 close-outs per run).
Exit 0 when done or paused, 2 when it refuses to run.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone

PAUSE_AT = 97
REVIEW = ".ai/tmp/review.sh"
LOG_LINE = re.compile(r"^- \S+ #(\d+) (done|handoff|stuck|paused)\b")
TASK_LINE = re.compile(r"^\d+\.\s+#(\d+)\s+(.*?)\s*\(depends on:\s*(.*?)\)\s*$")
# shortcut: drops env vars by name only (PROD, PRODUCTION, LIVE); upgrade to an allowlist if a repo keeps other secrets in env.
PROD_ENV = re.compile(r"PROD|LIVE", re.I)
PROMPT = ("Continue #{n} from its latest handoff comment (or start it if none) per WORKFLOW.md, REVIEW.md, and OWNER.md. "
          "Pass explicit `model` on every Agent call per WORKFLOW.md (`fable` else `opus` for plan/revision/consolidation/final cap review). "
          "End with the PR merged after Codex ACCEPTED, or a handoff comment on #{n} (Done / Left / Next).")
CLOSEOUT = ("All tasks in Milestone {t!r} are closed. Run close-out (WORKFLOW.md): full check and .ai/PROJECT.md Milestone checks. "
            "Open a template fix Issue in this Milestone and add it to ## Tasks for each defect (do not fix here); if clean, append ## Run summary.")
CLOSEOUTS = 3  # close-out rounds per run, so a defect that keeps coming back cannot loop forever


def sh(cmd, env=None):
    exe = shutil.which(cmd[0]) or cmd[0]  # Windows: finds claude.cmd / gh.exe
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


def session(run, prompt):
    """(claude JSON or None if malformed, tokens, cost in USD)."""
    env = {k: v for k, v in os.environ.items() if not PROD_ENV.search(k)}
    env["AI_ROLE"] = "task"
    _, out = run(["claude", "-p", prompt, "--model", "sonnet", "--permission-mode", "bypassPermissions",
                  "--output-format", "json"], env=env)
    try:
        data = json.loads(out)
        usage = data.get("usage") or {}
        tokens = sum(v for k, v in usage.items() if k.endswith("tokens") and isinstance(v, int))
        return data, tokens, float(data.get("total_cost_usd") or 0)
    except (ValueError, AttributeError, TypeError):
        return None, 0, 0.0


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


def loop(title, dry=False, run=sh):
    why = unsafe(run)
    if why:
        print(f"milestone-loop: refusing to run: {why}")
        return 2
    repo = run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"])[1].strip()
    ms = next((m for m in json.loads(api(run, f"repos/{repo}/milestones?state=all&per_page=100"))
               if m["title"] == title), None)
    if not ms:
        print(f"milestone-loop: no Milestone titled {title!r} in {repo}")
        return 2
    ms = ms["number"]
    heads, misses, kinds = {}, Counter(), Counter()
    tokens_total, cost_total, closeouts, seen = 0, 0.0, 0, 0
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
                stop = "milestone verified: close-out added no fix task"
                break
            if dry or closeouts >= CLOSEOUTS or any(state(n) == "open" for n, _, _ in tasks):
                break  # open tasks left means blocked or stuck: the owner decides
            seen = len(tasks)
            closeouts += 1
            _, tokens, cost = session(run, CLOSEOUT.format(t=title))
            tokens_total, cost_total = tokens_total + tokens, cost_total + cost
            add_lines(run, repo, ms, "Run log", [f"- {now()} close-out {closeouts} ({tokens} tok)"])
            print(f"milestone-loop: close-out {closeouts}")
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
        if n not in heads:
            heads[n] = (find_pr(run, repo, n) or {}).get("headRefOid")
        print(f"milestone-loop: session for #{n} {task[1]}")
        data, tokens, cost = session(run, PROMPT.format(n=n))
        tokens_total, cost_total = tokens_total + tokens, cost_total + cost
        pr = find_pr(run, repo, n)
        head = (pr or {}).get("headRefOid")
        if pr and pr.get("state") == "MERGED":
            run(["gh", "issue", "close", str(n), "--repo", repo])
            kind, note, misses[n] = "done", f"PR #{pr['number']} merged", 0
        elif data is not None and head and head != heads[n]:
            kind, note, misses[n], heads[n] = "handoff", f"PR #{pr['number']} at {head[:7]}", 0, head
        else:
            misses[n] += 1
            why = "claude output was not valid JSON" if data is None else "no new commits"
            if misses[n] >= 2:
                kind, note = "stuck", f"{why}, 2 sessions in a row without progress"
                run(["gh", "issue", "comment", str(n), "--repo", repo, "--body",
                     f"milestone-loop marked this task stuck: {note}. A person needs to look at it."])
            else:
                kind, note = "handoff", f"{why} (1 of 2 before stuck)"
        add_lines(run, repo, ms, "Run log", [f"- {now()} #{n} {kind} {note} ({tokens} tok)"])
        kinds[kind] += 1
        print(f"milestone-loop: #{n} {kind}: {note}")
        why = unsafe(run)
        if why:
            stop = f"stopped: {why}"
            break
    sessions = sum(kinds.values())
    add_lines(run, repo, ms, "Run summary", [
        f"- {now()} {sessions} sessions: {kinds['done']} done, {kinds['handoff']} handoff, {kinds['stuck']} stuck; "
        f"{tokens_total} tok, ${cost_total:.2f}; {stop}"])
    print(f"milestone-loop: {stop}")
    return 2 if stop.startswith("stopped") else 0


def main(argv):
    if argv == ["--test"]:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from milestone_loop_test import self_test  # kept in its own file so each stays under 300 lines
        return self_test()
    titles = [a for a in argv if a != "--dry-run"]
    if len(titles) != 1 or titles[0].startswith("-"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return loop(titles[0], "--dry-run" in argv)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
