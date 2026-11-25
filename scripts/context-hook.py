#!/usr/bin/env python3
"""Claude Code hook (UserPromptSubmit, PreToolUse): caps chat context size. Context = usage of the
last non-sidechain assistant message in the transcript (input + cache read + cache creation tokens),
so compaction resets it. Thresholds are a share of the model window: AI_CONTEXT_WARN_PCT (default 30)
tells Claude to commit, push, hand off on the PR and return; AI_CONTEXT_STOP_PCT (default 35) makes
PreToolUse block everything except git/gh Bash, handoff or .ai/ file writes and handoff tools.
Window = AI_CONTEXT_WINDOW, else 1,000,000 if the last message's model id has "[1m]", is a known
1M model, or usage already exceeds 200k; else 200,000. AI_CONTEXT_WARN / AI_CONTEXT_STOP (tokens)
override the percentages. AI_ROLE=master never blocks: at the stop level it is told to /compact.
Exit 2 blocks with the reason on stderr; any other problem allows (fail open).
Self-check: python scripts/context-hook.py --test
"""
import json, os, sys

WRITES = ("Write", "Edit", "MultiEdit", "NotebookEdit")
# Transcripts under ~/.claude/projects carry bare ids ("claude-opus-5-5") with no [1m] marker, and these
# families were seen above 200k. shortcut: prefix list, extend when a new 1M model ships.
KNOWN_1M = ("claude-fable", "claude-opus-5", "claude-sonnet-5")


def tokens(line):
    """(context size, model id) from one JSONL line, or None if it is not an assistant message with usage."""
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
    return (n, d["message"].get("model") or "") if n else None  # zero usage = synthetic message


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
            # lines[0] may be cut by the chunk boundary: keep it for the next round unless at file start
            for raw in reversed(lines if pos == 0 else lines[1:]):
                r = tokens(raw.decode("utf-8", errors="replace"))
                if r:
                    return r
            buf = lines[0] if pos else b""
    return None


def allowed(tool, inp):
    if "handoff" in tool.lower():
        return True
    if tool == "Bash":
        return inp.get("command", "").lstrip().startswith(("git ", "gh "))
    if tool in WRITES:
        p = (inp.get("file_path") or inp.get("notebook_path") or "").replace("\\", "/").lower()
        return "handoff" in p or ".ai/" in p
    return False


def window(model, n, env):
    if env.get("AI_CONTEXT_WINDOW"):
        return int(env["AI_CONTEXT_WINDOW"])
    m = model.lower()
    return 1000000 if "[1m]" in m or m.startswith(KNOWN_1M) or n > 200000 else 200000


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
    def limit(name, default):  # absolute tokens win over the percentage of the window
        return int(env[name]) if env.get(name) else int(env.get(name + "_PCT", default)) * w // 100

    warn, stop = limit("AI_CONTEXT_WARN", 30), limit("AI_CONTEXT_STOP", 35)
    if n < warn:
        return 0, "", ""
    k, pct, event = round(n / 1000), round(100 * n / w), data.get("hook_event_name", "")
    if env.get("AI_ROLE") == "master":
        if n < stop:
            return 0, "", ""
        msg = f"Context is {k}k ({pct}%). Run /compact now, then re-read the Milestone Run log."
    else:
        handoff = ("Commit and push the WIP, post a handoff comment on the PR with Done / Left / Next / Open findings, "
                   "and return. Do not continue in this session.")
        if n >= stop and event == "PreToolUse" and not allowed(data.get("tool_name", ""), data.get("tool_input") or {}):
            return 2, "", (f"Context is {k}k ({pct}%), past the {stop // 1000}k stop. Tools are blocked except Bash commands "
                           f"starting with `git ` or `gh `, writes or edits to paths containing `handoff` or `.ai/`, and handoff tools. {handoff}")
        msg = f"Context is {k}k ({pct}%). {handoff}"
    out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": msg}}
    return 0, json.dumps(out), ""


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
            if side:  # sidechain entry after the main one must be ignored
                f.write(json.dumps({"type": "assistant", "isSidechain": True, "message": {"model": model, "usage": {"input_tokens": side}}}) + "\n")
            f.write(json.dumps({"type": "user", "message": {"content": "hi"}}) + "\n")
        return p

    def run(path, event="PreToolUse", tool="Read", inp=None, **env):
        return decide({"transcript_path": path, "hook_event_name": event, "tool_name": tool, "tool_input": inp or {}}, env)

    # 200k window: warn 60k, stop 70k
    lo, w2, s2 = fixture("lo", 50000), fixture("w2", 66000), fixture("s2", 75000, side=190000)
    assert context_size(s2) == (75000, "claude-sonnet-4-5")
    assert run(lo, "UserPromptSubmit") == (0, "", "")
    code, out, _ = run(w2, "UserPromptSubmit")
    assert code == 0 and "Context is 66k (33%). Commit and push the WIP, post a handoff comment on the PR with Done / Left / Next / Open findings, and return." in out
    assert run(w2)[0] == 0  # warn only
    assert run(s2)[0] == 2 and run(s2, "UserPromptSubmit")[0] == 0
    # 1M window via "[1m]", known model, or usage above 200k: warn 300k, stop 350k
    m1 = fixture("m1", 250000, model="claude-sonnet-4-5[1m]")
    k1 = fixture("k1", 250000, model="claude-opus-5-5")
    u1 = fixture("u1", 320000)
    h1 = fixture("h1", 360000)
    assert run(m1, "UserPromptSubmit") == (0, "", "") and run(k1) == (0, "", "")
    assert "Context is 320k (32%)" in run(u1, "UserPromptSubmit")[1] and run(u1)[0] == 0
    assert run(h1)[0] == 2 and run(h1, "UserPromptSubmit")[0] == 0
    # allowed tools at the stop level
    assert run(h1, tool="Bash", inp={"command": "git status"})[0] == 0
    assert run(h1, tool="Bash", inp={"command": "ls"})[0] == 2
    assert run(h1, tool="Write", inp={"file_path": "C:\\x\\HANDOFF.md"})[0] == 0
    assert run(h1, tool="Edit", inp={"file_path": "/r/.ai/PROJECT.md"})[0] == 0
    assert run(h1, tool="mcp__handoff__refresh")[0] == 0
    # master never blocks; at stop it is told to compact
    assert run(u1, AI_ROLE="master") == (0, "", "")
    code, out, err = run(h1, AI_ROLE="master")
    assert code == 0 and not err and "Context is 360k (36%). Run /compact now, then re-read the Milestone Run log." in out
    # overrides: percentages, window, absolute tokens (absolute wins)
    assert run(u1, AI_CONTEXT_WARN_PCT="40")[1] == "" and run(h1, AI_CONTEXT_STOP_PCT="40")[0] == 0
    assert run(lo, AI_CONTEXT_WINDOW="100000")[0] == 2 and run(lo, AI_CONTEXT_WINDOW="1000000") == (0, "", "")
    assert run(h1, AI_CONTEXT_STOP="400000")[0] == 0 and run(lo, AI_CONTEXT_WARN="30000", AI_CONTEXT_STOP="40000")[0] == 2
    assert run(u1, AI_CONTEXT_WARN="400000", AI_CONTEXT_WARN_PCT="1") == (0, "", "")
    assert run(os.path.join(d, "missing.jsonl")) == (0, "", "")
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    else:
        sys.exit(main())
