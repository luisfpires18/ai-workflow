#!/usr/bin/env python3
"""Claude Code hook (UserPromptSubmit, PreToolUse): caps chat context size. Context = usage of the
last non-sidechain assistant message in the transcript (input + cache read + cache creation tokens),
so compaction resets it.

Defaults cap both percentage of window AND absolute tokens (so 1M models do not run to 300k+ and
burn cache-read quota):
- AI_ROLE=task: handoff hint at min(110k, 30% of window).
- Interactive / master: fresh-session hint at min(140k, 35% of window).
- Hard brake (PreToolUse only): blocks non-handoff tools at min(180k, 50% of window), allowing only
  writes to .ai/HANDOFF.md or .ai/STATE.md and strictly allowlisted handoff Bash commands (bare
  git/gh/bash, strict per-subcommand flags and arguments) so handoff always succeeds without
  bypassing the cap.
Overrides: AI_CONTEXT_WARN, AI_CONTEXT_STOP, AI_CONTEXT_HARD (0 disables hard block),
AI_CONTEXT_WARN_PCT, AI_CONTEXT_STOP_PCT, AI_CONTEXT_HARD_PCT, AI_CONTEXT_WINDOW. Fail open.
Self-check: python scripts/context-hook.py --test
"""
import json, os, re, shlex, sys

KNOWN_1M = ("claude-fable", "claude-opus-5", "claude-sonnet-5")
DEFAULTS = {"AI_CONTEXT_WARN": (110000, 30), "AI_CONTEXT_STOP": (140000, 35), "AI_CONTEXT_HARD": (180000, 50)}
HANDOFF_FILES = (".ai/handoff.md", ".ai/state.md")
UNSAFE_SHELL = re.compile(r"[|`<>$]|(?<!&)&(?!&)")
SAFE_PATH = re.compile(r"^[A-Za-z0-9._/@-]+$")
PUSH_ARG = re.compile(r"^[A-Za-z0-9._/-]+(?::[A-Za-z0-9._/-]+)?$")
MILESTONE_ENDPOINT = re.compile(r"^repos/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/milestones/\d+$")
SESSION_SCRIPTS = {".ai/tmp/session.sh", "scripts/session.sh"}
IDENT = re.compile(r"^[A-Za-z0-9._/-]+$")


def tokens(line):
    """(context size, model id) from one JSONL line, or None if not an assistant usage message."""
    if '"usage"' not in line:
        return None
    try:
        d = json.loads(line)
        u = d["message"]["usage"]
        if d.get("type") != "assistant" or d.get("isSidechain"):
            return None
        n = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    return (n, d["message"].get("model") or "") if n else None


def context_size(path):
    """Reads the file backwards in chunks until the last usage line; returns (size, model) or None."""
    with open(path, "rb") as f:
        pos = f.seek(0, 2)
        buf = b""
        while pos > 0:
            step = min(1 << 20, pos)
            pos -= step
            f.seek(pos)
            buf = f.read(step) + buf
            lines = buf.split(b"\n")
            for raw in reversed(lines if pos == 0 else lines[1:]):
                r = tokens(raw.decode("utf-8", errors="replace"))
                if r:
                    return r
            buf = lines[0] if pos else b""
    return None


def window(model, n, env):
    if env.get("AI_CONTEXT_WINDOW"):
        return int(env["AI_CONTEXT_WINDOW"])
    m = model.lower()
    return 1000000 if "[1m]" in m or m.startswith(KNOWN_1M) or n > 200000 else 200000


def limit(name, w, env):
    """Explicit absolute env wins, else explicit pct env, else min(default_abs, default_pct of w)."""
    if env.get(name):
        return int(env[name])
    if env.get(name + "_PCT"):
        return int(env[name + "_PCT"]) * w // 100
    cap, pct = DEFAULTS[name]
    return min(cap, pct * w // 100)


def _gh_milestone_patch_ok(rest):
    """True only when gh api has exactly one PATCH method, literal description fields, and a milestone endpoint."""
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


def decide(data, env):
    """Returns (exit code, stdout text, stderr text)."""
    try:
        r = context_size(data.get("transcript_path") or "")
    except OSError:
        r = None
    if not r:
        return 0, "", ""
    n, model = r
    w = window(model, n, env)
    warn, stop, hard = limit("AI_CONTEXT_WARN", w, env), limit("AI_CONTEXT_STOP", w, env), limit("AI_CONTEXT_HARD", w, env)
    k, pct, event = round(n / 1000), round(100 * n / w), data.get("hook_event_name", "")
    is_task = env.get("AI_ROLE") == "task"

    if hard > 0 and n >= hard and event == "PreToolUse" and not allows_handoff(data.get("tool_name", ""), data.get("tool_input")):
        if is_task:
            err = (f"Context is {k}k ({pct}%), past the {round(hard / 1000)}k cap. Only handoff actions "
                   "(git status/add/commit/push, gh pr/issue comment, .ai/HANDOFF.md, .ai/STATE.md, session.sh release) "
                   "are allowed now: commit/push WIP, post a PR handoff (Done / Left / Next / Open findings), and return.")
        else:
            err = (f"Context is {k}k ({pct}%), past the {round(hard / 1000)}k cap. Only handoff actions "
                   "(git commit/push, gh comment, milestone Run log PATCH, .ai/HANDOFF.md, .ai/STATE.md) "
                   "are allowed now: write handoff, then run /compact or start a fresh session.")
        return 2, "", err

    if n < warn:
        return 0, "", ""
    if is_task:
        msg = (f"Context is {k}k ({pct}%). Commit and push WIP, post a PR handoff comment "
               "(Done / Left / Next / Open findings), and return.")
    elif n < stop:
        return 0, "", ""
    else:
        msg = (f"Context is {k}k ({pct}%). Continue fresh: finish the current step, commit, write Done / Left / Next "
               "to .ai/HANDOFF.md (master: Milestone Run log), then start a fresh session with that brief "
               "(start_session, context fresh, initiation user_asked) and stop here. No session tool: run /compact.")
    return 0, json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": msg}}), ""


def main():
    try:
        code, out, err = decide(json.load(sys.stdin), os.environ)
    except Exception:
        return 0
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return code


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from context_hook_test import self_test
        sys.exit(self_test())
    sys.exit(main())
