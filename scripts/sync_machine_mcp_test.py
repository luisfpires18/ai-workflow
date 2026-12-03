#!/usr/bin/env python3
"""Self-tests for sync_machine check, fixtures 9-13 plus the --hooks replay (temp HOME; check never writes).
Apply-side parts of 10 and 13 and fixture 14 (session.sh) come with AIW-087 step 2.
Run: python scripts/sync_machine.py --test"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_machine_check as chk  # noqa: E402
import sync_machine_io as io  # noqa: E402
from sync_machine_test import M, _w, make_clean, run_cli, state_of, tree_hash  # noqa: E402


def t9_claude_mcp(root: Path) -> None:
    home, clone = make_clean(root)
    before = tree_hash(home)
    assert not [x for x in chk.check(state_of(home, clone), M) if "mcp" in x]
    cj = json.loads((home / ".claude.json").read_text())
    del cj["mcpServers"]["github"]["headers"]
    cj["mcpServers"]["blender"] = {"type": "stdio", "command": "x"}
    _w(home / ".claude.json", cj)
    lines = chk.check(state_of(home, clone), M)
    assert "incomplete-mcp github: header Authorization" in lines and "extra-mcp blender" in lines, lines
    assert any(x.startswith("needs-setup mcp github") for x in lines)
    _w(home / ".claude.json", {"mcpServers": {}})
    assert "missing-mcp github" in chk.check(state_of(home, clone), M)
    mid = tree_hash(home)
    run_cli(home, clone)
    assert tree_hash(home) == mid and mid != before


def t10_codex(root: Path) -> None:
    home, clone = make_clean(root)
    cfg = home / ".codex" / "config.toml"
    _w(cfg, '[mcp_servers.node_repl]\ncommand = "node"\n[mcp_servers.node_repl.env]\nSECRET = "xyz"\n')
    lines = chk.check(state_of(home, clone, env_set=set()), M)
    assert "missing-mcp github-projects" in lines and "missing-env WOO_GITHUB_MCP_PAT" in lines, lines
    _w(cfg, '[mcp_servers.github-projects]\nurl = "https://wrong"\nextra = 1\n')
    lines = chk.check(state_of(home, clone), M)
    assert "incomplete-mcp github-projects: url, bearer_token_env_var" in lines, lines
    assert "xyz" not in repr(io.read_state(home, M, clone))
    before = tree_hash(home)
    code, out = run_cli(home, clone)
    assert code == 1 and tree_hash(home) == before and "xyz" not in out


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                   cwd=cwd, check=True, capture_output=True)


def t11_revision(root: Path) -> None:
    if not shutil.which("git"):
        return
    repo = root / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "master")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "a")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "b")
    _git(repo, "update-ref", "refs/remotes/origin/master", "HEAD")
    _git(repo, "reset", "-q", "--hard", "HEAD~1")
    rev = io.read_revision(repo)
    assert rev == {"behind": 1, "fetch_age": None, "dirty": False}, rev
    (repo / "f").write_text("x")
    assert io.read_revision(repo)["dirty"]
    home, clone = make_clean(root)
    lines = [x for x in chk.check(state_of(home, clone, revision=rev), M) if x != "unverified-skill-source awesome-design-md"]
    assert lines == ["stale-clone: 1 commits behind origin/master (last fetch never)"], lines
    lines = [x for x in chk.check(state_of(home, clone, machine={"manifest_sha256": "old"}), M) if x != "unverified-skill-source awesome-design-md"]
    assert lines == ["unapplied-manifest: manifest changed since last apply"], lines


def t12_hook_matching(root: Path) -> None:
    home, clone = make_clean(root)
    s = json.loads((home / ".claude" / "settings.json").read_text())
    block = next(b for b in s["hooks"]["PreToolUse"] if b["matcher"] == "Write|Edit|MultiEdit")
    win = str(clone / "scripts" / "file-size-hook.py").replace("/", "\\")
    block["hooks"][0]["command"] = f'python "{win}"'
    block["hooks"].append({"type": "command", "command": "foreign-hook --x"})
    s["hooks"]["PreToolUse"].append({"matcher": "Bash", "hooks": [{"type": "command", "command": "rtk hook claude"}]})
    _w(home / ".claude" / "settings.json", s)
    assert chk.check(state_of(home, clone), M) == ["unverified-skill-source awesome-design-md"]


def t13_migration(root: Path) -> None:
    for pid in M["plugins"]["core_on"]:
        assert io.tools_loading._is_core_plugin(pid), pid
    home, clone = make_clean(root)
    s = json.loads((home / ".claude" / "settings.json").read_text())
    s["enabledPlugins"]["mods@token-saving-mods"] = False  # migrated: old id off, new id installed
    _w(home / ".claude" / "settings.json", s)
    assert chk.check(state_of(home, clone), M) == ["unverified-skill-source awesome-design-md"]
    s["enabledPlugins"]["mods@token-saving-mods"] = True
    _w(home / ".claude" / "settings.json", s)
    assert chk.check(state_of(home, clone), M) == ["renamed-plugin mods@token-saving-mods -> mods@ai-toolkits", "unverified-skill-source awesome-design-md"]


def t_hook_replay(root: Path) -> None:
    """Fixture 17 check side: the registered commands (this clone's real hooks) give the planned results."""
    if not (shutil.which("bash") and shutil.which("python")):  # hook commands run `python`; a Linux runner may only have python3
        print("sync_machine_mcp_test: hook replay skipped (no bash or python)")
        return
    settings = {"hooks": {}}
    for h in M["hooks"]:
        settings["hooks"].setdefault(h["event"], []).append(
            {"matcher": h["matcher"], "hooks": [{"type": "command", "command": io.hook_command(h["script"])}]})
    results = chk.replay_hooks(settings, M)
    assert len(results) == 18 and not [r for r in results if r[1]], [r for r in results if r[1]]
    # A broken command is caught, not silently passed.
    settings["hooks"]["PreToolUse"][2]["hooks"][0]["command"] = 'python -c pass "agent-model-hook.py"'
    fails = [r for r in chk.replay_hooks(settings, M) if r[1]]
    assert [r[0] for r in fails] == ["agent-model no model"], fails


TESTS = [t9_claude_mcp, t10_codex, t11_revision, t12_hook_matching, t13_migration, t_hook_replay]


def self_test() -> int:
    for t in TESTS:
        with tempfile.TemporaryDirectory() as d:
            t(Path(d))
    print(f"sync_machine_mcp_test: {len(TESTS)}/{len(TESTS)} ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
