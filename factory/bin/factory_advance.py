"""Stage transitions for factory/bin/job (upstream `advance`, split out for size).

Every stage change checks the files that justify it and refuses anything else.
GitHub side effects of a transition (labels, comments, worktree) happen here.
"""

from pathlib import Path

from factory_lib import (BASE, CONFIG, LABELS, TERMINAL, TRANSITIONS, WAITING, comment, first_line,
                         gh, gh_json, git, header, job_dir, label, now, pr_state, require,
                         require_slot, reviewers, round_dir, run, section, write_issue_md)


def escalate(job, why):
    """Write decision.md for an escalation the approver didn't make."""
    (job_dir(job["id"]) / "decision.md").write_text(f"ESCALATE\n\n## Why\n{why}\n")


def check_reviews_done(job):
    rd = round_dir(job)
    missing = [r for r in reviewers(job) if not (rd / f"review-{r}.md").exists()]
    require(not missing, f"round {job['round']} is missing reviews from: {', '.join(missing)}")
    bad = [r for r, v in job["reviews"].items() if v not in {"PASS", "CHANGES"}]
    require(not bad, f"first line isn't a verdict in review-{bad[0]}.md" if bad else "")


def next_round(job):
    job["round"] += 1
    round_dir(job).mkdir(exist_ok=True)
    job["gate"] = None
    job["reviews"] = {}


def last_round_or_next(job, stage, why):
    last = job["round"] >= job["round_limit"]
    require(last == (stage == "needs-human"),
            f"round {job['round']} of {job['round_limit']}: go to {'needs-human' if last else 'build'}")
    if last:
        escalate(job, why)
    else:
        next_round(job)


