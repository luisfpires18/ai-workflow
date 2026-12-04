#!/usr/bin/env python3
"""Self-tests for sync_machine check, fixtures 1-5 and 8 (temp HOME; check never writes).
Apply-side fixtures live in sync_machine_safety_test.py. Run: python scripts/sync_machine.py --test"""
from __future__ import annotations

import contextlib
import hashlib
import io as stdio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_skill_packs as bsp  # noqa: E402
import sync_machine  # noqa: E402
import sync_machine_check as chk  # noqa: E402
import sync_machine_claude as cl  # noqa: E402
import sync_machine_io as io  # noqa: E402

M = io.load_manifest()


def _w(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data, indent=2), encoding="utf-8")


def _src(spec: dict, home: Path) -> dict:
    if "github" in spec:
        return {"source": "github", "repo": spec["github"]}
    if "git" in spec:
        return {"source": "git", "url": spec["git"]}
    if "directory" in spec:
        return {"source": "directory", "path": spec["directory"].replace("${HOME}", str(home))}
    return {}


def make_clean(root: Path) -> tuple[Path, Path]:
    """A temp HOME and fake clone that match the manifest exactly. Returns (home, clone)."""
    home, clone = root / "home", root / "clone"
    for s in ("code-audit", "stop-slop"):
        (clone / "skills" / s).mkdir(parents=True)
    hooks: dict = {}
    for h in M["hooks"]:
        block = next((b for b in hooks.setdefault(h["event"], []) if b["matcher"] == h["matcher"]), None)
        if block is None:
            block = {"matcher": h["matcher"], "hooks": []}
            hooks[h["event"]].append(block)
        block["hooks"].append({"type": "command", "command": io.hook_command(h["script"], clone), "timeout": h["timeout"]})
    p = M["plugins"]
    enabled = {x: True for x in p["core_on"]} | {x: False for x in p["domain_off"]}
    _w(home / ".claude" / "settings.json", {"hooks": hooks, "enabledPlugins": enabled, **M["claude_settings"]["managed_top_level"]})
    _w(home / ".claude" / "CLAUDE.md", cl.merge_claude_md("", M))
    _w(home / ".claude" / "plugins" / "installed_plugins.json",
       {"version": 2, "plugins": {x: [{"scope": "user"}] for x in enabled}})
    _w(home / ".claude" / "plugins" / "known_marketplaces.json",
       {n: {"source": _src(s, home)} for n, s in M["marketplaces"].items()})
    for s in M["skills"]["universal"]:
        (home / ".claude" / "skills" / s).mkdir(parents=True)
        if s in M.get("skill_sources", {}):
            _w(home / ".claude" / "skills" / s / "UPSTREAM.json", M["skill_sources"][s])
    for pack in M["skills"]["packs"]:
        (home / ".claude" / "skill-packs" / "plugins" / pack / "skills" / "x").mkdir(parents=True)
        for name in bsp.PACKS[pack][1]:
            sd = home / ".claude" / "skill-packs" / "plugins" / pack / "skills" / name
            sd.mkdir(parents=True, exist_ok=True)
            if name in M.get("skill_sources", {}):
                _w(sd / "UPSTREAM.json", M["skill_sources"][name])
            elif name not in M.get("unverified_skills", []):
                (clone / "skills" / name).mkdir(parents=True, exist_ok=True)
    for a in M["agents"]:
        for root_ in (clone / "agents", home / ".claude" / "agents"):
            root_.mkdir(parents=True, exist_ok=True)
            (root_ / f"{a}.md").write_text(f"---\nname: {a}\n---\n", encoding="utf-8")
    gh = M["mcp"]["claude_user"]["github"]
    _w(home / ".claude.json", {"mcpServers": {"github": {"type": gh["type"], "url": gh["url"],
                                                          "headers": {"Authorization": "Bearer xyz"}}}})
    cx = M["mcp"]["codex"]["github-projects"]
    _w(home / ".codex" / "config.toml", '[mcp_servers.node_repl]\ncommand = "node"\n\n[mcp_servers.github-projects]\n'
       f'url = "{cx["url"]}"\nbearer_token_env_var = "{cx["bearer_token_env_var"]}"\n')
    _w(home / ".claude" / io.STATE_NAME, {"manifest_sha256": io.manifest_sha256(), "clone": clone.as_posix()})
    return home, clone


def state_of(home: Path, clone: Path, **over) -> dict:
    st = io.read_state(home, M, clone)
    st.update(binaries={b: True for b in M["binaries"]}, env_set={"WOO_GITHUB_MCP_PAT"},
              revision={"behind": 0, "fetch_age": None, "dirty": False})
    st.update(over)
    return st


