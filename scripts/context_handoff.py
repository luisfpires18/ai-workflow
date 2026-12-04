#!/usr/bin/env python3
"""Strict handoff tool allowlist used by scripts/context-hook.py at the hard context cap."""
import glob, os, re, shlex, subprocess

SAFE_PATH = re.compile(r"^[A-Za-z0-9._/@-]+$")
PUSH_ARG = re.compile(r"^[A-Za-z0-9._/-]+(?::[A-Za-z0-9._/-]+)?$")
MILESTONE_ENDPOINT = re.compile(r"^repos/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/milestones/\d+$")
SESSION_SCRIPTS = {".ai/tmp/session.sh", "scripts/session.sh"}
IDENT = re.compile(r"^[A-Za-z0-9._/-]+$")
GATE_CMDS = {"python .ai/tmp/gate.py", "python3 .ai/tmp/gate.py"}


def _gh_milestone_patch_ok(rest):
    """True only when gh api has one PATCH method, literal description fields, and a milestone endpoint."""
    methods, endpoints, i = [], [], 0
    while i < len(rest):
        a = rest[i]
        if a in ("-X", "--method") and i + 1 < len(rest):
            methods.append(rest[i + 1].upper()); i += 2
        elif a.upper().startswith("--METHOD="):
            methods.append(a.split("=", 1)[1].upper()); i += 1
        elif a.startswith("-X") and len(a) > 2:
            methods.append(a[2:].upper()); i += 1
        elif a in ("-f", "--raw-field") and i + 1 < len(rest) and rest[i + 1].startswith("description="):
            i += 2
        elif a.startswith("--raw-field=description=") or a.startswith("-fdescription="):
            i += 1
        elif a.startswith("-"):
            return False
        else:
            endpoints.append(a); i += 1
    return methods == ["PATCH"] and len(endpoints) == 1 and bool(MILESTONE_ENDPOINT.match(endpoints[0]))


def _gh_pr_issue_ok(sub, rest):
    """Strict flag allowlist for gh pr|issue comment|view (no --editor, --web, or arbitrary file reads)."""
    if not rest or not rest[0].isdigit():
        return False
    i = 1
    val_flags = ("--body", "-b", "--repo", "-R") if sub == "comment" else ("--json", "-q", "--jq", "--repo", "-R")
    eq_prefixes = tuple(f + "=" for f in val_flags)
    while i < len(rest):
        a = rest[i]
        if a in val_flags and i + 1 < len(rest):
            i += 2
        elif a.startswith(eq_prefixes):
            i += 1
        else:
            return False
    return True


def _git_handoff_ok(args, allow_push=False):
    """Strict per-subcommand flag and argument allowlist for git handoff commands."""
    i = 1
    while i < len(args) and args[i] == "-C":
        if i + 1 >= len(args) or not SAFE_PATH.match(args[i + 1]):
            return False
        i += 2
    if i >= len(args):
        return False
    sub, rest = args[i], args[i + 1:]
    if sub == "status":
        return all(a in ("-s", "--short", "--porcelain", "-b", "--branch") for a in rest)
    if sub == "diff":
        return all(a in ("--stat", "--name-only", "--name-status", "--cached", "--staged") for a in rest)
    if sub == "add":
        return bool(rest) and all(a in ("-A", "--all", "-u", "--update") or (not a.startswith("-") and SAFE_PATH.match(a)) for a in rest)
    if sub == "commit":
        j, has_msg = 0, False
        while j < len(rest):
            a = rest[j]
            if a in ("-m", "--message") and j + 1 < len(rest):
                has_msg = True; j += 2
            elif a.startswith("--message="):
                has_msg = True; j += 1
            elif a in ("-a", "--all", "--allow-empty", "-q", "--quiet"):
                j += 1
            else:
                return False
        return has_msg
    if sub == "push" and allow_push:
        pos = []
        for a in rest:
            if a.startswith("-"):
                if a not in ("-u", "--set-upstream", "-q", "--quiet"):
                    return False
            else:
                if not PUSH_ARG.match(a):
                    return False
                pos.append(a)
        return len(pos) == 2 and ":" not in pos[0]
    if sub == "worktree":
        return len(rest) == 1 and rest[0] in ("list", "prune")
    if sub == "rev-parse":
        return bool(rest) and all(a in ("--abbrev-ref", "--short", "--show-toplevel", "HEAD") for a in rest)
    return False