def advance(job, stage):
    old = job["stage"]
    require(stage in TRANSITIONS.get(old, set()) or (stage == "merged" and old not in TERMINAL),
            f"{job['id']}: {old} → {stage} is not a legal transition")
    d = job_dir(job["id"])
    decision = header(d / "intake.md").get("DECISION") if (d / "intake.md").exists() else None
    intake_body = lambda: "\n".join((d / "intake.md").read_text().split("\n\n", 1)[1:]).strip()

    if stage == "merged":
        require(job["pr"] and pr_state(job) == "MERGED", "the PR isn't merged")
        if old == "needs-human":
            label("issue", job["issue"], remove=LABELS["needs_human"])

    elif stage == "rejected" and old in WAITING:
        require((d / "rejection.md").exists(), "use `job reject` to reject a waiting job")
        reason = (d / "rejection.md").read_text().split("\n", 1)[1].strip()
        comment("issue", job["issue"], f"### Factory: rejected\n\n{reason}")
        waiting = LABELS["needs_info"] if old == "needs-info" else LABELS["needs_human"]
        label("issue", job["issue"], remove=f"{LABELS['queue']},{waiting}")
        if job["pr"]:
            gh("pr", "close", str(job["pr"]))
            run(["git", "push", "origin", "--delete", job["branch"]], check=False)

    elif old == "intake":
        want = {"needs-info": "NEEDS-INFO", "rejected": "REJECT", "spec": "ACCEPT"}[stage]
        require(decision == want, f"intake.md says DECISION: {decision}, not {want}")
        title = f"### Factory intake: {decision}"
        if stage == "spec":
            require(first_line(d / "lint.md") == "LINT: PASS", "the issue hasn't passed factory/bin/issue-lint")
            require(job["agents"], "route the job first: factory/bin/route " + job["id"])
            i = job["intake"]
            title += f" (risk {i['risk']}, surfaces: {', '.join(i['surfaces']) or 'none'})"
        comment("issue", job["issue"], f"{title}\n\n{intake_body()}")
        if stage == "needs-info":
            label("issue", job["issue"], add=LABELS["needs_info"])
        elif stage == "rejected":
            label("issue", job["issue"], remove=LABELS["queue"])
        else:
            run(["git", "fetch", "origin", BASE])
            Path(job["worktree"]).parent.mkdir(parents=True, exist_ok=True)
            run(["git", "worktree", "add", "-b", job["branch"], job["worktree"], f"origin/{BASE}"])

    elif old == "needs-info":
        require_slot(job["id"])
        k = len(list(d.glob("intake-*.md"))) + 1
        (d / "intake.md").rename(d / f"intake-{k}.md")
        job["intake"] = None
        write_issue_md(job)
        label("issue", job["issue"], remove=LABELS["needs_info"])

    elif old == "spec":
        require((d / "spec.md").exists(), "spec.md doesn't exist")
        next_round(job)

    elif old == "build" and stage == "gate":
        status = first_line(d / "build.md")
        require(status == "STATUS: READY", f"build.md starts with {status!r}, not STATUS: READY")
        require(not git(job, "status", "--porcelain").stdout.strip(), "the worktree has uncommitted changes")
        require(int(git(job, "rev-list", "--count", f"origin/{BASE}..HEAD").stdout) > 0,
                f"{job['branch']} has no commits on top of origin/{BASE}")
        git(job, "fetch", "origin", job["branch"], check=False)
        head = git(job, "rev-parse", "HEAD").stdout.strip()
        res = git(job, "rev-parse", f"origin/{job['branch']}", check=False)
        remote = res.stdout.strip() if res.returncode == 0 else ""
        require(head == remote, f"{job['branch']} isn't pushed: local {head[:7]}, origin {remote[:7] or 'missing'}")
        if not job["pr"]:
            prs = gh_json("pr", "list", "--head", job["branch"], "--state", "open", "--json", "number,url")
            require(len(prs) == 1, f"expected one open PR from {job['branch']}, found {len(prs)}")
            job["pr"], job["pr_url"] = prs[0]["number"], prs[0]["url"]

    elif old == "build":  # → needs-human
        status = first_line(d / "build.md")
        require(status == "STATUS: BLOCKED", f"build.md starts with {status!r}, not STATUS: BLOCKED")
        escalate(job, "The builder is blocked:\n\n" + (section(d / "build.md", "Blocked") or "(no Blocked section)"))

    elif old == "gate":
        checks = round_dir(job) / "checks.md"
        require(checks.exists(), f"run the gate first: factory/bin/gate {job['id']}")
        h = header(checks)
        require(h.get("COMMIT") == git(job, "rev-parse", "HEAD").stdout.strip(),
                "checks.md was written for another commit; run the gate again")
        if stage == "review":
            require(h.get("GATE") == "PASS", "the gate didn't pass")
            job["reviews"] = {r: "pending" for r in reviewers(job)}
        else:
            require(h.get("GATE") == "FAIL", "the gate passed")
            last_round_or_next(job, stage, f"The gate failed in round {job['round']}, the last allowed round. "
                                           f"See round-{job['round']}/checks.md.")

    elif old == "review":
        check_reviews_done(job)
        changes = [r for r, v in job["reviews"].items() if v == "CHANGES"]
        if stage == "approve":
            require(not changes, f"reviews want CHANGES: {', '.join(changes)}")
        else:
            require(changes, "every review passed")
            last_round_or_next(job, stage, f"Review rounds exhausted. Outstanding CHANGES in round-{job['round']}/ "
                                           f"from: {', '.join(changes)}.")

    elif old == "approve":
        want = "APPROVE" if stage == "merging" else "ESCALATE"
        line = first_line(d / "decision.md")
        require(line == want, f"decision.md starts with {line!r}, not {want}")

    elif old == "needs-human":
        feedback = sorted(d.glob("feedback-*.md"))
        require(feedback and feedback[-1].stat().st_mtime > (d / "decision.md").stat().st_mtime,
                "use `job feedback` to send a job back to the builder")
        job["round_limit"] = job["round"] + CONFIG["max_rounds"]
        next_round(job)
        label("issue", job["issue"], remove=LABELS["needs_human"])

    if stage == "needs-human":
        body = f"### Factory: needs a human\n\n{(d / 'decision.md').read_text().split(chr(10), 1)[1].strip()}"
        if job["pr"]:
            if gh_json("pr", "view", str(job["pr"]), "--json", "isDraft")["isDraft"]:
                gh("pr", "ready", str(job["pr"]))
            comment("pr", job["pr"], body)
        else:
            comment("issue", job["issue"], body)
        label("issue", job["issue"], add=LABELS["needs_human"])

    if stage in TERMINAL and Path(job["worktree"]).exists():
        run(["git", "worktree", "remove", "--force", job["worktree"]])
        run(["git", "branch", "-D", job["branch"]], check=False)

    job["stage"] = stage
    job["ended"] = now() if stage in TERMINAL | WAITING else None
    return job
