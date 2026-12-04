#!/usr/bin/env python3
"""sync_machine: the managed Claude settings key (autoCompactWindow) and the ~/.claude/CLAUDE.md pointer block.
Pure functions; apply and check call them. CLAUDE.md is handled as text with its newlines intact (read bytes, decode)."""
from __future__ import annotations

import re

STALE = [r"successor.{0,20}default|default.{0,20}successor", r"run /compact", r"start a fresh session"]


def _cfg(m: dict) -> dict:
    return m.get("claude_settings", {})


def managed_keys(m: dict) -> dict:
    return _cfg(m).get("managed_top_level", {})


def markers(m: dict) -> tuple[str, str]:
    return f"<!-- aiw:begin {_cfg(m)['claude_md_rule']['id']} -->", "<!-- aiw:end -->"


def merge_claude_settings(s: dict, m: dict) -> None:
    """Sets only the managed keys; every other key is left alone."""
    s.update(managed_keys(m))


def merge_claude_md(text: str, m: dict) -> str:
    """Replaces the marked block, or appends it. Bytes outside the block stay identical; CRLF if the file has any."""
    begin, end = markers(m)
    nl = "\r\n" if "\r\n" in text else "\n"
    block = begin + nl + _cfg(m)["claude_md_rule"]["text"] + nl + end
    i = text.find(begin)
    j = text.find(end, i) if i >= 0 else -1
    if j >= 0:
        return text[:i] + block + text[j + len(end):]
    return text + ("" if not text or text.endswith("\n") else nl) + block + nl


def check_claude(state: dict, m: dict) -> list[str]:
    if not _cfg(m):
        return []
    out = [f"claude-setting {k}: want {v!r}, have {state['settings'].get(k)!r}"
           for k, v in managed_keys(m).items() if state["settings"].get(k) != v]
    text = state["claude_md"]
    if merge_claude_md(text, m) != text:
        out.append("claude-md-rule: pointer block missing or altered in ~/.claude/CLAUDE.md")
    begin, end = markers(m)
    inside = False
    for n, line in enumerate(text.splitlines(), 1):
        if begin in line:
            inside = True
        if not inside and any(re.search(p, line, re.I) for p in STALE):
            out.append(f"stale-workflow-memory ~/.claude/CLAUDE.md:{n}: conflicts with session hierarchy (not edited)")
        if end in line:
            inside = False
    return out
