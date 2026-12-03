#!/usr/bin/env python3
"""The deterministic gate: does the current branch pass the repository's checks?

Usage (from the repository root, on the feature branch):
  python .ai/tmp/gate.py
  python .ai/tmp/gate.py --test

Runs `.ai/checks.sh` from origin/<integration branch>, not the branch's copy. The integration
branch name comes from `.ai/PROJECT.md` on the remote's default branch, never the branch's copy,
so a branch can't change the checks it is judged by or point the gate at other ones.
The copy runs from a temp file in .ai/, so a script that finds the root from its own path stays in the repository.
Fails when the branch lacks the base's last `.ai/checks.sh` commit (cut from a stale base: rebase onto it).
Fails when the branch modifies, renames or deletes a protected path; adding new files is fine. Prints `GATE: PASS` or
`GATE: FAIL: <reason>`, writes the full log to .ai/tmp/gate.log (latest attempt) and keeps every attempt as
.ai/tmp/gate-history/<UTC time>-<head sha>-<PASS|FAIL>.log. Exit 0 on PASS, 1 on FAIL.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PROTECTED = (".ai/checks.sh", ".ai/PROJECT.md", ".claude/settings.json", ".github/workflows/")
# Windows: never resolve executables from the repository's working directory.
os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"


def find_bash():
    """Git Bash. On Windows, PATH's bash.exe is often the WSL launcher in System32, which cannot run checks.sh.
    Only fixed install folders are searched, never the working directory, so a repository cannot plant a shell."""
    if os.environ.get("GATE_BASH"):
        return os.environ["GATE_BASH"]
    if os.name == "nt":
        for var in ("ProgramW6432", "ProgramFiles", "LOCALAPPDATA"):
            base = os.environ.get(var)
            if not base:
                continue
            folder = Path(base) / ("Programs" if var == "LOCALAPPDATA" else "") / "Git"
            for cand in (folder / "bin" / "bash.exe", folder / "usr" / "bin" / "bash.exe"):
                if cand.is_file():
                    return str(cand)
        return None  # fail closed: no bare-name lookup on Windows
    return "bash"


def run(cmd, cwd):
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return res.returncode, res.stdout + res.stderr


def fetch(branch):
    """(command, full ref). Full names on both sides, so a pushed tag with the same short name is never read."""
    ref = f"refs/remotes/origin/{branch}"
    return ["git", "fetch", "-q", "--no-tags", "origin", f"+refs/heads/{branch}:{ref}"], ref


def integration_branch(root):
    """The branch named in `.ai/PROJECT.md` on origin's default branch, or None."""
    code, out = run(["git", "ls-remote", "--symref", "origin", "HEAD"], root)
    default = re.search(r"^ref: refs/heads/(\S+)\s+HEAD$", out, re.M)
    if code != 0 or not default:
        return None
    command, ref = fetch(default.group(1))
    if run(command, root)[0] != 0:
        return None
    code, text = run(["git", "show", f"{ref}:.ai/PROJECT.md"], root)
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

    command, ref = fetch(base)
    if step(command)[0] != 0:
        return f"GATE: FAIL: git fetch origin {base} failed", log
    code, diff = step(["git", "diff", "--name-status", f"{ref}...HEAD"])
    if code != 0:
        return f"GATE: FAIL: git diff against origin/{base} failed", log
    protected = protected_changes(diff)
    code, checks = run(["git", "show", f"{ref}:.ai/checks.sh"], root)
    if code != 0:
        log.append(checks.rstrip())
        return f"GATE: FAIL: no .ai/checks.sh on origin/{base}", log
    code, last = step(["git", "log", "-1", "--format=%H", ref, "--", ".ai/checks.sh"])
    if code != 0 or step(["git", "merge-base", "--is-ancestor", last.strip(), "HEAD"])[0] != 0:
        return f"GATE: FAIL: stale base: HEAD lacks origin/{base}'s .ai/checks.sh commit; rebase onto origin/{base}", log
    shell = find_bash()
    if shell is None:
        return "GATE: FAIL: no Git Bash in Program Files or LocalAppData; set GATE_BASH to its bash.exe", log
    with tempfile.NamedTemporaryFile("w", prefix="gate-", suffix=".sh", dir=Path(root) / ".ai",
                                     delete=False, encoding="utf-8", newline="\n") as f:
        f.write(checks)
    try:
        code, _ = step([shell, f.name])
    finally:
        Path(f.name).unlink(missing_ok=True)
    if protected:
        return f"GATE: FAIL: protected paths changed: {', '.join(protected)}", log
    if code != 0:
        return f"GATE: FAIL: .ai/checks.sh (from origin/{base}) exit {code}", log
    return "GATE: PASS", log


def write_logs(root, log, verdict):
    """Latest log plus one file per attempt, so a later run never overwrites the only record of an earlier one."""
    text = "\n".join(log + [verdict]) + "\n"
    out = Path(root) / ".ai/tmp/gate.log"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    code, sha = run(["git", "rev-parse", "--short=12", "HEAD"], root)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    hist = out.parent / "gate-history"
    hist.mkdir(exist_ok=True)
    name = f"{stamp}-{sha.strip() if code == 0 else 'nohead'}-{'PASS' if verdict == 'GATE: PASS' else 'FAIL'}.log"
    (hist / name).write_text(text, encoding="utf-8")
    return hist / name


def main(argv):
    if argv == ["--test"]:
        return self_test()
    if argv:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    root = Path.cwd()
    base = integration_branch(root)
    if not base:
        print("GATE: FAIL: cannot read the integration branch from .ai/PROJECT.md on origin's default branch "
              "(origin unreachable, or the line is missing)")
        return 1
    verdict, log = gate(root, base)
    write_logs(root, log, verdict)
    print(verdict)
    return 0 if verdict == "GATE: PASS" else 1


