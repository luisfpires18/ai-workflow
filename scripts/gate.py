#!/usr/bin/env python3
"""The deterministic gate: does the current branch pass the repository's checks?

Usage (from the repository root, on the feature branch):
  python .ai/tmp/gate.py
  python .ai/tmp/gate.py --test

Runs `.ai/checks.sh` from origin/<integration branch>, not the branch's copy. The integration
branch name comes from `.ai/PROJECT.md` on the remote's default branch, never the branch's copy,
so a branch can't change the checks it is judged by or point the gate at other ones.
The copy runs from a temp file in .ai/, so a script that finds the root from its own path stays in the repository.
Fails when the branch modifies, renames or deletes a protected path; adding new files is fine. Prints `GATE: PASS` or
`GATE: FAIL: <reason>`, writes the full log to .ai/tmp/gate.log. Exit 0 on PASS, 1 on FAIL.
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


def integration_branch(root, run=run):
    """The branch named in `.ai/PROJECT.md` on origin's default branch, or None."""
    code, out = run(["git", "ls-remote", "--symref", "origin", "HEAD"], root)
    default = re.search(r"^ref: refs/heads/(\S+)\s+HEAD$", out, re.M)
    if code != 0 or not default or run(["git", "fetch", "-q", "origin", default.group(1)], root)[0] != 0:
        return None
    code, text = run(["git", "show", "FETCH_HEAD:.ai/PROJECT.md"], root)
    m = re.search(r"^Integration branch: `([^`]+)`", text, re.M)
    return m.group(1) if code == 0 and m else None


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
    with tempfile.NamedTemporaryFile("w", prefix="gate-", suffix=".sh", dir=Path(root) / ".ai",
                                     delete=False, encoding="utf-8", newline="\n") as f:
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
    if argv:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    root = Path.cwd()
    base = integration_branch(root)
    if not base:
        print("GATE: FAIL: no integration branch in .ai/PROJECT.md on origin's default branch")
        return 1
    verdict, log = gate(root, base)
    out = root / ".ai/tmp/gate.log"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(log + [verdict]) + "\n", encoding="utf-8")
    print(verdict)
    return 0 if verdict == "GATE: PASS" else 1


def redirect_test():
    """Real git: a task branch that names a weak pushed branch as its base is still judged by the default branch's."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:  # git objects are read-only on Windows
        origin, work = Path(d) / "origin.git", Path(d) / "work"

        def git(*args):
            code, out = run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], work)
            assert code == 0, out

        def push(branch, base, checks=None):
            (work / ".ai/PROJECT.md").write_text(f"Integration branch: `{base}`\n")
            if checks:
                (work / ".ai/checks.sh").write_text(checks, newline="\n")
            git("checkout", "-qB", branch)
            git("add", ".ai/PROJECT.md", ".ai/checks.sh")
            git("commit", "-q", "--allow-empty", "-m", branch)
            git("push", "-q", "origin", branch)

        (work / ".ai").mkdir(parents=True)
        assert run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], d)[0] == 0
        git("init", "-q", "-b", "main")
        git("remote", "add", "origin", str(origin))
        push("main", "main", "exit 7\n")
        push("weak", "weak", "exit 0\n")
        git("checkout", "-q", "main")
        push("task", "weak")  # edits PROJECT.md only, so no protected path changes

        def verdict():
            return run([sys.executable, str(Path(__file__).resolve())], work)

        code, out = verdict()
        assert code == 1 and "(from origin/main) exit 7" in out, out
        push("dev", "dev", "exit 8\n")
        push("main", "dev", "exit 7\n")
        git("checkout", "-q", "task")
        code, out = verdict()
        assert code == 1 and "(from origin/dev) exit 8" in out, out


def self_test():
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name).resolve()
    (root / ".ai").mkdir()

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
                # the base copy, not the worktree's, run from .ai/ so `dirname "$0"/..` is the root
                script = Path(cmd[1])
                assert script.read_text() == "echo base-checks\n" and script.name != "checks.sh"
                assert script.resolve().parent == root / ".ai", script
                return checks_code, "checks output"
            raise AssertionError(cmd)
        return run_, calls

    run_, calls = fake("A\tsrc/new.py\nM\tsrc/app.py\nA\t.github/workflows/new.yml\n")
    verdict, log = gate(root, "dev", run_)
    assert verdict == "GATE: PASS", verdict
    assert ["git", "show", "origin/dev:.ai/checks.sh"] in calls and "checks output" in "\n".join(log)
    for diff, hit in [("M\t.ai/checks.sh\n", "M .ai/checks.sh"),
                      ("D\t.claude/settings.json\n", "D .claude/settings.json"),
                      ("M\t.github/workflows/check.yml\n", "M .github/workflows/check.yml"),
                      ("R100\t.ai/checks.sh\tother.sh\n", "R .ai/checks.sh")]:
        verdict, _ = gate(root, "dev", fake(diff)[0])
        assert verdict == f"GATE: FAIL: protected paths changed: {hit}", verdict
    assert gate(root, "dev", fake("M\t.ai/checks.shx\n")[0])[0] == "GATE: PASS"
    assert gate(root, "dev", fake(checks_code=3)[0])[0] == "GATE: FAIL: .ai/checks.sh (from origin/dev) exit 3"
    assert gate(root, "dev", fake(has_checks=False)[0])[0] == "GATE: FAIL: no .ai/checks.sh on origin/dev"
    assert not list((root / ".ai").glob("gate-*.sh"))
    redirect_test()
    tmp.cleanup()
    print("gate: self-test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
