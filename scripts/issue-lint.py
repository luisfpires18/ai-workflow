#!/usr/bin/env python3
"""Check a GitHub Issue against the Task form (templates/github/ISSUE_TEMPLATE/task.yml, same
fields as the TASK block in ROADMAP.md) and pick the intake/plan model. Issues written in the
old `**Type:**` / `## Goal` shape still pass under the old rules.

Usage (from the repository root):
  python .ai/tmp/issue-lint.py <issue>
  python .ai/tmp/issue-lint.py --test

Prints `LINT: PASS` or `LINT: FAIL` with one `- <missing part>` line each, then
`MODEL: fable|opus (<reasons>)`. fable when Size is Large, Risk is High, Type is Investigation, there are
3 or more dependencies, or the in-scope text names a risk keyword; otherwise opus.
Exit 0 on PASS, 1 on FAIL, 2 on a usage or gh error.
"""

import json
import os
import re
import subprocess
import sys

TITLE = re.compile(r"^\[[A-Z][A-Z0-9-]*\d{3,}\] \S")  # same rule as scripts/roadmap.py
TYPES = {"Implementation", "Investigation/plan only"}
SIZES = {"Standard", "Large"}
RISKS = {"Low", "Medium", "High"}
RISK_WORDS = ["save", "migration", "security", "network", "auth", "payment"]


FORM = re.compile(r"^### Type[ \t]*$", re.M)  # Issue made from templates/github/ISSUE_TEMPLATE/task.yml
FORM_SECTIONS = ["Goal", "In scope", "Out of scope (do NOT touch)", "Acceptance criteria", "Test command", "Expected result"]
LEGACY_SECTIONS = ["Goal", "Scope", "Acceptance criteria", "Verification"]  # old task.md Issues still open


def section(body, heading):
    """Text under `### heading` (issue form) or `## heading` (legacy); None if absent. `_No response_` is empty."""
    for hashes, end in (("###", "#{2,3} "), ("##", "## ")):  # a legacy section may hold ### subheadings
        m = re.search(rf"^{hashes} {re.escape(heading)}[ \t]*\n(.*?)(?=^{end}|\Z)", body, re.M | re.S)
        if m:
            text = m.group(1).strip()
            return "" if text == "_No response_" else text
    return None


def field(body, name):
    """First line under `### name`, else the value of a legacy `**name:**` line."""
    if FORM.search(body):
        text = section(body, name)
        return text.splitlines()[0].strip() if text else None
    m = re.search(rf"^\*\*{re.escape(name)}:\*\*[ \t]*(.*)$", body, re.M)
    return m.group(1).strip() if m else None


def in_scope(body):
    if FORM.search(body):
        return section(body, "In scope") or ""
    return (section(body, "Scope") or "").split("**Out of scope", 1)[0]


def lint(title, body, milestone):
    """Missing or malformed parts of the Issue, as short phrases."""
    body = (body or "").replace("\r\n", "\n")
    form = bool(FORM.search(body))
    missing = []
    if not TITLE.match(title or ""):
        missing.append("title starting with `[<PREFIX>-<NNN>] `, e.g. `[RTS-001] Add login`")
    if field(body, "Type") not in TYPES:
        missing.append("Type: Implementation or Investigation/plan only")
    if field(body, "Size") not in SIZES:
        missing.append("Size: Standard or Large")
    if form and field(body, "Risk") not in RISKS:
        missing.append("Risk: Low, Medium or High")
    if not field(body, "Dependency"):
        missing.append("Dependency: issue numbers or None")
    if not milestone:
        missing.append("a GitHub Milestone")
    for name in FORM_SECTIONS if form else LEGACY_SECTIONS:
        if not section(body, name):
            missing.append(f"`{name}` section with content")
    scope = "" if form else section(body, "Scope") or ""
    if scope and "**In scope:**" not in scope:
        missing.append("`**In scope:**` under Scope")
    if scope and "**Out of scope" not in scope:
        missing.append("`**Out of scope (do NOT touch):**` under Scope")
    criteria = section(body, "Acceptance criteria") or ""
    if criteria and not re.search(r"^- \[[ xX]\] \S", criteria, re.M):
        missing.append("at least one `- [ ]` acceptance criterion")
    return missing


