#!/usr/bin/env python3
"""Claude Code hook (UserPromptSubmit, PreToolUse): caps chat context size. Context = usage of the
last assistant message in the transcript (input + cache read + cache creation tokens).
At AI_CONTEXT_WARN (default 300000) it tells Claude to wrap up and hand off; at AI_CONTEXT_STOP
(default 350000) PreToolUse blocks everything except git/gh Bash, handoff or .ai/ file writes and
handoff tools. Exit 2 blocks with the reason on stderr; any other problem allows (fail open).
Self-check: python scripts/context-hook.py --test
"""
import json, os, sys

WRITES = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def tokens(line):
    """Context size from one JSONL line, or None if it is not an assistant message with usage."""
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
    return n or None  # zero usage = synthetic message


def context_size(path):
    """Reads the file backwards in chunks until the last usage line is found."""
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
                n = tokens(raw.decode("utf-8", errors="replace"))
                if n:
                    return n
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


def decide(data, warn, stop):
    """Returns (exit code, stdout text, stderr text)."""
    try:
        n = context_size(data.get("transcript_path") or "")
    except OSError:
        n = None
    if not n or n < warn:
        return 0, "", ""
    k = round(n / 1000)
    event = data.get("hook_event_name", "")
    if n >= stop and event == "PreToolUse" and not allowed(data.get("tool_name", ""), data.get("tool_input") or {}):
        return 2, "", (f"Context is {k}k tokens, past the {stop // 1000}k stop. Tools are blocked except Bash commands starting with "
                       "`git ` or `gh `, writes or edits to paths containing `handoff` or `.ai/`, and handoff tools. "
                       "Commit, push, write the handoff (PR comment or handoff file), then continue in a fresh session.")
    msg = f"Context is {k}k tokens. Wrap up: commit, push, and write a handoff (PR comment or handoff file); continue in a fresh session."
    out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": msg}}
    return 0, json.dumps(out), ""


def main():
    try:
        warn = int(os.environ.get("AI_CONTEXT_WARN", 300000))
        stop = int(os.environ.get("AI_CONTEXT_STOP", 350000))
        code, out, err = decide(json.load(sys.stdin), warn, stop)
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

    def fixture(name, total):
        p = os.path.join(d, name)
        with open(p, "w") as f:
            f.write(json.dumps({"type": "assistant", "message": {"usage": {"input_tokens": 1, "cache_read_input_tokens": 1}}}) + "\n")
            f.write(json.dumps({"type": "assistant", "message": {"usage": {
                "input_tokens": 2, "cache_read_input_tokens": total - 12, "cache_creation_input_tokens": 10}}}) + "\n")
            f.write(json.dumps({"type": "user", "message": {"content": "hi"}}) + "\n")
        return p

    def run(path, event, tool="Read", inp=None):
        return decide({"transcript_path": path, "hook_event_name": event, "tool_name": tool, "tool_input": inp or {}}, 300000, 350000)

    low, mid, high = fixture("low.jsonl", 100000), fixture("mid.jsonl", 320000), fixture("high.jsonl", 360000)
    assert context_size(high) == 360000
    assert run(low, "UserPromptSubmit") == (0, "", "")
    code, out, _ = run(mid, "UserPromptSubmit")
    assert code == 0 and "Context is 320k tokens. Wrap up" in out
    assert run(mid, "PreToolUse")[0] == 0  # warn only
    assert run(high, "PreToolUse")[0] == 2
    assert run(high, "UserPromptSubmit")[0] == 0
    assert run(high, "PreToolUse", "Bash", {"command": "git status"})[0] == 0
    assert run(high, "PreToolUse", "Bash", {"command": "ls"})[0] == 2
    assert run(high, "PreToolUse", "Write", {"file_path": "C:\\x\\HANDOFF.md"})[0] == 0
    assert run(high, "PreToolUse", "Edit", {"file_path": "/r/.ai/PROJECT.md"})[0] == 0
    assert run(high, "PreToolUse", "mcp__handoff__refresh")[0] == 0
    assert run(os.path.join(d, "missing.jsonl"), "PreToolUse") == (0, "", "")
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    else:
        sys.exit(main())