def redirect_test():
    """Real git: a task branch that names a weak pushed branch as its base is still judged by the default branch's."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:  # git objects are read-only on Windows
        origin, work = Path(d) / "origin.git", Path(d) / "work"

        def git(*args):
            config = ["user.name=t", "user.email=t@example.invalid", "commit.gpgsign=false", "tag.gpgsign=false",
                      "core.hooksPath=no-hooks"]
            code, out = run(["git", *(a for c in config for a in ("-c", c)), *args], work)
            assert code == 0, out

        def push(branch, base, checks=None):  # base None leaves PROJECT.md untouched
            if base:
                (work / ".ai/PROJECT.md").write_text(f"Integration branch: `{base}`\n")
            if checks:
                (work / ".ai/checks.sh").write_text(checks, newline="\n")
            git("checkout", "-qB", branch)
            git("add", ".ai/PROJECT.md", ".ai/checks.sh")
            git("commit", "-q", "--allow-empty", "-m", branch)
            git("push", "-qf", "origin", branch)

        (work / ".ai").mkdir(parents=True)
        assert run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], d)[0] == 0
        git("init", "-q", "-b", "main")
        git("remote", "add", "origin", str(origin))
        push("main", "main", "exit 7\n")  # base checks exit 7: the verdict proves they ran
        push("weak", "weak", "exit 0\n")
        git("checkout", "-q", "main")
        push("task", None)

        def verdict():
            return run([sys.executable, str(Path(__file__).resolve())], work)

        code, out = verdict()
        assert code == 1 and "GATE: FAIL: .ai/checks.sh (from origin/main) exit 7" in out, out
        push("task", "weak")  # edits PROJECT.md: protected, so a redirect to a weak base fails closed
        code, out = verdict()
        assert code == 1 and "GATE: FAIL: protected paths changed: M .ai/PROJECT.md" in out, out
        push("dev", "dev", "exit 8\n")
        push("main", "dev", "exit 7\n")
        git("checkout", "-q", "task")
        code, out = verdict()  # task was cut before dev's checks commit
        assert code == 1 and "stale base" in out, out
        git("checkout", "-qB", "task", "refs/remotes/origin/dev")
        push("task", None)
        code, out = verdict()  # alternate default branch: dev's checks run
        assert code == 1 and "GATE: FAIL: .ai/checks.sh (from origin/dev) exit 8" in out, out
        push("task", "weak")
        code, out = verdict()
        assert code == 1 and "GATE: FAIL: protected paths changed: M .ai/PROJECT.md" in out, out
        # a pushed tag named like the default branch must not stand in for it
        git("checkout", "-qB", "task", "refs/remotes/origin/dev")
        push("task", None)
        git("tag", "main", "origin/weak")
        git("push", "-q", "origin", "refs/tags/main")
        code, out = verdict()
        assert code == 1 and "(from origin/dev) exit 8" in out, out
        # nor a tag named like the tracking ref, on a commit that weakens the checks
        push("task", None, "exit 0\n")
        git("tag", "origin/dev")
        code, out = verdict()
        assert code == 1 and "M .ai/checks.sh" in out, out


def self_test():
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name).resolve()
    (root / ".ai").mkdir()

    def fake(diff="", checks_code=0, has_checks=True, stale=False):
        calls = []

        def run_(cmd, cwd):
            calls.append(cmd)
            if cmd[:2] == ["git", "fetch"]:
                return 0, ""
            if cmd[:2] == ["git", "diff"]:
                return 0, diff
            if cmd[:2] == ["git", "log"]:
                return 0, "abc123\n"
            if cmd[:2] == ["git", "merge-base"]:
                assert cmd[3:] == ["abc123", "HEAD"], cmd
                return (1 if stale else 0), ""
            if cmd[:2] == ["git", "show"]:
                return (0, "echo base-checks\n") if has_checks else (128, "fatal: path '.ai/checks.sh' does not exist")
            if cmd[0] == find_bash():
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
    assert ["git", "show", "refs/remotes/origin/dev:.ai/checks.sh"] in calls and "checks output" in "\n".join(log)
    for diff, hit in [("M\t.ai/checks.sh\n", "M .ai/checks.sh"),
                      ("D\t.claude/settings.json\n", "D .claude/settings.json"),
                      ("M\t.github/workflows/check.yml\n", "M .github/workflows/check.yml"),
                      ("R100\t.ai/checks.sh\tother.sh\n", "R .ai/checks.sh")]:
        verdict, _ = gate(root, "dev", fake(diff)[0])
        assert verdict == f"GATE: FAIL: protected paths changed: {hit}", verdict
    assert gate(root, "dev", fake("M\t.ai/checks.shx\n")[0])[0] == "GATE: PASS"
    assert gate(root, "dev", fake(checks_code=3)[0])[0] == "GATE: FAIL: .ai/checks.sh (from origin/dev) exit 3"
    assert gate(root, "dev", fake(has_checks=False)[0])[0] == "GATE: FAIL: no .ai/checks.sh on origin/dev"
    assert gate(root, "dev", fake(stale=True)[0])[0].startswith("GATE: FAIL: stale base:")
    assert not list((root / ".ai").glob("gate-*.sh"))
    two = [write_logs(root, ["a"], "GATE: FAIL: x"), write_logs(root, ["b"], "GATE: PASS")]
    assert two[0] != two[1] and two[0].name.endswith("-FAIL.log") and two[1].name.endswith("-PASS.log")
    assert two[0].read_text(encoding="utf-8").startswith("a\n")
    assert (root / ".ai/tmp/gate.log").read_text(encoding="utf-8").startswith("b\n")
    redirect_test()
    tmp.cleanup()
    print("gate: self-test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
