"""GitHub and Milestone-description helpers for scripts/milestone-loop.py: API calls, `## ` sections,
task list, run log, PR lookup. Kept apart so the runner stays under 300 lines.
"""

import json
import re
from datetime import datetime, timezone

LOG_LINE = re.compile(r"^- \S+ #(\d+) (done|handoff|stuck|paused)\b")
TASK_LINE = re.compile(r"^\d+\.\s+#(\d+)\s+(.*?)\s*\(depends on:\s*(.*?)\)\s*$")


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


def add_lines(run, repo, ms, name, lines, drop=None):
    """Append lines to a section of the Milestone description (removing line `drop`), re-read just before writing."""
    desc = json.loads(api(run, f"repos/{repo}/milestones/{ms}")).get("description") or ""
    old = [ln for ln in (section(desc, name) or "").splitlines() if ln.strip() and ln != drop]
    api(run, "-X", "PATCH", f"repos/{repo}/milestones/{ms}", "-f",
        "description=" + set_section(desc, name, "\n".join(old + lines)))


class PRLookupFailed(Exception):
    pass


def known_pr(p):
    return (isinstance(p, dict) and type(p.get("number")) is int and p.get("state") in ("OPEN", "CLOSED", "MERGED")
            and all(isinstance(p.get(k), str) for k in ("headRefOid", "title", "body")) and p["headRefOid"] != "")


def find_pr(run, repo, n):
    """Newest PR whose body has the template line `Issue: #n`, or None. Raises PRLookupFailed when that is unknown.
    A mere mention of #n elsewhere does not link a PR to the task (the template forbids closing keywords)."""
    code, out = run(["gh", "pr", "list", "--repo", repo, "--state", "all", "--search", f"{n} in:title,body",
                     "--limit", "100", "--json", "number,state,headRefOid,title,body"])
    try:
        prs = json.loads(out) if code == 0 else None
    except ValueError:
        prs = None
    if not isinstance(prs, list) or not all(map(known_pr, prs)):
        raise PRLookupFailed(n)
    return next((p for p in prs if re.search(rf"^[ \t]*Issue:[ \t]*#{n}\b", p["body"], re.M | re.I)), None)
