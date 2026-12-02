#!/usr/bin/env python3
"""Strict handoff tool allowlist used by scripts/context-hook.py at the hard context cap."""
import re, shlex

HANDOFF_FILES = (".ai/handoff.md", ".ai/state.md")
UNSAFE_SHELL = re.compile(r"[|`<>$]|(?<!&)&(?!&)")
SAFE_PATH = re.compile(r"^[A-Za-z0-9._/@-]+$")
PUSH_ARG = re.compile(r"^[A-Za-z0-9._/-]+(?::[A-Za-z0-9._/-]+)?$")
MILESTONE_ENDPOINT = re.compile(r"^repos/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/milestones/\d+$")
SESSION_SCRIPTS = {".ai/tmp/session.sh", "scripts/session.sh"}
IDENT = re.compile(r"^[A-Za-z0-9._/-]+$")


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


def _git_handoff_ok(args):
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
    if sub == "push":
        return all((a in ("-u", "--set-upstream", "-q", "--quiet")) if a.startswith("-") else bool(PUSH_ARG.match(a)) for a in rest)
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


def _has_unquoted_expansion(s):
    """True if s has unclosed quotes or unquoted glob/brace/tilde/history chars (* ? [ ] { } ~ !)."""
    q, i = None, 0
    while i < len(s):
        c = s[i]
        if q == "'":
            if c == "'":
                q = None
        elif q == '"':
            if c == "\\" and i + 1 < len(s):
                i += 1
            elif c == '"':
                q = None
        else:
            if c == "\\" and i + 1 < len(s):
                i += 1
            elif c in ("'", '"'):
                q = c
            elif c in "*?[]{}~!":
                return True
        i += 1
    return q is not None


def handoff_bash_ok(command):
    """True if every && / ; / newline segment is a safe handoff command with no pipes/redirects/expansions."""
    if not command or not isinstance(command, str) or UNSAFE_SHELL.search(command) or _has_unquoted_expansion(command):
        return False
    segments = [s.strip() for s in re.split(r"&&|;|\n", command) if s.strip()]
    return bool(segments) and all(handoff_segment_ok(s) for s in segments)


def allows_handoff(tool, inp):
    if not isinstance(inp, dict):
        return False
    if tool == "Bash":
        return handoff_bash_ok(inp.get("command", ""))
    if tool in ("Write", "Edit", "MultiEdit"):
        p = (inp.get("file_path") or "").replace("\\", "/").lower()
        return any(p.endswith(h) for h in HANDOFF_FILES)
    return False