def handoff_segment_ok(seg):
    """True only for a single safe handoff command (bare git/gh or allowlisted session.sh release)."""
    try:
        args = shlex.split(seg)
    except ValueError:
        return False
    while args and args[0].startswith("AI_SESSION=") and IDENT.match(args[0].split("=", 1)[1]):
        args = args[1:]
    if not args:
        return False
    cmd = args[0]
    if cmd == "git":
        return _git_handoff_ok(args)
    if cmd == "gh":
        if len(args) >= 4 and args[1] in ("pr", "issue") and args[2] in ("comment", "view"):
            return _gh_pr_issue_ok(args[2], args[3:])
        if len(args) >= 4 and args[1] == "api":
            return _gh_milestone_patch_ok(args[2:])
        return False
    if cmd == "bash" and len(args) == 4 and args[1].replace("\\", "/") in SESSION_SCRIPTS and args[2] == "release" and IDENT.match(args[3]):
        return True
    return False


def _split_handoff_segments(s):
    """Quote-aware splitter on unquoted &&, ;, or newline; returns None on unsafe operators/expansions."""
    segs, cur, q, i, n = [], [], None, 0, len(s)
    while i < n:
        c = s[i]
        if q == "'":
            cur.append(c)
            if c == "'":
                q = None
            i += 1
        elif q == '"':
            if c in ("$", "`"):
                return None
            if c == "\\" and i + 1 < n:
                cur.append(s[i:i + 2]); i += 2; continue
            cur.append(c)
            if c == '"':
                q = None
            i += 1
        else:
            if c == "\\" and i + 1 < n:
                cur.append(s[i:i + 2]); i += 2; continue
            if c in ("'", '"'):
                q = c; cur.append(c); i += 1
            elif c == "&" and i + 1 < n and s[i + 1] == "&":
                segs.append("".join(cur).strip()); cur = []; i += 2
            elif c in (";", "\n"):
                segs.append("".join(cur).strip()); cur = []; i += 1
            elif c in "|`<>$&*?[]{}~!#":
                return None
            else:
                cur.append(c); i += 1
    if q is not None:
        return None
    segs.append("".join(cur).strip())
    return [x for x in segs if x]


def handoff_bash_ok(command):
    """True if every unquoted segment is a safe handoff command (multiline quoted bodies allowed)."""
    if not command or not isinstance(command, str):
        return False
    segments = _split_handoff_segments(command)
    return bool(segments) and all(handoff_segment_ok(s) for s in segments)


def _repo_root(start):
    """Walks up from start to find the git repository root (.git dir or file), or None."""
    cur = os.path.realpath(start)
    if os.path.isfile(cur):
        cur = os.path.dirname(cur)
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def _handoff_file_ok(path, cwd=""):
    """True only for .ai/HANDOFF.md or .ai/STATE.md at the actual git repository root."""
    if not path or not isinstance(path, str) or not cwd or not isinstance(cwd, str):
        return False
    raw = path.replace("\\", "/")
    if ".." in [p for p in raw.split("/") if p]:
        return False
    root = _repo_root(cwd)
    if not root:
        return False
    base = os.path.normcase(root)
    target = os.path.normcase(os.path.realpath(path if os.path.isabs(path) else os.path.join(cwd, path)))
    allowed = (os.path.normcase(os.path.join(base, ".ai", "HANDOFF.md")),
               os.path.normcase(os.path.join(base, ".ai", "STATE.md")))
    return target in allowed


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


def push_ok(args, cwd):
    """Standalone `git push [-u] [-q] origin <current branch>` after a passed gate for HEAD."""
    root = _repo_root(cwd) if cwd else None
    if not root or args[:2] != ["git", "push"] or not _git_handoff_ok(args, allow_push=True):
        return False
    pos = [a for a in args[2:] if not a.startswith("-")]
    return pos[0] == "origin" and pos[1] == _git(root, "rev-parse", "--abbrev-ref", "HEAD") and gate_passed(root)


def _bash_ok(command, cwd):
    """Gate and push must each be the whole command; everything else uses the segment allowlist."""
    if not isinstance(command, str):
        return False
    cmd = command.strip()
    if cmd in GATE_CMDS:
        root = _repo_root(cwd) if cwd else None
        if not root:
            return False
        os.makedirs(os.path.join(root, ".ai", "tmp"), exist_ok=True)
        with open(os.path.join(root, ".ai", "tmp", "gate-pending"), "w", encoding="utf-8"):
            pass  # attempt marker: a gate run that crashes before logging leaves the old PASS stale
        return True
    segs = _split_handoff_segments(cmd)
    if segs and len(segs) == 1:
        try:
            args = shlex.split(segs[0])
        except ValueError:
            return False
        if args[:2] == ["git", "push"]:
            return push_ok(args, cwd)
    return handoff_bash_ok(cmd)  # denies every push, chained or via git -C


def allows_handoff(tool, inp, cwd=""):
    if not isinstance(inp, dict):
        return False
    if tool == "Bash":
        return _bash_ok(inp.get("command", ""), cwd)
    if tool in ("Write", "Edit", "MultiEdit"):
        return _handoff_file_ok(inp.get("file_path", ""), cwd)
    return False
