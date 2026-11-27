"""Self-check for roadmap.py: python scripts/roadmap_test.py"""
import roadmap

SAMPLE = """\
=== MILESTONE M1: Login works
## Outcome
Users can sign in.

## Tasks
- [ ] placeholder

## Open questions
- None

=== TASK T1: [WEB-001] Add login form
**Milestone:** M1
**Dependency:** None

## Goal
A form.

=== TASK T2: [WEB-002] Wire login API
### Dependency

T1

### Goal

An API.
"""

ms = roadmap.parse(SAMPLE)
assert [t["id"] for t in ms[0]["tasks"]] == ["T1", "T2"]
assert ms[0]["tasks"][1]["deps"] == ["T1"]

numbers = {"T1": 11, "T2": 12}
body = roadmap.task_body(ms[0]["tasks"][1], "M1: Login works", numbers)
assert "### Dependency\n\n#11\n" in body, body
legacy = roadmap.task_body(ms[0]["tasks"][0], "M1: Login works", numbers)
assert "**Milestone:** M1: Login works" in legacy and "**Dependency:** None" in legacy, legacy

desc = roadmap.milestone_description(ms[0], numbers)
assert "placeholder" not in desc, desc
assert "1. #12 [WEB-002] Wire login API (depends on: #11)" in desc, desc
assert "## Open questions" in desc and desc.index("## Open questions") < desc.index("## Tasks")

assert roadmap.parse("=== MILESTONE M1: m\n=== TASK T1: [UNITY-RUNEFORGE201] x\n")
for bad in ["=== TASK T1: [WEB-001] x\n",
            "=== MILESTONE M1: m\n=== TASK T2: [WEB-002] b\n**Dependency:** T1\n",
            "=== MILESTONE M1: m\n=== TASK T1: no prefix\n"]:
    try:
        roadmap.parse(bad)
    except SystemExit:
        pass
    else:
        raise AssertionError(f"accepted bad input: {bad!r}")

print("roadmap.py self-check passed")
