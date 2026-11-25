"""`job queue`: what /factory run should do with each labeled issue.

Upstream's queue, with two additions:
- Order: Issues in a GitHub Milestone run in the order of its description's
  "## Tasks" list (templates/MILESTONE.md), milestones by their M<n> title;
  Issues without a Milestone follow, by issue number.
- Hold: a new Issue whose `**Dependency:**` names a still-open Issue waits,
  and no new job starts while Codex is paused (codex_usage.pause_reason).
"""

import re

from codex_usage import pause_reason
from factory_advance import advance
from factory_lib import (CONCURRENCY, CONFIG, LABELS, TERMINAL, WAITING, all_jobs, fetch_issue, gh_json,
                         pr_state, replied_since_question, running, save, sync)

LAST = 10**6


def tasks_order(description):
    """Issue numbers in a milestone description's "## Tasks" list, in run order."""
    m = re.search(r"^## Tasks\s*\n(.*?)(?=^## |\Z)", description or "", re.M | re.S)
    return [int(n) for n in re.findall(r"^\s*\d+\.\s+#(\d+)", m.group(1), re.M)] if m else []


def queue_key(issue, milestones):
    """Sort key: milestone (by M<n> title), then its Tasks order, then issue number."""
    m = issue.get("milestone")
    if not m:
        return (1, 0, 0, issue["number"])
    title = re.match(r"M(\d+)\b", m.get("title") or "")
    rank = int(title.group(1)) if title else LAST + (m.get("number") or 0)
    order = tasks_order(milestones.get(m.get("number"), ""))
    idx = order.index(issue["number"]) if issue["number"] in order else LAST
    return (0, rank, idx, issue["number"])


def blocked_by(body, open_numbers):
    """Open issues named on the `**Dependency:**` line."""
    dep = re.search(r"^\*\*Dependency:\*\*(.*)$", body or "", re.M)
    return [int(n) for n in re.findall(r"#(\d+)", dep.group(1))] if dep else []


def milestone_descriptions():
    rows = gh_json("api", "repos/{owner}/{repo}/milestones?state=all&per_page=100")
    return {m["number"]: m.get("description") or "" for m in rows}


def cmd_queue():
    """Rows in the order to start them. `resume` and `new` rows fit in the
    concurrency slots; the rest show as `hold` until a running job finishes."""
    jobs = {j["issue"]: j for j in all_jobs()}
    # A job is done once its PR is merged on GitHub, which also closes the issue.
    for j in jobs.values():
        if j["stage"] not in TERMINAL and j["pr"] and pr_state(j) == "MERGED":
            save(advance(sync(j), "merged"))
    issues = gh_json("issue", "list", "--label", LABELS["queue"], "--state", "open",
                     "--limit", "200", "--json", "number,title,body,milestone")
    open_numbers = {i["number"] for i in issues}
    milestones = milestone_descriptions() if any(i.get("milestone") for i in issues) else {}
    paused = pause_reason(CONFIG)
    running_rows, replied_rows, new_rows, other_rows = [], [], [], []
    for issue in sorted(issues, key=lambda i: queue_key(i, milestones)):
        n = issue["number"]
        j = jobs.get(n)
        if not j:
            deps = [d for d in blocked_by(issue["body"], open_numbers) if d in open_numbers and d != n]
            if deps:
                other_rows.append(("hold", n, "-", "-", "waits for " + ", ".join(f"#{d}" for d in deps)))
            elif paused:
                other_rows.append(("hold", n, "-", "-", paused))
            else:
                new_rows.append(("new", n, "-", "-", issue["title"]))
        elif j["stage"] == "needs-info":
            if replied_since_question(fetch_issue(n)):
                replied_rows.append(("resume", n, j["id"], j["stage"], "author replied"))
            else:
                other_rows.append(("wait", n, j["id"], j["stage"], "waiting for the author"))
        elif j["stage"] == "needs-human":
            other_rows.append(("wait", n, j["id"], j["stage"], f"merge PR #{j['pr']}, or give feedback"
                               if j["pr"] else "give feedback"))
        elif j["stage"] == "rejected":
            other_rows.append(("skip", n, j["id"], j["stage"], f"rejected; delete factory/jobs/{j['id']} to retry"))
        elif j["stage"] == "merged":
            other_rows.append(("skip", n, j["id"], j["stage"], "merged"))
        else:
            running_rows.append(("resume", n, j["id"], j["stage"], f"round {j['round']}"))
    for n, j in sorted(jobs.items()):
        if n not in open_numbers and j["stage"] not in TERMINAL | WAITING:
            other_rows.append(("skip", n, j["id"], j["stage"], f"issue is closed or no longer labeled {LABELS['queue']}"))
    # Jobs already in a running stage hold a slot whether or not an agent is on them.
    slots = CONCURRENCY - len(running(jobs.values()))
    rows = list(running_rows)
    for row in replied_rows + new_rows:
        if slots > 0:
            rows.append(row)
            slots -= 1
        else:
            rows.append(("hold",) + row[1:4] + (f"concurrency {CONCURRENCY} reached",))
    for row in rows + other_rows:
        print("\t".join(str(c) for c in row))


def self_test():
    desc = "## Outcome\nx\n\n## Tasks\nRun in this order.\n1. #12 [A-001] a (depends on: None)\n1. #9 [A-002] b (depends on: #12)\n\n## Open questions\n- None\n"
    assert tasks_order(desc) == [12, 9]
    assert tasks_order("no list") == []
    ms = {5: desc}
    issues = [{"number": 3}, {"number": 9, "milestone": {"number": 5, "title": "M2: B"}},
              {"number": 12, "milestone": {"number": 5, "title": "M2: B"}},
              {"number": 20, "milestone": {"number": 4, "title": "M1: A"}},
              {"number": 1, "milestone": {"number": 5, "title": "M2: B"}}]
    assert [i["number"] for i in sorted(issues, key=lambda i: queue_key(i, ms))] == [20, 12, 9, 1, 3]
    assert blocked_by("**Dependency:** #4, #7\n", {4}) == [4, 7]
    assert blocked_by("**Dependency:** None\n", set()) == []
    assert blocked_by("no line", set()) == []
