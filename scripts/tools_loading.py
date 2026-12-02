#!/usr/bin/env python3
"""Inspect effective Claude Code tool loading for a repo and write tools_loading.md."""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import sys
import tempfile
from pathlib import Path

KNOWN_CONNECTORS: dict[str, str] = {
    "claude.ai lorevolve-woo": "https://lorevolve.com/*",
    "claude.ai Figma": "https://mcp.figma.com/*",
    "claude.ai Cloudflare": "https://mcp.cloudflare.com/*",
    "claude.ai Cloudflare Developer Platform": "https://bindings.mcp.cloudflare.com/*",
    "claude.ai Claude Docs": "https://api.anthropic.com/v1/pages/mcp*",
    "claude.ai Miro": "https://mcp.miro.com*",
    "claude.ai Gmail": "https://gmailmcp.googleapis.com/*",
    "claude.ai Google Drive": "https://drivemcp.googleapis.com/*",
    "claude.ai Google Calendar": "https://calendarmcp.googleapis.com/*",
    "claude.ai Notion": "https://mcp.notion.com/*",
}
PERSONAL_CONNECTORS = {
    "claude.ai Gmail", "claude.ai Google Drive", "claude.ai Google Calendar",
    "claude.ai Miro", "claude.ai Notion",
}
CORE_PLUGINS = {
    "ponytail@ponytail", "caveman@caveman", "context-mode@context-mode", "humanizer@humanizer",
}
CORE_MARKETPLACES = {"ai-toolkits", "token-saving-mods"}
PLUGIN_MCPS: dict[str, str] = {
    "context-mode@context-mode": "plugin:context-mode:context-mode",
    "rpgmaker-mz@rpgmaker-mz-mcp": "plugin:rpgmaker-mz:rpgmaker-mz",
    "microsoft-docs@claude-plugins-official": "plugin:microsoft-docs:microsoft-learn",
    "context7@context7-marketplace": "plugin:context7:context7",
}
CATALOG_MCPS = [
    "github", "azure", "blender", "meshy-mcp-server", "tripo", "elevenlabs",
    "godot", "godot-playtest", "unity-mcp", "unreal-mcp",
]
UNIVERSAL_MCPS = {"github"}
UNIVERSAL_SKILLS = {"code-audit", "tech-debt-audit", "stop-slop", "lp-humanizer"}


def _load_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _is_core_plugin(plugin_id: str) -> bool:
    if plugin_id in CORE_PLUGINS:
        return True
    _, _, market = plugin_id.partition("@")
    return market in CORE_MARKETPLACES


def _norm_path(p: str | Path) -> str:
    return os.path.normcase(os.path.normpath(str(p))).replace("\\", "/")


def _matches_denied(name: str, url: str, denied: list[dict]) -> bool:
    for rule in denied:
        if not isinstance(rule, dict):
            continue
        rname = rule.get("serverName")
        rurl = rule.get("serverUrl")
        if rname and rname == name:
            return True
        if rurl and url and (fnmatch.fnmatch(url, rurl) or url == rurl):
            return True
    return False


def _list_skill_dirs(root: Path) -> list[str]:
    if not root.is_dir():
        return []
    return sorted(
        d.name
        for d in root.iterdir()
        if d.is_dir() and d.name not in ("synced", ".trash") and not d.name.startswith(".")
    )


def _find_local_project_entry(claude_json: dict, repo: Path) -> dict:
    target = _norm_path(repo.resolve())
    for raw_path, cfg in claude_json.get("projects", {}).items():
        if isinstance(cfg, dict) and _norm_path(raw_path) == target:
            return cfg
    return {}


