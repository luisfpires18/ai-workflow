#!/usr/bin/env python3
"""Apply an ai-workflow preset and optional overlays to a target repository."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools_loading  # noqa: E402

ALL_CONNECTOR_URLS = list(tools_loading.KNOWN_CONNECTORS.values())


def _load_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def apply_preset(
    presets_root: Path,
    repo: Path,
    preset: str,
    overlays: list[str],
    *,
    strict: bool = False,
    write_report: bool = True,
    home: Path | None = None,
) -> None:
    preset_dir = presets_root / preset
    if not (preset_dir / ".claude" / "settings.json").is_file():
        raise ValueError(f"Unknown preset: {preset}")

    preset_settings = _load_json(preset_dir / ".claude" / "settings.json")
    preset_mcp = _load_json(preset_dir / ".mcp.json")

    settings_path = repo / ".claude" / "settings.json"
    target = _load_json(settings_path)
    plugins = target.setdefault("enabledPlugins", {})
    for name, on in preset_settings.get("enabledPlugins", {}).items():
        if strict or on or name not in plugins:
            plugins[name] = on

    # Connector controls from preset
    if "disableClaudeAiConnectors" in preset_settings:
        target["disableClaudeAiConnectors"] = preset_settings["disableClaudeAiConnectors"]
        target.pop("deniedMcpServers", None)
    elif "deniedMcpServers" in preset_settings:
        target.pop("disableClaudeAiConnectors", None)
        target["deniedMcpServers"] = list(preset_settings["deniedMcpServers"])

    # MCP servers from preset
    mcp_path = repo / ".mcp.json"
    target_mcp = _load_json(mcp_path)
    servers = target_mcp.setdefault("mcpServers", {})
    for name, cfg in preset_mcp.get("mcpServers", {}).items():
        servers[name] = cfg

    # Apply composable overlays
    for ov_name in overlays:
        ov_path = presets_root / "overlays" / f"{ov_name}.json"
        if not ov_path.is_file():
            raise ValueError(f"Unknown overlay: {ov_name}")
        ov = _load_json(ov_path)
        for name, on in ov.get("enabledPlugins", {}).items():
            plugins[name] = on
        for name, cfg in ov.get("mcpServers", {}).items():
            servers[name] = cfg
        if ov.get("disableClaudeAiConnectors") is False and target.get("disableClaudeAiConnectors") is True:
            target.pop("disableClaudeAiConnectors", None)
            target["deniedMcpServers"] = [{"serverUrl": u} for u in ALL_CONNECTOR_URLS]
        allow_urls = set(ov.get("allowConnectorUrls", []))
        if allow_urls and "deniedMcpServers" in target:
            target["deniedMcpServers"] = [
                r for r in target["deniedMcpServers"] if r.get("serverUrl") not in allow_urls
            ]

    _write_json(settings_path, target)
    if servers or mcp_path.is_file():
        _write_json(mcp_path, target_mcp)

    if write_report:
        state = tools_loading.collect_state(repo, home or Path.home())
        (repo / "tools_loading.md").write_text(
            tools_loading.render_markdown(state), encoding="utf-8", newline="\n"
        )


def _run_tests() -> int:
    presets_root = Path(__file__).resolve().parent.parent / "presets"
    with tempfile.TemporaryDirectory() as td:
        home = Path(td) / "home"
        (home / ".claude" / "skills" / "code-audit").mkdir(parents=True)
        (home / ".claude" / "settings.json").write_text(json.dumps({"enabledPlugins": {"ponytail@ponytail": True}}), encoding="utf-8")
        (home / ".claude.json").write_text(json.dumps({"mcpServers": {"github": {}}}), encoding="utf-8")

        # 1. Web + cloudflare + azure + lorevolve
        lore = Path(td) / "lorevolve"
        lore.mkdir()
        apply_preset(presets_root, lore, "web", ["cloudflare", "azure", "lorevolve"], strict=True, home=home)
        s = _load_json(lore / ".claude" / "settings.json")
        m = _load_json(lore / ".mcp.json")
        assert s["enabledPlugins"]["microsoft-docs@claude-plugins-official"] is True
        assert "azure" in m["mcpServers"]
        denied_urls = {r["serverUrl"] for r in s["deniedMcpServers"]}
        assert "https://mcp.cloudflare.com/*" not in denied_urls
        assert "https://lorevolve.com/*" not in denied_urls
        assert "https://gmailmcp.googleapis.com/*" in denied_urls
        assert (lore / "tools_loading.md").is_file()

        # 2. Base + claude-docs
        aiw = Path(td) / "ai-workflow"
        aiw.mkdir()
        apply_preset(presets_root, aiw, "base", ["claude-docs"], strict=True, home=home)
        s2 = _load_json(aiw / ".claude" / "settings.json")
        assert "disableClaudeAiConnectors" not in s2
        denied2 = {r["serverUrl"] for r in s2["deniedMcpServers"]}
        assert "https://api.anthropic.com/v1/pages/mcp*" not in denied2
        assert "https://lorevolve.com/*" in denied2

        # 3. RPG Maker includes blender/meshy/tripo
        rpg = Path(td) / "rpg_woo"
        rpg.mkdir()
        apply_preset(presets_root, rpg, "rpgmaker", [], strict=True, home=home)
        m3 = _load_json(rpg / ".mcp.json")
        assert {"blender", "meshy-mcp-server", "tripo", "elevenlabs"} <= set(m3["mcpServers"])
    print("preset_apply.py: PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Apply an ai-workflow preset and overlays to a repo.")
    ap.add_argument("--preset", help="Preset name (base, unity, godot, unreal, rpgmaker, web)")
    ap.add_argument("--overlays", default="", help="Comma-separated overlays (azure,cloudflare,lorevolve,claude-docs,pixijs)")
    ap.add_argument("--repo", default=".", help="Target repository path")
    ap.add_argument("--strict", action="store_true", help="Force preset false entries too (cleans stale true entries)")
    ap.add_argument("--no-report", action="store_true", help="Skip generating tools_loading.md")
    ap.add_argument("--test", action="store_true", help="Run self-tests")
    args = ap.parse_args()
    if args.test:
        return _run_tests()
    if not args.preset:
        ap.error("--preset is required unless --test is given")
    overlays = [o.strip() for o in args.overlays.split(",") if o.strip()]
    presets_root = Path(__file__).resolve().parent.parent / "presets"
    apply_preset(presets_root, Path(args.repo).resolve(), args.preset, overlays, strict=args.strict, write_report=not args.no_report)
    print(f"Applied preset '{args.preset}' (overlays: {overlays or 'none'}) to {Path(args.repo).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
