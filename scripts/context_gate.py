"""Gate state for the context hook's hard cap: gate attempt marker and the push-after-PASS check."""

import glob, os, subprocess


def _git(cwd, *args):
    """Stripped stdout of a git command in cwd, or None on any failure."""
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def gate_passed(root):
    """True only if the newest gate attempt is a PASS for HEAD, newer than the last hard-cap gate start."""
    tmp = os.path.join(root, ".ai", "tmp")
    sha = _git(root, "rev-parse", "--short=12", "HEAD")
    entries = sorted(glob.glob(os.path.join(tmp, "gate-history", "*.log")))
    if not sha or not entries or not os.path.basename(entries[-1]).endswith(f"-{sha}-PASS.log"):
        return False
    marker = os.path.join(tmp, "gate-pending")
    if os.path.exists(marker) and os.path.getmtime(marker) >= os.path.getmtime(entries[-1]):
        return False
    try:
        with open(os.path.join(tmp, "gate.log"), encoding="utf-8") as f:
            return f.read().rstrip().endswith("GATE: PASS")
    except OSError:
        return False


def mark_gate_start(root):
    """Touch the attempt marker: a gate run that crashes before logging leaves the old PASS stale."""
    os.makedirs(os.path.join(root, ".ai", "tmp"), exist_ok=True)
    with open(os.path.join(root, ".ai", "tmp", "gate-pending"), "w", encoding="utf-8"):
        pass


def on_branch_passed(root, branch):
    """True if branch is the checked-out branch and the gate passed for HEAD."""
    return branch == _git(root, "rev-parse", "--abbrev-ref", "HEAD") and gate_passed(root)