def collect_state(repo: Path, home: Path) -> dict:
    user_s = _load_json(home / ".claude" / "settings.json")
    proj_s = _load_json(repo / ".claude" / "settings.json")
    local_s = _load_json(repo / ".claude" / "settings.local.json")
    installed = _load_json(home / ".claude" / "plugins" / "installed_plugins.json").get("plugins", {})
    claude_json = _load_json(home / ".claude.json")
    proj_mcp = _load_json(repo / ".mcp.json").get("mcpServers", {})
    user_mcp = claude_json.get("mcpServers", {})
    local_entry = _find_local_project_entry(claude_json, repo)
    local_mcp = local_entry.get("mcpServers", {})

    # 1. Effective plugins (user < project < local)
    all_pids = sorted(set(installed) | set(user_s.get("enabledPlugins", {})) | set(proj_s.get("enabledPlugins", {})) | set(local_s.get("enabledPlugins", {})))
    eff_plugins: dict[str, bool] = {}
    for pid in all_pids:
        val = False
        for layer in (user_s, proj_s, local_s):
            ep = layer.get("enabledPlugins", {})
            if pid in ep:
                val = bool(ep[pid])
        eff_plugins[pid] = val
    plugins_on = [p for p, on in eff_plugins.items() if on]
    plugins_off = [p for p, on in eff_plugins.items() if not on]

    # 2. Denied MCP rules + connector toggle
    denied = [r for layer in (user_s, proj_s, local_s) for r in layer.get("deniedMcpServers", []) if isinstance(r, dict)]
    disable_ai_conn = False
    for layer in (user_s, proj_s, local_s):
        if "disableClaudeAiConnectors" in layer:
            disable_ai_conn = bool(layer["disableClaudeAiConnectors"])

    # 3. Effective MCP servers
    active_mcps: dict[str, str] = {}
    blocked_mcps: dict[str, str] = {}
    for scope, src in (("user", user_mcp), ("project", proj_mcp), ("local", local_mcp)):
        for name, cfg in sorted(src.items()):
            url = cfg.get("url", "") if isinstance(cfg, dict) else ""
            if _matches_denied(name, url, denied):
                blocked_mcps[name] = f"{scope} (denied)"
            else:
                active_mcps[name] = scope
    for pid, mcp_name in PLUGIN_MCPS.items():
        if eff_plugins.get(pid):
            active_mcps[mcp_name] = f"plugin:{pid.split('@')[0]}"
        else:
            blocked_mcps[mcp_name] = f"plugin off ({pid})"
    for name in CATALOG_MCPS:
        if name not in active_mcps and name not in blocked_mcps:
            blocked_mcps[name] = "not configured for this repo"

    # 4. Effective claude.ai connectors
    conn_on, conn_off = [], []
    for cname, curl in KNOWN_CONNECTORS.items():
        if disable_ai_conn:
            conn_off.append((cname, "disableClaudeAiConnectors"))
        elif _matches_denied(cname, curl.rstrip("*"), denied) or _matches_denied(cname, curl, denied):
            conn_off.append((cname, "deniedMcpServers"))
        else:
            conn_on.append((cname, "claude.ai"))

    # 5. Skills (user standalone + project standalone + lp-skill-packs)
    user_skills = _list_skill_dirs(home / ".claude" / "skills")
    proj_skills = _list_skill_dirs(repo / ".claude" / "skills")
    skills_on: list[tuple[str, str]] = [(s, "user (~/.claude/skills)") for s in user_skills]
    skills_on.extend((s, "project (.claude/skills)") for s in proj_skills)
    skills_off: list[tuple[str, str]] = []
    packs_root = home / ".claude" / "skill-packs" / "plugins"
    if packs_root.is_dir():
        for pack_dir in sorted(p for p in packs_root.iterdir() if p.is_dir()):
            pid = f"{pack_dir.name}@lp-skill-packs"
            pack_skills = _list_skill_dirs(pack_dir / "skills")
            if eff_plugins.get(pid):
                skills_on.extend((s, f"pack:{pack_dir.name}") for s in pack_skills)
            else:
                skills_off.extend((s, f"pack off:{pack_dir.name}") for s in pack_skills)

    # 6. Scope leaks / warnings
    warnings: list[str] = []
    if not (repo / ".claude" / "settings.json").is_file():
        warnings.append("Missing `.claude/settings.json`; repo inherits user defaults.")
    for name in sorted(user_mcp):
        if name not in UNIVERSAL_MCPS:
            warnings.append(f"User-scope MCP `{name}` in `~/.claude.json` leaks into every repo.")
    for name in sorted(set(user_mcp) & set(local_mcp)):
        if user_mcp[name] != local_mcp[name]:
            warnings.append(f"Conflicting MCP scope for `{name}` between user and local configs.")
    for pid, on in sorted(user_s.get("enabledPlugins", {}).items()):
        if on and not _is_core_plugin(pid):
            warnings.append(f"Non-core plugin `{pid}` is enabled globally in `~/.claude/settings.json`.")
    for s in user_skills:
        if s not in UNIVERSAL_SKILLS:
            warnings.append(f"Domain skill `{s}` sits in `~/.claude/skills/` and loads in every repo.")
    for cname, _ in conn_on:
        if cname in PERSONAL_CONNECTORS:
            warnings.append(f"Personal connector `{cname}` is active in this coding repo.")

    return {
        "repo": repo.name,
        "mcps_on": sorted(active_mcps.items()),
        "mcps_off": sorted(blocked_mcps.items()),
        "connectors_on": conn_on,
        "connectors_off": conn_off,
        "plugins_on": plugins_on,
        "plugins_off": plugins_off,
        "skills_on": skills_on,
        "skills_off": skills_off,
        "warnings": warnings,
    }


