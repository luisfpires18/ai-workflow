#!/usr/bin/env python3
"""Claude Code hook (UserPromptSubmit, PreToolUse): caps chat context size. Context = usage of the
last non-sidechain assistant message in the transcript (input + cache read + cache creation tokens),
so compaction resets it.

Defaults cap both percentage of window AND absolute tokens (so 1M models do not run to 300k+ and
burn cache-read quota):
- AI_ROLE=task: handoff hint at min(110k, 30% of window).
- Interactive / master: fresh-session hint at min(140k, 35% of window).
- Hard brake (PreToolUse only): blocks non-handoff tools at min(180k, 50% of window), allowing only
  writes to .ai/HANDOFF.md or .ai/STATE.md and safe handoff Bash commands (git status/diff/add/
  commit/push/worktree, gh pr/issue comment/view, gh api milestones PATCH, session.sh release) so
  handoff always succeeds without bypassing the cap.
Overrides: AI_CONTEXT_WARN, AI_CONTEXT_STOP, AI_CONTEXT_HARD (0 disables hard block),
AI_CONTEXT_WARN_PCT, AI_CONTEXT_STOP_PCT, AI_CONTEXT_HARD_PCT, AI_CONTEXT_WINDOW. Fail open.
Self-check: python scripts/context-hook.py --test
"""
import json, os, re, shlex, sys

KNOWN_1M = ("claude-fable", "claude-opus-5", "claude-sonnet-5")
DEFAULTS = {"AI_CONTEXT_WARN": (110000, 30), "AI_CONTEXT_STOP": (140000, 35), "AI_CONTEXT_HARD": (180000, 50)}
HANDOFF_FILES = (".ai/handoff.md", ".ai/state.md")
UNSAFE_SHELL = re.compile(r"[|`<>]|\$\(|(?<!&)&(?!&)")
GIT_HANDOFF = {"status", "diff", "add", "commit", "push", "worktree", "rev-parse"}
GIT_PUSH_BLOCKED = {"--delete", "-d", "--force", "-f", "--force-with-lease", "--mirror", "--prune"}
GH_PR_ISSUE = {"comment", "view"}
MILESTONE_ENDPOINT = re.compile(r"^repos/[^/\s]+/[^/\s]+/milestones/\d+$")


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


def handoff_segment_ok(seg):
    """True only for a single safe handoff command (git/gh handoff or session.sh release)."""
    try:
        args = shlex.split(seg)
    except ValueError:
        return False
    if not args:
        return True
    # Drop leading VAR=val env assignments (e.g. AI_SESSION=...)
    while args and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", args[0]):
        args = args[1:]
    if not args:
        return False
    cmd = os.path.basename(args[0]).lower()
    if cmd == "git":
        i = 1
        while i < len(args) and args[i] == "-C":
            i += 2
        if i >= len(args) or args[i] not in GIT_HANDOFF:
            return False
        sub, rest = args[i], args[i + 1:]
        if sub == "push":
            if any(a in GIT_PUSH_BLOCKED or a.startswith("--force-with-lease=") or a.startswith(":") for a in rest):
                return False
        if sub == "worktree":
            return bool(rest) and rest[0] in ("list", "prune")
        return True
    if cmd == "gh":
        if len(args) >= 3 and args[1] in ("pr", "issue") and args[2] in GH_PR_ISSUE:
            return True
        if len(args) >= 4 and args[1] == "api":
            rest = args[2:]
            is_patch = any(
                (rest[i] in ("-X", "--method") and i + 1 < len(rest) and rest[i + 1].upper() == "PATCH")
                or rest[i].upper() == "--METHOD=PATCH"
                for i in range(len(rest))
            )
            has_ms = any(MILESTONE_ENDPOINT.match(a) for a in rest)
            return is_patch and has_ms
        return False
    if cmd == "bash" and len(args) >= 3 and args[1].replace("\\", "/").endswith("session.sh") and args[2] == "release":
        return True
    return False


def handoff_bash_ok(command):
    """True if every && / ; / newline segment is a safe handoff command with no pipes/redirects/subshells."""
    if not command or not isinstance(command, str) or UNSAFE_SHELL.search(command):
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
    warn = limit("AI_CONTEXT_WARN", w, env)
    stop = limit("AI_CONTEXT_STOP", w, env)
    hard = limit("AI_CONTEXT_HARD", w, env)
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