def pick_model(body):
    """(model, reasons)."""
    body = (body or "").replace("\r\n", "\n")
    reasons = []
    if field(body, "Size") == "Large":
        reasons.append("Size Large")
    if field(body, "Risk") == "High":
        reasons.append("Risk High")
    if (field(body, "Type") or "").startswith("Investigation"):
        reasons.append("Type Investigation")
    deps = set(re.findall(r"#\d+|\bT\d+\b", field(body, "Dependency") or ""))
    if len(deps) >= 3:
        reasons.append(f"{len(deps)} dependencies")
    scope = in_scope(body)
    # Whole words, plural allowed: "Save" and "migrations" hit, "author" and "saved" do not.
    words = [k for k in RISK_WORDS if re.search(rf"\b{k}s?\b", scope, re.I)]
    if words:
        reasons.append("risk keywords in scope: " + ", ".join(words))
    return ("fable" if reasons else "opus"), reasons


def fetch(issue):
    cmd = ["gh", "issue", "view", issue, "--json", "title,body,milestone"]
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
    if len(argv) != 1 or not argv[0].lstrip("#").isdigit():
        print(__doc__.strip(), file=sys.stderr)
        return 2
    lines, code = report(fetch(argv[0].lstrip("#")))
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


# What GitHub writes for an Issue made from task.yml: "### <label>", a blank line, the value.
FORM_BODY = """### Type

Implementation

### Size

Standard

### Risk

Low

### Dependency

None

### Goal

Users can sign in.

### Context

_No response_

### In scope

- the login form

### Out of scope (do NOT touch)

- session storage

### Acceptance criteria

- [ ] The form posts to /login

### Test command

```shell
npm test
```

### Expected result

All tests pass.

### Hints

_No response_
"""


def form_test(ms):
    assert lint("[WEB-001] Add login", FORM_BODY, ms) == []
    assert report({"title": "[WEB-001] x", "body": FORM_BODY.replace("\n", "\r\n"), "milestone": ms})[1] == 0
    assert lint("[WEB-001] x", FORM_BODY.replace("- session storage", "_No response_"), ms) == [
        "`Out of scope (do NOT touch)` section with content"]
    assert lint("[WEB-001] x", FORM_BODY.replace("\nLow\n", "\n_No response_\n"), ms) == ["Risk: Low, Medium or High"]
    assert any("Test command" in m for m in lint("[WEB-001] x", FORM_BODY.replace("### Test command", "### Tests"), ms))
    assert any("criterion" in m for m in lint("[WEB-001] x", FORM_BODY.replace("- [ ] The", "The"), ms))
    assert field(FORM_BODY, "Dependency") == "None" and field(FORM_BODY, "Context") is None
    assert pick_model(FORM_BODY) == ("opus", [])
    assert pick_model(FORM_BODY.replace("\nLow\n", "\nHigh\n")) == ("fable", ["Risk High"])
    assert pick_model(FORM_BODY.replace("the login form", "auth"))[0] == "fable"
    assert pick_model(FORM_BODY.replace("session storage", "auth"))[0] == "opus"
    assert pick_model(FORM_BODY.replace("\nNone\n\n### Goal", "\n#3, #4, #5\n\n### Goal"))[1] == ["3 dependencies"]


def form_labels_test():
    """The form's labels must be the headings lint reads; skipped when run outside ai-workflow."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates", "github", "ISSUE_TEMPLATE", "task.yml")
    if os.path.exists(path):
        labels = re.findall(r"^\s+label: (.+)$", open(path, encoding="utf-8").read(), re.M)
        needed = ["Type", "Size", "Risk", "Dependency"] + FORM_SECTIONS
        assert all(n in labels for n in needed), f"task.yml lacks {set(needed) - set(labels)}"
        assert all(f"### {n}\n" in FORM_BODY for n in needed)
        roadmap = open(os.path.join(os.path.dirname(path), "..", "..", "..", "ROADMAP.md"), encoding="utf-8").read()
        block = roadmap.split("=== TASK T1:", 1)[1].split("```", 1)[0]
        assert re.findall(r"^### (.+)$", block, re.M) == labels, "ROADMAP.md TASK headings differ from task.yml labels"


def self_test():
    ms = {"number": 1, "title": "M1: Login"}
    form_labels_test()
    form_test(ms)
    # lint pass
    assert lint("[WEB-001] Add login", GOOD, ms) == []
    assert lint("[WEB-001] x", GOOD.replace("- [ ] The", "### Form\n- [ ] The"), ms) == []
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