def tree_hash(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        h.update(p.as_posix().encode())
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()


def run_cli(home: Path, clone: Path, **kw) -> tuple[int, str]:
    out = stdio.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = sync_machine.run_check(home, clone=clone, **kw)
    return code, out.getvalue()


def _kinds(lines: list[str]) -> list[str]:
    return [x.split(" ")[0].rstrip(":") for x in lines]


def t_clean(root: Path) -> None:
    home, clone = make_clean(root)
    assert chk.check(state_of(home, clone), M) == ["unverified-skill-source awesome-design-md"], chk.check(state_of(home, clone), M)


def t1_fresh(root: Path) -> None:
    home, clone = root / "home", root / "clone"
    home.mkdir()
    before = tree_hash(home)
    lines = chk.check(state_of(home, clone), M)
    kinds = _kinds(lines)
    assert kinds.count("missing-hook") == 5, lines
    assert kinds.count("missing-marketplace") == len(M["marketplaces"]) - 1  # all but the built-in one
    assert "unsupported marketplace anthropic-plugin-directory: built-in source does not resolve" in lines
    assert kinds.count("missing-pack") == 4 and "missing-mcp github" in lines and "missing-mcp github-projects" in lines
    assert "unapplied-manifest: never applied on this PC" in lines
    assert any(x.startswith("needs-setup mcp github: ") and "<your GitHub PAT>" in x for x in lines)
    code, _ = run_cli(home, clone)
    assert code == 1 and tree_hash(home) == before


def t2_partial(root: Path) -> None:
    home, clone = make_clean(root)
    s = json.loads((home / ".claude" / "settings.json").read_text())
    s["hooks"]["PreToolUse"] = [{"matcher": "Bash", "hooks": [{"type": "command", "command": "rtk hook claude"}]},
                                {"matcher": "AskUserQuestion", "hooks": [{"type": "command", "command": io.hook_command("jarvis-hook.py", clone)}]}]
    _w(home / ".claude" / "settings.json", s)
    lines = [x for x in chk.check(state_of(home, clone), M) if x != "unverified-skill-source awesome-design-md"]
    assert sorted(lines) == sorted(f"missing-hook PreToolUse {h['matcher']} {h['script']}" for h in M["hooks"]
                                   if h["event"] == "PreToolUse"), lines


def t3_clone_paths(root: Path) -> None:
    home, clone = make_clean(root)
    old = root / "old-clone"
    other = state_of(home, old)  # same HOME, read as if run from another clone
    stale = [x for x in chk.check(other, M) if x.startswith("stale-hook-path")]
    assert len(stale) == 5 and all(io.tools_loading._norm_path(clone / "scripts") in x for x in stale), stale
    assert not any(x.startswith("stale-hook-path") for x in chk.check(state_of(home, clone), M))


def t4_binaries(root: Path) -> None:
    home, clone = make_clean(root)
    st = state_of(home, clone, binaries={"rtk": False, "blender": False, "godot": False, "unreal": True, "codex": True})
    lines = [x for x in chk.check(st, M) if x != "unverified-skill-source awesome-design-md"]
    assert lines == ["missing-binary rtk (optional)", "missing-binary blender (optional)", "missing-binary godot (optional)"], lines
    assert not [x for x in lines if chk.is_failure(x)]


def t5_stale_config(root: Path) -> None:
    home, clone = make_clean(root)
    s = json.loads((home / ".claude" / "settings.json").read_text())
    s["enabledPlugins"].update({"mods@token-saving-mods": True, "gamedev@awesome-gamedev-agent-skills": True})
    _w(home / ".claude" / "settings.json", s)
    before = tree_hash(home)
    lines = chk.check(state_of(home, clone), M)
    assert "renamed-plugin mods@token-saving-mods -> mods@ai-toolkits" in lines, lines
    assert "retired-plugin gamedev@awesome-gamedev-agent-skills" in lines
    run_cli(home, clone)
    run_cli(home, clone, quiet=True)
    assert tree_hash(home) == before


def t8_secrets(root: Path) -> None:
    home, clone = make_clean(root)
    s = json.loads((home / ".claude" / "settings.json").read_text())
    s["env"] = {"ELEVENLABS_API_KEY": "xyz"}
    _w(home / ".claude" / "settings.json", s)
    cj = json.loads((home / ".claude.json").read_text())
    cj["mcpServers"]["github"]["url"] = "https://wrong"
    cj["mcpServers"]["extra"] = {"type": "stdio", "env": {"TOKEN": "xyz"}, "headers": {"X-Key": "xyz"}}
    _w(home / ".claude.json", cj)
    st = io.read_state(home, M, clone)
    assert "xyz" not in repr(st), "state must never hold secret values"
    code, out = run_cli(home, clone)
    assert code == 1 and "incomplete-mcp github: url" in out and "extra-mcp extra" in out
    assert "xyz" not in out, out
    import os
    os.environ["SYNC_TEST_API_KEY"] = "s3cr3t-value"
    try:
        assert io.redact("leak s3cr3t-value here") == "leak *** here"
    finally:
        del os.environ["SYNC_TEST_API_KEY"]


def t_cli(root: Path) -> None:
    home, clone = make_clean(root)
    code, out = run_cli(home, clone, quiet=True)
    assert code == 0 and out.startswith("machine-sync: "), out
    for cmd in ('python "C:\\x\\scripts\\file-size-hook.py"', "python 'C:/a b/scripts/file-size-hook.py' --x",
                "python C:/x/scripts/file-size-hook.py"):
        assert io.script_of(cmd)[1] == "file-size-hook.py", cmd
    assert io.script_of("rtk hook claude") is None


TESTS = [t_clean, t1_fresh, t2_partial, t3_clone_paths, t4_binaries, t5_stale_config, t8_secrets, t_cli]


def self_test() -> int:
    for t in TESTS:
        with tempfile.TemporaryDirectory() as d:
            t(Path(d))
    print(f"sync_machine_test: {len(TESTS)}/{len(TESTS)} ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
