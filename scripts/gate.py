#!/usr/bin/env python3
"""The deterministic gate: does the current branch pass the repository's checks?

Usage (from the repository root, on the feature branch):
  python scripts/gate.py [--base <branch>]
  python scripts/gate.py --test

Runs the integration branch's `.ai/checks.sh` (`git show origin/<base>:.ai/checks.sh`),
not the branch's copy, inside the current worktree, so a branch can't change the checks
it is judged by. Fails when the branch modifies, renames or deletes a protected path
(.ai/checks.sh, .claude/settings.json, .github/workflows/). Adding new files is fine.
<base> defaults to the integration branch in .ai/PROJECT.md.
Prints one line, `GATE: PASS` or `GATE: FAIL: <reason>`, and writes the full log to
.ai/tmp/gate.log. Exit 0 on PASS, 1 on FAIL.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

PROTECTED = (".ai/checks.sh", ".claude/settings.json", ".github/workflows/")


def run(cmd, cwd):
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return res.returncode, res.stdout + res.stderr


def integration_branch(root):
    try:
        text = (Path(root) / ".ai/PROJECT.md").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"^Integration branch: `([^`]+)`", text, re.M)
    return m.group(1) if m else None


def protected_changes(name_status):
    """`<status> <path>` for each existing protected file the branch modified, renamed or deleted."""
    hits = []
    for line in name_status.splitlines():
        parts = line.split("\t")
        if len(parts) < 2 or parts[0].startswith("A"):
            continue
        old = parts[1]  # for renames and copies, the original path
        if any(old == p or (p.endswith("/") and old.startswith(p)) for p in PROTECTED):
            hits.append(f"{parts[0][0]} {old}")
    return hits


def gate(root, base, run=run):
    """(verdict line, full log)."""
    log = [f"base: origin/{base}"]

    def step(cmd):
        code, out = run(cmd, root)
        log.append(f"$ {' '.join(cmd)}  (exit {code})\n{out.rstrip()}")
        return code, out

    if step(["git", "fetch", "-q", "origin", base])[0] != 0:
        return f"GATE: FAIL: git fetch origin {base} failed", log
    code, diff = step(["git", "diff", "--name-status", f"origin/{base}...HEAD"])
    if code != 0:
        return f"GATE: FAIL: git diff against origin/{base} failed", log
    protected = protected_changes(diff)
    code, checks = run(["git", "show", f"origin/{base}:.ai/checks.sh"], root)
    if code != 0:
        log.append(checks.rstrip())
        return f"GATE: FAIL: no .ai/checks.sh on origin/{base}", log
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False, encoding="utf-8", newline="\n") as f:
        f.write(checks)
    try:
        code, _ = step(["bash", f.name])
    finally:
        Path(f.name).unlink(missing_ok=True)
    if protected:
        return f"GATE: FAIL: protected paths changed: {', '.join(protected)}", log
    if code != 0:
        return f"GATE: FAIL: .ai/checks.sh (from origin/{base}) exit {code}", log
    return "GATE: PASS", log


def main(argv):
    if argv == ["--test"]:
        return self_test()
    root = Path.cwd()
    if argv[:1] == ["--base"] and len(argv) == 2:
        base = argv[1]
    elif not argv:
        base = integration_branch(root)
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    if not base:
        print("GATE: FAIL: no integration branch (pass --base or set it in .ai/PROJECT.md)")
        return 1
    verdict, log = gate(root, base)
    out = root / ".ai/tmp/gate.log"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(log + [verdict]) + "\n", encoding="utf-8")
    print(verdict)
    return 0 if verdict == "GATE: PASS" else 1


def self_test():
    def fake(diff="", checks_code=0, has_checks=True):
        calls = []

        def run_(cmd, cwd):
            calls.append(cmd)
            if cmd[:2] == ["git", "fetch"]:
                return 0, ""
            if cmd[:2] == ["git", "diff"]:
                return 0, diff
            if cmd[:2] == ["git", "show"]:
                return (0, "echo base-checks\n") if has_checks else (128, "fatal: path '.ai/checks.sh' does not exist")
            if cmd[0] == "bash":
                # the script run is the base copy, written to a temp file, not the worktree's
                assert Path(cmd[1]).read_text() == "echo base-checks\n" and ".ai" not in cmd[1]
                return checks_code, "checks output"
            raise AssertionError(cmd)
        return run_, calls

    run_, calls = fake("A\tsrc/new.py\nM\tsrc/app.py\nA\t.github/workflows/new.yml\n")
    verdict, log = gate(".", "dev", run_)
    assert verdict == "GATE: PASS", verdict
    assert ["git", "show", "origin/dev:.ai/checks.sh"] in calls and "checks output" in "\n".join(log)
    for diff, hit in [("M\t.ai/checks.sh\n", "M .ai/checks.sh"),
                      ("D\t.claude/settings.json\n", "D .claude/settings.json"),
                      ("M\t.github/workflows/check.yml\n", "M .github/workflows/check.yml"),
                      ("R100\t.ai/checks.sh\tother.sh\n", "R .ai/checks.sh")]:
        verdict, _ = gate(".", "dev", fake(diff)[0])
        assert verdict == f"GATE: FAIL: protected paths changed: {hit}", verdict
    assert gate(".", "dev", fake("M\t.ai/checks.shx\n")[0])[0] == "GATE: PASS"
    assert gate(".", "dev", fake(checks_code=3)[0])[0] == "GATE: FAIL: .ai/checks.sh (from origin/dev) exit 3"
    assert gate(".", "dev", fake(has_checks=False)[0])[0] == "GATE: FAIL: no .ai/checks.sh on origin/dev"
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / ".ai").mkdir()
        (Path(d) / ".ai/PROJECT.md").write_text("# P\nIntegration branch: `dev`\n")
        assert integration_branch(d) == "dev"
    print("gate: self-test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