def render_markdown(state: dict) -> str:
    status = "CLEAN" if not state["warnings"] else f"NEEDS ATTENTION ({len(state['warnings'])} warnings)"
    lines = [
        f"# Tools loading: {state['repo']}",
        "",
        f"Status: **{status}** (generated by `ai-workflow/scripts/tools_loading.py`).",
        "",
        "## Loading",
        "",
        f"### MCP servers ({len(state['mcps_on'])})",
    ]
    lines += [f"- `{n}` ({src})" for n, src in state["mcps_on"]] or ["- None"]
    lines += ["", f"### Connectors ({len(state['connectors_on'])})"]
    lines += [f"- `{n}` ({src})" for n, src in state["connectors_on"]] or ["- None"]
    lines += ["", f"### Plugins ({len(state['plugins_on'])})"]
    lines += [f"- `{p}`" for p in state["plugins_on"]] or ["- None"]
    lines += ["", f"### Skills ({len(state['skills_on'])})"]
    lines += [f"- `{s}` ({src})" for s, src in state["skills_on"]] or ["- None"]
    lines += ["", "## Unloaded", "", f"### MCP servers ({len(state['mcps_off'])})"]
    lines += [f"- `{n}` ({why})" for n, why in state["mcps_off"]] or ["- None"]
    lines += ["", f"### Connectors ({len(state['connectors_off'])})"]
    lines += [f"- `{n}` ({why})" for n, why in state["connectors_off"]] or ["- None"]
    lines += ["", f"### Plugins ({len(state['plugins_off'])})"]
    lines += [f"- `{p}`" for p in state["plugins_off"]] or ["- None"]
    lines += ["", f"### Skills ({len(state['skills_off'])})"]
    lines += [f"- `{s}` ({why})" for s, why in state["skills_off"]] or ["- None"]
    if state["warnings"]:
        lines += ["", "## Warnings"]
        lines += [f"- {w}" for w in state["warnings"]]
    return "\n".join(lines) + "\n"


def _run_tests() -> int:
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
        # Verify leak detection
        (home / ".claude.json").write_text(json.dumps({"mcpServers": {"github": {}, "azure": {}}}), encoding="utf-8")
        st2 = collect_state(repo, home)
        assert any("azure" in w for w in st2["warnings"]), st2["warnings"]
    print("tools_loading.py: PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Inspect and write tools_loading.md for a repository.")
    ap.add_argument("--repo", default=".", help="Target repository path")
    ap.add_argument("--write", action="store_true", help="Write <repo>/tools_loading.md")
    ap.add_argument("--audit", action="store_true", help="Exit 1 if scope leaks are found")
    ap.add_argument("--test", action="store_true", help="Run self-tests")
    args = ap.parse_args()
    if args.test:
        return _run_tests()
    repo = Path(args.repo).resolve()
    state = collect_state(repo, Path.home())
    md = render_markdown(state)
    if args.write:
        out = repo / "tools_loading.md"
        out.write_text(md, encoding="utf-8", newline="\n")
        n_warn = len(state["warnings"])
        summary = "CLEAN" if not n_warn else f"{n_warn} warnings"
        print(f"Wrote {out} ({summary})")
    else:
        print(md)
    if args.audit and state["warnings"]:
        for w in state["warnings"]:
            print(f"LEAK: {w}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