def test():
    import tempfile
    d = tempfile.mkdtemp()

    def fixture(name, total, model="claude-sonnet-4-5", side=None):
        p = os.path.join(d, name)
        with open(p, "w") as f:
            f.write(json.dumps({"type": "assistant", "message": {"model": model, "usage": {"input_tokens": 1}}}) + "\n")
            f.write(json.dumps({"type": "assistant", "message": {"model": model, "usage": {
                "input_tokens": 2, "cache_read_input_tokens": total - 12, "cache_creation_input_tokens": 10}}}) + "\n")
            if side:
                f.write(json.dumps({"type": "assistant", "isSidechain": True, "message": {"model": model, "usage": {"input_tokens": side}}}) + "\n")
            f.write(json.dumps({"type": "user", "message": {"content": "hi"}}) + "\n")
        return p

    def run(path, event="PreToolUse", tool="Read", inp=None, **env):
        return decide({"transcript_path": path, "hook_event_name": event, "tool_name": tool, "tool_input": inp or {}}, env)

    T, F = {"AI_ROLE": "task"}, "Continue fresh"
    # 200k window: warn 60k, stop 70k, hard 100k
    lo, w2, s2, b2 = fixture("lo", 50000), fixture("w2", 66000), fixture("s2", 75000, side=190000), fixture("b2", 105000)
    assert context_size(s2) == (75000, "claude-sonnet-4-5")
    assert run(lo, "UserPromptSubmit", **T) == (0, "", "")
    assert "Context is 66k (33%). Commit and push WIP" in run(w2, "UserPromptSubmit", **T)[1]
    assert run(w2) == (0, "", "")
    assert F in run(s2)[1] and run(s2)[0] == 0
    assert run(b2, tool="Edit", inp={"file_path": "src/a.ts"})[0] == 2
    assert run(b2, tool="Write", inp={"file_path": "repo/.ai/HANDOFF.md"})[0] == 0
    assert run(b2, tool="Edit", inp={"file_path": "repo/.ai/STATE.md"})[0] == 0
    assert run(b2, event="UserPromptSubmit")[0] == 0  # never blocks prompt so /compact works

    # Handoff Bash allowlist vs bypass attempts
    for ok_cmd in (
        "git status",
        "git add -A && git commit -m 'wip' && git push",
        "gh pr comment 12 --body 'handoff'",
        "gh api -X PATCH repos/o/r/milestones/1 -f description=x",
        "bash .ai/tmp/session.sh release claude-20261202-1200",
    ):
        assert run(b2, tool="Bash", inp={"command": ok_cmd})[0] == 0, ok_cmd
    for bad_cmd in (
        "python -c 'open(\"src/a.ts\",\"w\").write(\"x\")'",
        "cat src/a.ts",
        "git status && python scripts/build.py",
        "git status || python scripts/build.py",
        "git status & python scripts/build.py",
        "(python scripts/build.py)",
        "git -c core.pager=python status",
        "git branch -D feat",
        "git push --delete origin feat",
        "git push -d origin feat",
        "git push origin :feat",
        "git push --force origin feat",
        "git worktree remove --force ../wt",
        "git status | cat",
        "echo x > src/a.ts",
        "git commit -m \"$(cat src/a.ts)\"",
        "gh pr merge 12",
        "gh api -X DELETE repos/o/r/milestones/1",
        "gh api repos/o/r/milestones/1",
        "gh api -X PATCH repos/o/r/issues/1 -f body=x",
        "bash .ai/tmp/session.sh claim x",
    ):
        assert run(b2, tool="Bash", inp={"command": bad_cmd})[0] == 2, bad_cmd

    # 1M window: absolute caps win (warn 110k, stop 140k, hard 180k)
    ok1 = fixture("ok1", 100000, model="claude-opus-5-5")
    w1 = fixture("w1", 120000, model="claude-sonnet-5-5")
    s1 = fixture("s1", 150000, model="claude-sonnet-4-5[1m]")
    h1 = fixture("h1", 190000, model="claude-opus-5-5")
    assert run(ok1, **T) == (0, "", "") and run(ok1) == (0, "", "")
    assert "Context is 120k (12%)" in run(w1, **T)[1] and run(w1) == (0, "", "")
    assert F in run(s1)[1] and run(s1)[0] == 0
    assert run(h1, tool="Read", **T)[0] == 2 and run(h1, tool="Bash", inp={"command": "git push"}, **T)[0] == 0
    assert run(h1, tool="Read", AI_CONTEXT_HARD="0", **T)[0] == 0

    # explicit overrides: pct and absolute (absolute wins)
    assert run(w1, AI_CONTEXT_WARN_PCT="20", **T) == (0, "", "")
    assert run(h1, AI_CONTEXT_STOP_PCT="30", AI_CONTEXT_HARD="0") == (0, "", "")
    assert run(w1, AI_CONTEXT_WARN="400000", AI_CONTEXT_WARN_PCT="1", **T) == (0, "", "")
    assert run(os.path.join(d, "missing.jsonl")) == (0, "", "")
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    else:
        sys.exit(main())
