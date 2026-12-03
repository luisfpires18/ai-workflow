"""Self-tests for tools_loading.py (run via `tools_loading.py --test`)."""
import json
import tempfile
from pathlib import Path

from tools_loading import KNOWN_CONNECTORS, collect_state, render_markdown


def self_test() -> int:
    with tempfile.TemporaryDirectory() as td:
        home = Path(td) / "home"
        repo = Path(td) / "woo-rts"
        (home / ".claude" / "skills" / "code-audit").mkdir(parents=True)
        (home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "game-review").mkdir(parents=True)
        (home / ".claude" / "skill-packs" / "plugins" / "godot-skills" / "skills" / "godot-genre-rts").mkdir(parents=True)
        (home / ".claude" / "settings.json").write_text(json.dumps({
            "enabledPlugins": {"ponytail@ponytail": True, "game-skills@lp-skill-packs": False, "godot-skills@lp-skill-packs": False}
        }), encoding="utf-8")
        (home / ".claude.json").write_text(json.dumps({"mcpServers": {"github": {"type": "http", "url": "https://api.githubcopilot.com/mcp/"}}}), encoding="utf-8")
        (home / ".claude" / "agents").mkdir(parents=True)
        (home / ".claude" / "agents" / "wf-coder.md").write_text("x", encoding="utf-8")
        (home / ".claude" / "agents" / "mine.md").write_text("x", encoding="utf-8")
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text(json.dumps({
            "enabledPlugins": {"ponytail@ponytail": True, "game-skills@lp-skill-packs": True, "godot-skills@lp-skill-packs": False},
            "deniedMcpServers": [{"serverUrl": u} for k, u in KNOWN_CONNECTORS.items() if "lorevolve" not in k],
        }), encoding="utf-8")
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {"blender": {"command": "uvx"}}}), encoding="utf-8")
        st = collect_state(repo, home)
        assert not st["warnings"], f"unexpected warnings: {st['warnings']}"
        assert ("blender", "project") in st["mcps_on"]
        assert ("azure", "not configured for this repo") in st["mcps_off"]
        assert [c for c, _ in st["connectors_on"]] == ["claude.ai lorevolve-woo"]
        assert ("game-review", "pack:game-skills") in st["skills_on"]
        assert ("godot-genre-rts", "pack off:godot-skills") in st["skills_off"]
        md = render_markdown(st)
        assert "Status: **CLEAN**" in md and "## Unloaded" in md
        assert st["agents"] == ["wf-coder"] and "### Agents (1)" in md and "ENABLE_TOOL_SEARCH: `" in md
        # Verify leak detection
        (home / ".claude.json").write_text(json.dumps({"mcpServers": {"github": {}, "azure": {}}}), encoding="utf-8")
        st2 = collect_state(repo, home)
        assert any("azure" in w for w in st2["warnings"]), st2["warnings"]
    print("tools_loading.py: PASS")
    return 0
