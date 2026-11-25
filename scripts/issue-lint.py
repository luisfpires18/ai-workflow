#!/usr/bin/env python3
"""Check a GitHub Issue against the TASK template in ROADMAP.md and pick the intake/plan model.

Usage:
  python scripts/issue-lint.py <issue> [--repo owner/name]
  python scripts/issue-lint.py --test

The template: title "[<PREFIX>-<NNN>] ...", "**Type:**", "**Size:**", "**Dependency:**",
a GitHub Milestone, and the sections Goal, Scope (with "**In scope:**" and
"**Out of scope"), Acceptance criteria (at least one "- [ ]") and Verification.
Prints `LINT: PASS` or `LINT: FAIL` with one `- <missing part>` line each, then
`MODEL: fable|opus (<reasons>)`. Exit 0 on PASS, 1 on FAIL, 2 on a usage or gh error.
Model rule: fable when Size is Large, Type is Investigation, there are 3 or more
dependencies, or the in-scope text names a risk keyword as a whole word; otherwise opus.
"""

import json
import re
import subprocess
import sys

TITLE = re.compile(r"^\[[A-Z][A-Z0-9-]*\d{3,}\] \S")  # same rule as scripts/roadmap.py
TYPES = {"Implementation", "Investigation/plan only"}
SIZES = {"Standard", "Large"}
SECTIONS = ["Goal", "Scope", "Acceptance criteria", "Verification"]
RISK_WORDS = ["save", "migration", "security", "network", "auth", "payment"]


def field(body, name):
    m = re.search(rf"^\*\*{re.escape(name)}:\*\*[ \t]*(.*)$", body, re.M)
    return m.group(1).strip() if m else None


def section(body, heading):
    m = re.search(rf"^## {re.escape(heading)}[ \t]*\n(.*?)(?=^## |\Z)", body, re.M | re.S)
    return m.group(1).strip() if m else None


def dependencies(value):
    return set(re.findall(r"#\d+|\bT\d+\b", value or ""))


def lint(title, body, milestone):
    """Missing or malformed parts of the Issue, as short phrases."""
    body = (body or "").replace("\r\n", "\n")
    missing = []
    if not TITLE.match(title or ""):
        missing.append("title starting with `[<PREFIX>-<NNN>] `, e.g. `[RTS-001] Add login`")
    if field(body, "Type") not in TYPES:
        missing.append("`**Type:**` Implementation or Investigation/plan only")
    if field(body, "Size") not in SIZES:
        missing.append("`**Size:**` Standard or Large")
    if not field(body, "Dependency"):
        missing.append("`**Dependency:**` issue numbers or None")
    if not milestone:
        missing.append("a GitHub Milestone")
    for name in SECTIONS:
        if not section(body, name):
            missing.append(f"`## {name}` section with content")
    scope = section(body, "Scope") or ""
    if scope and "**In scope:**" not in scope:
        missing.append("`**In scope:**` under Scope")
    if scope and "**Out of scope" not in scope:
        missing.append("`**Out of scope (do NOT touch):**` under Scope")
    criteria = section(body, "Acceptance criteria") or ""
    if criteria and not re.search(r"^- \[[ xX]\] \S", criteria, re.M):
        missing.append("at least one `- [ ]` acceptance criterion")
    return missing


def in_scope(body):
    scope = section(body, "Scope") or ""
    return scope.split("**Out of scope", 1)[0]


def pick_model(body):
    """(model, reasons)."""
    body = (body or "").replace("\r\n", "\n")
    reasons = []
    if field(body, "Size") == "Large":
        reasons.append("Size Large")
    if (field(body, "Type") or "").startswith("Investigation"):
        reasons.append("Type Investigation")
    deps = dependencies(field(body, "Dependency"))
    if len(deps) >= 3:
        reasons.append(f"{len(deps)} dependencies")
    # Whole words, plural allowed: "Save" and "migrations" hit, "author" and "saved" do not.
    words = [k for k in RISK_WORDS if re.search(rf"\b{k}s?\b", in_scope(body), re.I)]
    if words:
        reasons.append("risk keywords in scope: " + ", ".join(words))
    return ("fable" if reasons else "opus"), reasons


