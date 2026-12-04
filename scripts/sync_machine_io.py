#!/usr/bin/env python3
"""Read-only IO for sync_machine: paths, config readers, git revision, secret-safe printing.
Readers keep names, urls and env-var names only; header values and env values are never stored."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preset_apply  # noqa: E402
import tools_loading  # noqa: E402

CLONE = Path(__file__).resolve().parents[1]
MANIFEST = CLONE / "presets" / "machine-manifest.json"
STATE_NAME = "ai-workflow-machine.json"
LOCAL_NAME = "ai-workflow-machine-local.json"
SECRET_KEY = re.compile(r"TOKEN|KEY|SECRET|PAT(?!H)|PASSWORD|AUTH", re.I)  # PAT(?!H): HOMEPATH is not a secret


def load_manifest(path: Path = MANIFEST) -> dict:
    return preset_apply._load_json(path)


def manifest_sha256(path: Path = MANIFEST) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hook_command(script: str, clone: Path = CLONE) -> str:
    return f'python "{clone.as_posix()}/scripts/{script}"'


_PY = re.compile(r'"([^"]*?\.py)"|\'([^\']*?\.py)\'|(\S+?\.py)(?=\s|$)')


def script_of(command: str) -> tuple[str, str] | None:
    """(normalized dir, basename) of the first .py path in a hook command, quotes and slashes ignored."""
    m = _PY.search(command or "")
    if not m:
        return None
    path = next(g for g in m.groups() if g).replace("\\", "/")
    d, _, name = path.rpartition("/")
    return tools_loading._norm_path(d) if d else "", name


def read_claude_mcp(home: Path) -> dict:
    """User-scope MCP servers from ~/.claude.json: type, url and header names only."""
    servers = tools_loading._load_json(home / ".claude.json").get("mcpServers", {})
    out = {}
    for name, cfg in servers.items():
        cfg = cfg if isinstance(cfg, dict) else {}
        out[name] = {"type": cfg.get("type"), "url": cfg.get("url"),
                     "header_names": sorted((cfg.get("headers") or {}).keys())}
    return out


def read_codex(home: Path, manifest: dict) -> dict:
    """Managed Codex MCP tables: only the managed keys the manifest names (url, env-var name)."""
    path = home / ".codex" / "config.toml"
    if not path.is_file():
        return {}
    with path.open("rb") as f:
        servers = tomllib.load(f).get("mcp_servers", {})
    want = manifest.get("mcp", {}).get("codex", {})
    return {n: {k: servers[n].get(k) for k in want[n]} for n in want if isinstance(servers.get(n), dict)}


def excluded_plugins(home: Path, manifest: dict, host: str | None = None) -> set[str]:
    """Domain plugins excluded on this PC via manifest machine_profiles (by hostname) or ~/.claude/ai-workflow-machine-local.json."""
    h = (host or socket.gethostname() or "").lower()
    profiles = {k.lower(): v for k, v in manifest.get("machine_profiles", {}).items() if isinstance(v, dict)}
    local = tools_loading._load_json(home / ".claude" / LOCAL_NAME)
    caps = set(profiles.get(h, {}).get("exclude_capabilities", [])) | set(local.get("exclude_capabilities", []))
    cap_map = manifest.get("domain_capabilities", {})
    out = set(local.get("exclude_plugins", []))
    for cap in caps:
        out.update(cap_map.get(cap, []))
    return out


def _read_upstream(skill_dir: Path) -> dict | None:
    p = skill_dir / "UPSTREAM.json"
    return tools_loading._load_json(p) if p.is_file() else None


def read_state(home: Path, manifest: dict, clone: Path = CLONE) -> dict:
    """Everything check needs, read once. No writes."""
    claude = home / ".claude"
    inv = tools_loading.collect_state(home, home)  # installed ids; home doubles as a repo with no own layer
    env_names = [s.get("bearer_token_env_var") for s in manifest.get("mcp", {}).get("codex", {}).values()]
    skills_root, packs_root = claude / "skills", claude / "skill-packs" / "plugins"
    settings = preset_apply._load_json(claude / "settings.json")
    packs = set(tools_loading._list_skill_dirs(packs_root))
    return {
        "home": home,
        "clone": clone,
        "settings": {k: settings.get(k) or {} for k in ("hooks", "enabledPlugins")}
                    | {k: settings.get(k) for k in manifest.get("claude_settings", {}).get("managed_top_level", {})},  # never env or other values
        "claude_md": md.read_bytes().decode("utf-8") if (md := claude / "CLAUDE.md").is_file() else "",
        "marketplaces": tools_loading._load_json(claude / "plugins" / "known_marketplaces.json"),
        "installed": set(inv["plugins_on"]) | set(inv["plugins_off"]),
        "excluded_plugins": excluded_plugins(home, manifest),
        "claude_mcp": read_claude_mcp(home),
        "codex": read_codex(home, manifest),
        "env_set": {n for n in env_names if n and os.environ.get(n)},
        "skills": {p.name for p in skills_root.iterdir()} if skills_root.is_dir() else set(),
        "skill_upstreams": {p.name: _read_upstream(p) for p in skills_root.iterdir() if p.is_dir()} if skills_root.is_dir() else {},
        "packs": packs,
        "agents": {p.stem: p.read_bytes() for p in (claude / "agents").glob("wf-*.md")},
        "pack_skills": {pk: {p.name: _read_upstream(p) for p in (packs_root / pk / "skills").iterdir() if p.is_dir()}
                        for pk in packs if (packs_root / pk / "skills").is_dir()},
        "vendored": set(tools_loading._list_skill_dirs(clone / "skills")),
        "binaries": {b: bool(shutil.which(b)) for b in manifest.get("binaries", {})},
        "machine": tools_loading._load_json(claude / STATE_NAME),
        "manifest_sha256": manifest_sha256(),
        "revision": read_revision(clone),
    }


def cli(args: list[str]) -> tuple[int, str]:  # the only place that runs the Claude CLI; tests pass their own runner
    exe = shutil.which("claude")
    if not exe:
        return 127, "claude CLI not found"
    r = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    return r.returncode, r.stdout if r.returncode == 0 else (r.stderr or r.stdout)


def parse_cli_json_ids(code: int, out: str, key: str = "id") -> set[str]:
    """Validate CLI JSON list output and extract string values of `key`. Fails closed on bad exit or JSON."""
    if code != 0:
        raise RuntimeError(f"CLI exited {code}: {(out or '').strip()[:200]}")
    try:
        data = json.loads(out)
    except (ValueError, TypeError) as e:
        raise RuntimeError(f"CLI did not return valid JSON: {e}") from e
    if not isinstance(data, list):
        raise RuntimeError(f"CLI JSON expected list, got {type(data).__name__}")
    ids: set[str] = set()
    for i, item in enumerate(data):
        if not isinstance(item, dict) or not isinstance(item.get(key), str) or not item[key]:
            raise RuntimeError(f"CLI JSON entry {i} missing string {key!r}")
        ids.add(item[key])
    return ids


def _git(clone: Path, *args: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(clone), *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def read_revision(clone: Path) -> dict:
    """Commits behind origin/master (no fetch), last fetch age, dirty tree."""
    behind = _git(clone, "rev-list", "--count", "HEAD..origin/master")
    git_dir = _git(clone, "rev-parse", "--git-dir")
    head = Path(clone, git_dir, "FETCH_HEAD") if git_dir else None
    age = time.time() - head.stat().st_mtime if head and head.is_file() else None
    status = _git(clone, "status", "--porcelain")
    return {"behind": int(behind) if behind else 0, "fetch_age": age, "dirty": bool(status)}


def fmt_age(seconds: float | None) -> str:
    if seconds is None:
        return "never"
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if seconds >= size:
            return f"{int(seconds // size)}{unit} ago"
    return "just now"


def redact(text: str) -> str:
    """Masks any secret-looking env value that slipped into a line. Defense only; readers never store values."""
    for k, v in os.environ.items():
        if v and len(v) >= 3 and SECRET_KEY.search(k) and v in text:
            text = text.replace(v, "***")
    return text


def emit(line: str, stream=None) -> None:
    print(redact(line), file=stream or sys.stdout)
