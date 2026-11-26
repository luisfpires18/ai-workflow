#!/usr/bin/env python3
"""Claude Code hook (UserPromptSubmit, PreToolUse): caps chat context size. Context = usage of the
last non-sidechain assistant message in the transcript (input + cache read + cache creation tokens),
so compaction resets it. Thresholds are a share of the model window: AI_CONTEXT_WARN_PCT (default 30)
tells AI_ROLE=task to commit, push, hand off on the PR and return; AI_CONTEXT_STOP_PCT (default 35)
tells any other chat to hand off and continue in a fresh session. Never blocks.
Window = AI_CONTEXT_WINDOW, else 1,000,000 if the last message's model id has "[1m]", is a known
1M model, or usage already exceeds 200k; else 200,000. AI_CONTEXT_WARN / AI_CONTEXT_STOP (tokens)
override the percentages. Any problem allows (fail open).
Self-check: python scripts/context-hook.py --test
"""
import json, os, sys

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
    if env.get("AI_ROLE") == "task":  # milestone loop or master starts the next fresh session
        msg = (f"Context is {k}k ({pct}%). Commit and push the WIP, post a handoff comment on the PR with "
               "Done / Left / Next / Open findings, and return.")
    elif n < stop:
        return 0, "", ""
    else:  # interactive chat or master: never stop the work, move it to a fresh session
        msg = (f"Context is {k}k ({pct}%). Continue fresh: finish the current step, commit, write Done / Left / Next "
               "to .ai/HANDOFF.md (master: the Milestone Run log), then start a fresh session with that as its brief "
               "(start_session, context fresh, initiation user_asked) and stop here. No session tool: run /compact.")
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

    T, F = {"AI_ROLE": "task"}, "Continue fresh"
    # 200k window: warn 60k, stop 70k
    lo, w2, s2 = fixture("lo", 50000), fixture("w2", 66000), fixture("s2", 75000, side=190000)
    assert context_size(s2) == (75000, "claude-sonnet-4-5")
    assert run(lo, "UserPromptSubmit", **T) == (0, "", "")
    code, out, _ = run(w2, "UserPromptSubmit", **T)
    assert code == 0 and "Context is 66k (33%). Commit and push the WIP" in out
    assert run(w2) == (0, "", "")  # interactive: silent until stop
    assert F in run(s2)[1] and run(s2)[0] == 0
    # 1M window via "[1m]", known model, or usage above 200k: warn 300k, stop 350k
    m1 = fixture("m1", 250000, model="claude-sonnet-4-5[1m]")
    k1 = fixture("k1", 250000, model="claude-opus-5-5")
    u1, h1 = fixture("u1", 320000), fixture("h1", 360000)
    assert run(m1, **T) == (0, "", "") and run(k1, **T) == (0, "", "")
    assert "Context is 320k (32%)" in run(u1, **T)[1]
    for role in ({}, {"AI_ROLE": "master"}):
        assert run(u1, **role) == (0, "", "")
        code, out, err = run(h1, tool="Bash", inp={"command": "ls"}, **role)
        assert code == 0 and not err and "Context is 360k (36%). Continue fresh" in out
    # overrides: percentages, window, absolute tokens (absolute wins)
    assert run(u1, AI_CONTEXT_WARN_PCT="40", **T)[1] == "" and run(h1, AI_CONTEXT_STOP_PCT="40") == (0, "", "")
    assert F in run(lo, AI_CONTEXT_WINDOW="100000")[1] and run(lo, AI_CONTEXT_WINDOW="1000000") == (0, "", "")
    assert run(h1, AI_CONTEXT_STOP="400000") == (0, "", "") and F in run(lo, AI_CONTEXT_WARN="30000", AI_CONTEXT_STOP="40000")[1]
    assert run(u1, AI_CONTEXT_WARN="400000", AI_CONTEXT_WARN_PCT="1", **T) == (0, "", "")
    assert run(os.path.join(d, "missing.jsonl")) == (0, "", "")
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    else:
        sys.exit(main())