def fetch(issue, repo):
    cmd = ["gh", "issue", "view", str(issue), "--json", "title,body,milestone"] + (["--repo", repo] if repo else [])
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        print(f"issue-lint: gh issue view {issue} failed: {(res.stderr or res.stdout).strip()}", file=sys.stderr)
        sys.exit(2)
    return json.loads(res.stdout)


def report(data):
    """The printed lines and the exit code for one Issue's JSON."""
    missing = lint(data.get("title"), data.get("body"), data.get("milestone"))
    model, reasons = pick_model(data.get("body"))
    lines = ["LINT: FAIL" if missing else "LINT: PASS"] + [f"- {m}" for m in missing]
    lines.append(f"MODEL: {model} ({'; '.join(reasons) or 'no risk trigger'})")
    return lines, 1 if missing else 0


def main(argv):
    if argv == ["--test"]:
        return self_test()
    repo = None
    if "--repo" in argv:
        i = argv.index("--repo")
        repo = argv[i + 1] if i + 1 < len(argv) else None
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 1 or not argv[0].lstrip("#").isdigit():
        print(__doc__.strip(), file=sys.stderr)
        return 2
    lines, code = report(fetch(argv[0].lstrip("#"), repo))
    print("\n".join(lines))
    return code


GOOD = """**Type:** Implementation
**Size:** Standard
**Milestone:** M1: Login
**Dependency:** None
**Expected PRs:** Exactly one PR for this issue.

## Goal
Users can sign in.
## Context
x
## Scope
**In scope:** the login form
**Out of scope (do NOT touch):** session storage
## Acceptance criteria
- [ ] The form posts to /login
## Verification
npm test
"""


def self_test():
    ms = {"number": 1, "title": "M1: Login"}
    # lint pass
    assert lint("[WEB-001] Add login", GOOD, ms) == []
    assert lint("[UNITY-RUNEFORGE201] Add login", GOOD.replace("\n", "\r\n"), ms) == []
    assert report({"title": "[WEB-001] x", "body": GOOD, "milestone": ms}) == (["LINT: PASS", "MODEL: opus (no risk trigger)"], 0)
    # lint fail
    bad = lint("Add login", GOOD.replace("## Verification\nnpm test\n", ""), None)
    assert len(bad) == 3 and "a GitHub Milestone" in bad, bad
    assert any("Verification" in m for m in bad) and any("title" in m for m in bad)
    no_out = GOOD.replace("**Out of scope (do NOT touch):** session storage\n", "")
    assert lint("[WEB-001] x", no_out, ms) == ["`**Out of scope (do NOT touch):**` under Scope"]
    assert any("Size" in m for m in lint("[WEB-001] x", GOOD.replace("Standard", "Small"), ms))
    assert any("Type" in m for m in lint("[WEB-001] x", GOOD.replace("Implementation", "Build"), ms))
    assert any("Dependency" in m for m in lint("[WEB-001] x", GOOD.replace("**Dependency:** None", "**Dependency:**"), ms))
    assert any("criterion" in m for m in lint("[WEB-001] x", GOOD.replace("- [ ] The", "The"), ms))
    lines, code = report({"title": "x", "body": "", "milestone": None})
    assert code == 1 and lines[0] == "LINT: FAIL" and lines[1].startswith("- title")
    # model choice
    assert pick_model(GOOD) == ("opus", [])
    assert pick_model(GOOD.replace("Standard", "Large"))[0] == "fable"
    assert pick_model(GOOD.replace("Implementation", "Investigation/plan only"))[0] == "fable"
    assert pick_model(GOOD.replace("Dependency:** None", "Dependency:** #3, #4, #5"))[0] == "fable"
    assert pick_model(GOOD.replace("Dependency:** None", "Dependency:** #3, #4"))[0] == "opus"
    assert pick_model(GOOD.replace("the login form", "the Save button")) == ("fable", ["risk keywords in scope: save"])
    assert pick_model(GOOD.replace("the login form", "DB migrations"))[0] == "fable"
    assert pick_model(GOOD.replace("the login form", "network and auth"))[1] == ["risk keywords in scope: network, auth"]
    # whole words only
    assert pick_model(GOOD.replace("the login form", "the author field, saved drafts"))[0] == "opus"
    # keywords count only in scope, not in the out-of-scope list
    assert pick_model(GOOD.replace("session storage", "auth and payments"))[0] == "opus"
    print("issue-lint: self-test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
