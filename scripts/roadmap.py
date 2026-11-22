#!/usr/bin/env python3
"""Turn a roadmap file (see ROADMAP.md) into GitHub Issues.

For each milestone block it creates (or reuses) a GitHub Milestone, a tracker Issue,
and one Issue per task, then fills the tracker's task list with the real numbers.
Task ids like T3 in "**Dependency:**" lines become "#<issue>".

Usage, from the project's repository root (gh targets that repo):
    python <ai-workflow>/scripts/roadmap.py roadmap.md            # dry run: prints what it would create
    python <ai-workflow>/scripts/roadmap.py roadmap.md --create   # creates everything with gh
"""
import json
import re
import subprocess
import sys

HEADER = re.compile(r"^=== (MILESTONE|TASK) (M\d+|T\d+): (.+)$", re.M)


def parse(text):
    """Return [{'id','title','body','tasks':[...]}] in file order."""
    parts = HEADER.split(text)
    milestones, current = [], None
    for i in range(1, len(parts), 4):
        kind, ident, title, body = parts[i], parts[i + 1], parts[i + 2].strip(), parts[i + 3].strip()
        if kind == "MILESTONE":
            current = {"id": ident, "title": title, "body": body, "tasks": []}
            milestones.append(current)
        elif current is None:
            sys.exit(f"{ident} comes before any MILESTONE block")
        else:
            dep = re.search(r"^\*\*Dependency:\*\*\s*(.*)$", body, re.M)
            deps = re.findall(r"\bT\d+\b", dep.group(1)) if dep else []
            current["tasks"].append({"id": ident, "title": title, "body": body, "deps": deps})
    ids = [t["id"] for m in milestones for t in m["tasks"]]
    if len(ids) != len(set(ids)):
        sys.exit("duplicate task ids")
    seen = set()
    for m in milestones:
        for t in m["tasks"]:
            missing = [d for d in t["deps"] if d not in seen]
            if missing:
                sys.exit(f"{t['id']} depends on {missing}, which must come earlier in the file")
            seen.add(t["id"])
    if not milestones:
        sys.exit("no '=== MILESTONE M<n>: <title>' block found")
    return milestones


def tracker_tasks(m, numbers):
    lines = ["## Tasks", "Run in this order. A task starts only when its dependency is merged."]
    for t in m["tasks"]:
        deps = ", ".join(f"#{numbers[d]}" for d in t["deps"]) or "None"
        lines.append(f"- [ ] #{numbers[t['id']]} {t['title']} (depends on: {deps})")
    return "\n".join(lines)


def tracker_body(m, numbers):
    # The milestone block may carry its own "## Tasks" placeholder; the generated list replaces it.
    body = re.sub(r"## Tasks\n.*?(?=\n## |\Z)", "", m["body"], flags=re.S).strip()
    return f"{body}\n\n{tracker_tasks(m, numbers)}\n"


def task_body(t, tracker, numbers):
    body = re.sub(r"^\*\*Tracker:\*\*.*$", f"**Tracker:** #{tracker}", t["body"], flags=re.M)
    deps = ", ".join(f"#{numbers[d]}" for d in t["deps"]) or "None"
    return re.sub(r"^\*\*Dependency:\*\*.*$", f"**Dependency:** {deps}", body, flags=re.M)


def gh(*args, stdin=None):
    out = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"gh {' '.join(args[:3])} failed: {out.stderr.strip()}")
    return out.stdout.strip()


def ensure_milestone(title):
    existing = json.loads(gh("api", "repos/{owner}/{repo}/milestones?state=all&per_page=100"))
    if not any(m["title"] == title for m in existing):
        gh("api", "repos/{owner}/{repo}/milestones", "-f", f"title={title}")


def ensure_label(name):
    gh("label", "create", name, "--force")


def new_issue(title, body, milestone, label):
    url = gh("issue", "create", "--title", title, "--body-file", "-", "--milestone", milestone, "--label", label, stdin=body)
    return int(url.rstrip("/").rsplit("/", 1)[1])


def main():
    files = [a for a in sys.argv[1:] if a != "--create"]
    if len(files) != 1 or files[0].startswith("-"):
        sys.exit(__doc__)
    milestones = parse(open(files[0], encoding="utf-8").read())
    create = "--create" in sys.argv
    if create:
        ensure_label("milestone")
        ensure_label("agent-ready")
    numbers, fake = {}, iter(range(1, 10**6))
    for m in milestones:
        title = f"{m['id']}: {m['title']}"
        if create:
            ensure_milestone(title)
            tracker = new_issue(title, "Filling in tasks...", title, "milestone")
        else:
            tracker = next(fake)
        print(f"Milestone '{title}': tracker #{tracker}")
        for t in m["tasks"]:
            numbers[t["id"]] = next(fake) if not create else None
            body = task_body(t, tracker, numbers)
            if create:
                numbers[t["id"]] = new_issue(t["title"], body, title, "agent-ready")
            print(f"  {t['id']} -> #{numbers[t['id']]} {t['title']}")
        if create:
            gh("issue", "edit", str(tracker), "--body-file", "-", stdin=tracker_body(m, numbers))
        else:
            print("  " + tracker_tasks(m, numbers).replace("\n", "\n  "))
    if not create:
        print("\nDry run only. Re-run with --create to make these on GitHub.")


if __name__ == "__main__":
    main()
