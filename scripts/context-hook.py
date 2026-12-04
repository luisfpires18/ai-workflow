#!/usr/bin/env python3
"""Claude Code hook (UserPromptSubmit, PreToolUse): caps chat context size. Context = usage of the
last non-sidechain assistant message in the transcript (input + cache read + cache creation tokens),
so compaction resets it.

Defaults cap both percentage of window AND absolute tokens (so 1M models do not run to 300k+ and
burn cache-read quota):
- AI_ROLE=task: handoff hint at min(110k, 30% of window).
- Interactive / master: fresh-session hint at min(140k, 35% of window).
- Hard brake (PreToolUse only): blocks non-handoff tools at min(180k, 50% of window), allowing only
  the strict handoff tools and commands in context_handoff.py so handoff always succeeds without
  bypassing the cap.
Subagent calls (payload has agent_id) measure the child transcript
<dirname(transcript_path)>/<session_id>/subagents/agent-<agent_id>.jsonl (all sidechain lines) and
default to role task; a missing or unsafe child path fails open (never the parent's size).
Roles (AI_ROLE): task, master, mechanical, planning, implementation, complex, consolidation. Every role
default equals today's caps (the issue's per-role targets are unproven hypotheses).
Overrides, first wins: AI_CONTEXT_<WARN|STOP|HARD>_<ROLE>, ..._<ROLE>_PCT, AI_CONTEXT_<WARN|STOP|HARD>
(HARD=0 disables the hard block), AI_CONTEXT_<...>_PCT, then the default. AI_CONTEXT_WINDOW. Fail open.
Self-check: python scripts/context-hook.py --test
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from context_handoff import allows_handoff

KNOWN_1M = ("claude-fable", "claude-opus-5", "claude-sonnet-5")
TASK_ROLES = {"task", "mechanical", "planning", "implementation", "complex", "consolidation"}
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]+$")
DEFAULTS = {"AI_CONTEXT_WARN": (110000, 30), "AI_CONTEXT_STOP": (140000, 35), "AI_CONTEXT_HARD": (180000, 50)}


def tokens(line, side=False):
    """(context size, model id) from one JSONL line, or None if not an assistant usage message.
    side=True reads a subagent transcript, where every line is a sidechain line."""
    if '"usage"' not in line:
        return None
    try:
        d = json.loads(line)
        u = d["message"]["usage"]
        if d.get("type") != "assistant" or (d.get("isSidechain") and not side):
            return None
        n = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    return (n, d["message"].get("model") or "") if n else None


def context_size(path, side=False):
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
                r = tokens(raw.decode("utf-8", errors="replace"), side)
                if r:
                    return r
            buf = lines[0] if pos else b""
    return None


def window(model, n, env):
    if env.get("AI_CONTEXT_WINDOW"):
        return int(env["AI_CONTEXT_WINDOW"])
    m = model.lower()
    return 1000000 if "[1m]" in m or m.startswith(KNOWN_1M) or n > 200000 else 200000


def transcript_for(data):
    """(path, side) to measure: the child transcript for a subagent call, else the session transcript."""
    tp, aid = data.get("transcript_path") or "", data.get("agent_id")
    if not aid:
        return tp, False
    sid = data.get("session_id") or ""
    if not tp or not SAFE_ID.match(str(aid)) or not SAFE_ID.match(sid):
        return "", True
    return os.path.join(os.path.dirname(tp), sid, "subagents", f"agent-{aid}.jsonl"), True


def limit(name, w, env, role=""):
    """Role env (abs, then pct) wins, then generic abs, generic pct, else min(default_abs, default_pct of w)."""
    key = f"{name}_{role.upper()}" if SAFE_ID.match(role) else ""
    if key and env.get(key):
        return int(env[key])
    if key and env.get(key + "_PCT"):
        return int(env[key + "_PCT"]) * w // 100
    if env.get(name):
        return int(env[name])
    if env.get(name + "_PCT"):
        return int(env[name + "_PCT"]) * w // 100
    cap, pct = DEFAULTS[name]
    return min(cap, pct * w // 100)


def decide(data, env):
    """Returns (exit code, stdout text, stderr text)."""
    try:
        path, side = transcript_for(data)
        r = context_size(path, side) if path else None
    except OSError:
        r = None
    if not r:
        return 0, "", ""
    n, model = r
    w = window(model, n, env)
    role = env.get("AI_ROLE") or ("task" if data.get("agent_id") else "")
    warn, stop, hard = (limit(x, w, env, role) for x in ("AI_CONTEXT_WARN", "AI_CONTEXT_STOP", "AI_CONTEXT_HARD"))
    k, pct, event = round(n / 1000), round(100 * n / w), data.get("hook_event_name", "")
    is_task = role in TASK_ROLES

    if hard > 0 and n >= hard and event == "PreToolUse" and not allows_handoff(data.get("tool_name", ""), data.get("tool_input"), data.get("cwd", "")):
        if is_task:
            err = (f"Context is {k}k ({pct}%), past the {round(hard / 1000)}k cap. Only handoff actions "
                   "(git status/add/commit, python .ai/tmp/gate.py alone, then git push origin <branch> alone if it passed, "
                   "gh pr/issue comment, .ai/HANDOFF.md, .ai/STATE.md, session.sh release) are allowed now. Commit WIP, gate, "
                   "push only on PASS (else keep the local commit and record its SHA), post a PR handoff "
                   "(Done / Left / Next / Open findings / Issue-PR / Checkpoint), and return.")
        else:
            err = (f"Context is {k}k ({pct}%), past the {round(hard / 1000)}k cap. Only handoff actions "
                   "(git commit, python .ai/tmp/gate.py alone, git push origin <branch> alone after a gate PASS, gh comment, "
                   "milestone Run log PATCH, .ai/HANDOFF.md, .ai/STATE.md, start_session and the ToolSearch "
                   "select:mcp__ccd_session__start_session that loads it) are allowed now: write handoff "
                   "(Done / Left / Next / Open findings / Issue-PR / Checkpoint) to .ai/HANDOFF.md, then start your "
                   "successor with start_session (context fresh, brief points to .ai/HANDOFF.md) and stop here.")
        return 2, "", err

    if n < warn:
        return 0, "", ""
    if is_task:
        msg = (f"Context is {k}k ({pct}%). Commit and push WIP, post a PR handoff comment "
               "(Done / Left / Next / Open findings / Issue-PR / Checkpoint), and return.")
    elif n < stop:
        return 0, "", ""
    else:
        msg = (f"Context is {k}k ({pct}%). Native auto-compaction will run; finish the current step, commit, and write a "
               "handoff in the six-field format from WORKFLOW.md:133 (Done / Left / Next / Open findings / Issue-PR / "
               "Checkpoint = branch, commit SHA, pushed or local, gate result) to .ai/HANDOFF.md (master: Milestone Run log).")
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
        from context_hook_test import self_test
        from context_hook_compact_test import compact_test
        sys.exit(self_test() or compact_test())
    sys.exit(main())
