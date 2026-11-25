#!/usr/bin/env python3
"""Turn a roadmap file (see ROADMAP.md) into GitHub Issues.

For each milestone block it creates (or reuses) a GitHub Milestone, creates one Issue per
task in it, then writes the milestone block and the task run order into the Milestone's
description. Milestones are never Issues. Task ids like T3 in "**Dependency:**" lines
become "#<issue>". Every task title must start with "[<PREFIX>-<NNN>]", e.g. "[RTS-001]".

Usage, from the project's repository root (gh targets that repo):
    python <ai-workflow>/scripts/roadmap.py roadmap.md            # dry run: prints what it would create
    python <ai-workflow>/scripts/roadmap.py roadmap.md --create   # creates everything with gh
    ... --create --label factory    # label the task Issues "factory" (the factory's queue) instead of "agent-ready"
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
            if not re.match(r"\[[A-Z][A-Z0-9-]*\d{3,}\] ", title):  # [RTS-001], [UNITY-RUNEFORGE201]
                sys.exit(f"{ident} title must start with '[<PREFIX>-<NNN>] ', e.g. '[RTS-001] ': {title}")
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


def milestone_tasks(m, numbers):
    lines = ["## Tasks", "Run in this order. A task starts only when its dependency is merged; closed Issues are done."]
    for t in m["tasks"]:
        deps = ", ".join(f"#{numbers[d]}" for d in t["deps"]) or "None"
        lines.append(f"1. #{numbers[t['id']]} {t['title']} (depends on: {deps})")
    return "\n".join(lines)


def milestone_description(m, numbers):
    # The milestone block may carry its own "## Tasks" placeholder; the generated list replaces it.
    body = re.sub(r"## Tasks\n.*?(?=\n## |\Z)", "", m["body"], flags=re.S).strip()
    return f"{body}\n\n{milestone_tasks(m, numbers)}\n"


def task_body(t, milestone, numbers):
    body = re.sub(r"^\*\*Milestone:\*\*.*$", f"**Milestone:** {milestone}", t["body"], flags=re.M)
    deps = ", ".join(f"#{numbers[d]}" for d in t["deps"]) or "None"
    return re.sub(r"^\*\*Dependency:\*\*.*$", f"**Dependency:** {deps}", body, flags=re.M)


def gh(*args, stdin=None):
    out = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"gh {' '.join(args[:3])} failed: {out.stderr.strip()}")
    return out.stdout.strip()


def ensure_milestone(title):
    """Returns the Milestone's number, creating it if needed."""
    existing = json.loads(gh("api", "repos/{owner}/{repo}/milestones?state=all&per_page=100"))
    found = next((m["number"] for m in existing if m["title"] == title), None)
    return found or json.loads(gh("api", "repos/{owner}/{repo}/milestones", "-f", f"title={title}"))["number"]


def ensure_label(name):
    gh("label", "create", name, "--force")


def new_issue(title, body, milestone, label):
    url = gh("issue", "create", "--title", title, "--body-file", "-", "--milestone", milestone, "--label", label, stdin=body)
    return int(url.rstrip("/").rsplit("/", 1)[1])


def main():
    args = sys.argv[1:]
    label = "agent-ready"
    if "--label" in args:
        i = args.index("--label")
        if i + 1 >= len(args):
            sys.exit(__doc__)
        label = args.pop(i + 1)
        args.pop(i)
    files = [a for a in args if a != "--create"]
    if len(files) != 1 or files[0].startswith("-"):
        sys.exit(__doc__)
    milestones = parse(open(files[0], encoding="utf-8").read())
    create = "--create" in args
    if create:
        ensure_label(label)
    numbers, fake = {}, iter(range(1, 10**6))
    for m in milestones:
        title = f"{m['id']}: {m['title']}"
        number = ensure_milestone(title) if create else None
        print(f"Milestone '{title}'")
        for t in m["tasks"]:
            numbers[t["id"]] = next(fake) if not create else None
            body = task_body(t, title, numbers)
            if create:
                numbers[t["id"]] = new_issue(t["title"], body, title, label)
            print(f"  {t['id']} -> #{numbers[t['id']]} {t['title']}")
        if create:
            gh("api", "-X", "PATCH", f"repos/{{owner}}/{{repo}}/milestones/{number}", "-f", f"description={milestone_description(m, numbers)}")
        else:
            print("  " + milestone_tasks(m, numbers).replace("\n", "\n  "))
    if not create:
        print("\nDry run only. Re-run with --create to make these on GitHub.")


if __name__ == "__main__":
    main()
