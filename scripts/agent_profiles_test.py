#!/usr/bin/env python3
"""Checks agents/wf-*.md profiles against the manifest (AIW-088). Exit 1 on the first bad profile."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READ_ONLY = {"wf-reviewer", "wf-tester"}


def frontmatter(text: str) -> dict:
    lines = text.splitlines()
    assert lines[0] == "---", "no frontmatter"
    end = lines.index("---", 1)
    out: dict = {}
    for line in lines[1:end]:
        if line.startswith("  - "):
            out[key].append(line[4:].strip())
        else:
            key, _, val = line.partition(":")
            out[key] = val.strip() or []
    return out


def main() -> int:
    names = json.loads((ROOT / "presets" / "machine-manifest.json").read_text(encoding="utf-8"))["agents"]
    files = sorted((ROOT / "agents").glob("wf-*.md"))
    assert sorted(names) == sorted(f.stem for f in files), (names, [f.stem for f in files])
    for f in files:
        text = f.read_text(encoding="utf-8")
        fm = frontmatter(text)
        tools = {t.strip() for t in fm.get("tools", "").split(",") if t.strip()}
        assert fm.get("name") == f.stem, f"{f.name}: name"
        assert fm.get("model") in {"opus", "sonnet", "haiku"}, f"{f.name}: model"
        assert tools and "ToolSearch" in tools, f"{f.name}: tools"
        assert "Skill" not in tools, f"{f.name}: Skill costs about 11k per dispatch (F9); preload via skills:"
        assert "tool or skill you need is missing" in text, f"{f.name}: no missing-skill stop (F10)"
        assert len(text.splitlines()) < 40, f"{f.name}: over 40 lines"
        if f.stem in READ_ONLY:
            assert not tools & {"Edit", "Write"}, f"{f.name}: read-only role has edit tools"
        if f.stem == "wf-reviewer":
            assert "Bash" not in tools, "wf-reviewer: no Bash (REVIEW.md Backup 2)"
    print(f"agent_profiles_test: {len(files)}/{len(files)} ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
