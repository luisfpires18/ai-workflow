#!/usr/bin/env python3
"""Claude Code PreToolUse hook for Agent (and the older Task name): blocks a general-purpose
or wf-<role> subagent call that has no `model`. Without it the subagent inherits the session's model, so Fable
steps (plan, plan revision, review consolidation, final cap review) silently run on Opus
(WORKFLOW.md "Task subagents and handoff"). Other agent types keep their own frontmatter model;
forks ignore `model`. Exit 2 blocks with the reason on stderr; any other problem allows (fail open).
Self-check: python scripts/agent-model-hook.py --test
"""
import json, sys

TOOLS = ("Agent", "Task")
CHECKED_TYPES = ("", "general-purpose", "Plan")
REASON = ("Agent call has no `model`, so it would inherit this session's model. Pass it explicitly "
          "(WORKFLOW.md \"Task subagents and handoff\"): \"fable\" for plans, plan revisions, review "
          "consolidation and the final cap review (\"opus\" if Fable is unavailable or out of usage); "
          "\"sonnet\" to implement and fix; \"opus\" for complex work; \"haiku\" for mechanical, read-only, or external CLI delegation work.")


def verdict(tool, inp):
    """Returns a block reason, or None to allow."""
    if tool not in TOOLS or not isinstance(inp, dict):
        return None
    kind = inp.get("subagent_type") or ""
    if (kind not in CHECKED_TYPES and not kind.startswith("wf-")) or inp.get("model"):
        return None
    return REASON


def main():
    try:
        data = json.load(sys.stdin)
        reason = verdict(data.get("tool_name", ""), data.get("tool_input", {}))
    except Exception:
        return 0
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


def test():
    assert verdict("Agent", {"prompt": "x"}) == REASON
    assert verdict("Agent", {"prompt": "x", "subagent_type": "general-purpose"}) == REASON
    assert verdict("Agent", {"prompt": "x", "subagent_type": "Plan"}) == REASON
    assert verdict("Task", {"prompt": "x"}) == REASON
    assert verdict("Agent", {"prompt": "x", "model": "fable"}) is None
    assert verdict("Agent", {"prompt": "x", "subagent_type": "wf-coder"}) == REASON
    assert verdict("Agent", {"prompt": "x", "subagent_type": "wf-coder", "model": "sonnet"}) is None
    assert verdict("Agent", {"prompt": "x", "subagent_type": "Explore"}) is None
    assert verdict("Agent", {"prompt": "x", "subagent_type": "fork"}) is None
    assert verdict("Bash", {"command": "ls"}) is None
    assert verdict("Agent", None) is None
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    else:
        sys.exit(main())
