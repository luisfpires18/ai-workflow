#!/usr/bin/env python3
"""Self-tests for sync_machine apply, journal and restore: fixtures 1, 6, 7, 10 and 13-15 (16-18b in sync_machine_crash_test.py).
Temp HOME only; every Claude CLI call goes to the Stub runner, never the real claude. Run: python scripts/sync_machine.py --test"""
from __future__ import annotations

import contextlib
import hashlib
import io as stdio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_skill_packs as bsp  # noqa: E402
import sync_machine  # noqa: E402
import sync_machine_apply as ap  # noqa: E402
import sync_machine_check as chk  # noqa: E402
import sync_machine_io as io  # noqa: E402
import sync_machine_journal as jn  # noqa: E402
from sync_machine_test import M, _src, _w, make_clean  # noqa: E402

_load = io.preset_apply._load_json


class Stub:
    """Fake claude CLI backed by the temp HOME's plugin files. fail(stub, args) may return a result or raise."""

    def __init__(self, home: Path, fail=None, hide=()):
        self.home, self.fail, self.hide, self.calls, self.ready_at_add = home, fail, set(hide), [], None
        self.names = {s.get("github") or s.get("git") or s["directory"].replace("${HOME}", str(home)): n
                      for n, s in M["marketplaces"].items() if not s.get("builtin")}

    def __call__(self, args):
        self.calls.append(list(args))
        if self.fail and (r := self.fail(self, args)) is not None:
            return r
        pl = self.home / ".claude" / "plugins"
        inst, known = _load(pl / "installed_plugins.json") or {"version": 2, "plugins": {}}, _load(pl / "known_marketplaces.json")
        if args[:2] == ["plugin", "marketplace"]:
            if args[2] == "list":
                return 0, json.dumps([{"name": n} for n in known])
            if args[2] == "add":
                n = self.names[args[3]]
                known[n] = {"source": _src(M["marketplaces"][n], self.home)}
                if n == "lp-skill-packs":
                    packs = self.home / ".claude" / "skill-packs"
                    self.ready_at_add = (packs / ".claude-plugin" / "marketplace.json").is_file() and all(
                        (packs / "plugins" / p / ".claude-plugin" / "plugin.json").is_file() or (packs / "plugins" / p).is_dir() for p in bsp.PACKS)
            else:
                known.pop(args[3], None)
            _w(pl / "known_marketplaces.json", known)
            return 0, ""
        if args[1] == "list":
            return 0, json.dumps([{"id": p} for p in inst["plugins"] if p not in self.hide])
        if args[1] == "install":
            inst["plugins"][args[2]] = [{"scope": "user"}]
            s = _load(self.home / ".claude" / "settings.json")
            s.setdefault("enabledPlugins", {})[args[2]] = True  # a fresh install enables the plugin, like the real CLI
            _w(self.home / ".claude" / "settings.json", s)
        else:
            inst["plugins"].pop(args[2], None)
        _w(pl / "installed_plugins.json", inst)
        return 0, ""


def run(fn, *a, **kw) -> tuple[int, str]:
    out = stdio.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = fn(*a, **kw)
    return code, out.getvalue()


def go(home, clone, stub, **kw) -> tuple[int, str]:
    return run(ap.apply, home, clone, M, runner=stub, probe=False, **kw)


def th(root: Path) -> str:
    """Tree hash of the temp HOME, run folders left out (they are the backups)."""
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if "ai-workflow-backups" not in p.parts:
            h.update(p.relative_to(root).as_posix().encode() + (p.read_bytes() if p.is_file() else b"/"))
    return h.hexdigest()


def fresh(root: Path) -> tuple[Path, Path]:
    home, clone = root / "home", root / "clone"
    for s in ("code-audit", "stop-slop"):
        _w(clone / "skills" / s / "SKILL.md", f"# {s}\n")
    _w(home / ".claude" / "settings.json", {})
    _w(home / ".claude" / "plugins" / "installed_plugins.json", {"version": 2, "plugins": {}})
    _w(home / ".claude" / "plugins" / "known_marketplaces.json", {})
    return home, clone


def last_run(home: Path) -> str:
    return jn.runs(home)[-1].name


def t1_t7_fresh_idempotent(root: Path) -> None:
    home, clone = fresh(root)
    stub = Stub(home)
    code, out = run(ap.apply, home, clone, M, runner=stub)
    assert code == 0 and "dry run:" in out and not jn.backups(home).exists() and stub.calls == [], out
    code, out = go(home, clone, stub, yes=True)
    assert code == 0, out
    flat = [" ".join(c) for c in stub.calls]
    add = flat.index(f"plugin marketplace add {home}/.claude/skill-packs")
    assert stub.ready_at_add and add < min(i for i, c in enumerate(flat) if c.endswith("@lp-skill-packs")), flat
    s = _load(home / ".claude" / "settings.json")
    assert sum(len(b["hooks"]) for bl in s["hooks"].values() for b in bl) == 5
    assert all(s["enabledPlugins"][x] is False for x in M["plugins"]["domain_off"])
    assert chk.check_hooks(io.read_state(home, M, clone), M) == []
    runs = len(jn.runs(home))
    code, out = go(home, clone, stub, yes=True)
    assert code == 0 and "no changes" in out and len(jn.runs(home)) == runs, out


def t6_failure_recovery(root: Path) -> None:
    home, clone = make_clean(root)
    s = _load(home / ".claude" / "settings.json")
    s["hooks"]["PreToolUse"].pop()
    _w(home / ".claude" / "settings.json", s)
    before, orig = th(home), (home / ".claude" / "settings.json").read_bytes()
    real = jn.atomic_write

    def boom(path, text):
        if path.name == "settings.json":
            raise OSError("disk full")
        real(path, text)
    jn.atomic_write = boom
    try:
        code, out = go(home, clone, Stub(home), yes=True)
    finally:
        jn.atomic_write = real
    assert code == 1 and "apply stopped at step 6" in out, out
    assert (home / ".claude" / "settings.json").read_bytes() == orig
    code, out = run(sync_machine.run_restore, home, last_run(home), Stub(home))
    assert code == 0 and th(home) == before, out


def t10_codex(root: Path) -> None:
    home, clone = make_clean(root)
    cfg, cx = home / ".codex" / "config.toml", M["mcp"]["codex"]["github-projects"]
    cfg.write_text('[mcp_servers.node_repl]\ncommand = "node"\n', encoding="utf-8")
    assert go(home, clone, Stub(home), yes=True)[0] == 0
    text = cfg.read_text(encoding="utf-8")
    assert text.startswith('[mcp_servers.node_repl]\ncommand = "node"\n') and io.read_codex(home, M)["github-projects"] == cx, text
    other = '\n[other]\nx = 1\n'
    cfg.write_text(f'[mcp_servers.github-projects]\nurl = "https://wrong"\nstartup_timeout_sec = 5\n{other}', encoding="utf-8")
    assert go(home, clone, Stub(home), yes=True)[0] == 0
    text = cfg.read_text(encoding="utf-8")
    assert "startup_timeout_sec = 5" in text and text.endswith(other) and io.read_codex(home, M)["github-projects"] == cx, text
    assert "no changes" in go(home, clone, Stub(home), yes=True)[1]
    assert "missing-env WOO_GITHUB_MCP_PAT" in chk.check_mcp({**io.read_state(home, M, clone), "env_set": set()}, M)


def t13_migration(root: Path) -> None:
    home, clone = make_clean(root)
    ip = home / ".claude" / "plugins" / "installed_plugins.json"
    inst, s = _load(ip), _load(home / ".claude" / "settings.json")
    old = ["mods@token-saving-mods", "handoff@token-saving-mods"]
    for pid in old:
        inst["plugins"][pid] = [{"scope": "user"}]
        s["enabledPlugins"][pid] = True
    inst["plugins"].pop("handoff@ai-toolkits")
    _w(ip, inst)
    _w(home / ".claude" / "settings.json", s)
    km = _load(home / ".claude" / "plugins" / "known_marketplaces.json")
    _w(home / ".claude" / "plugins" / "known_marketplaces.json", {**km, "token-saving-mods": {"source": {"source": "github", "repo": "x/y"}}})
    stub = Stub(home)
    assert go(home, clone, stub, yes=True)[0] == 0
    assert ["plugin", "install", "handoff@ai-toolkits"] in stub.calls and not any(c[1] == "uninstall" for c in stub.calls)
    assert all(_load(home / ".claude" / "settings.json")["enabledPlugins"][p] is False for p in old)
    hidden = Stub(home, hide={"mods@ai-toolkits"})
    code, out = go(home, clone, hidden, yes=True, prune=True)
    assert "prune skipped: 1 of 11" in out and not any("uninstall" in c or "remove" in c for c in hidden.calls), out
    stub = Stub(home)
    assert go(home, clone, stub, yes=True, prune=True)[0] == 0
    assert all(["plugin", "uninstall", p] in stub.calls for p in old)
    assert ["plugin", "marketplace", "remove", "token-saving-mods"] in stub.calls
    assert all(io.tools_loading._is_core_plugin(p) for p in M["plugins"]["core_on"])


def t14_session_start(root: Path) -> None:
    import gate
    bash = gate.find_bash()
    if not (bash and shutil.which("python")):
        return  # skipped: session.sh runs `python`
    home, repo = root / "home", root / "repo"
    (home / ".claude").mkdir(parents=True)
    repo.mkdir()
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    for state in (False, True):
        if state:
            _w(home / ".claude" / io.STATE_NAME, {"clone": io.CLONE.as_posix()})
        r = subprocess.run([bash, (io.CLONE / "scripts" / "session.sh").as_posix(), "claim", "t14"], cwd=repo, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        out = r.stdout + r.stderr
        assert r.returncode == 0 and "Traceback" not in out and len(r.stdout.splitlines()) == 2, out
        assert r.stdout.splitlines()[1].startswith("machine-sync: "), out


def t15_skill_packs(root: Path) -> None:
    home, clone = make_clean(root)
    packs, skills = home / ".claude" / "skill-packs", home / ".claude" / "skills"
    shutil.rmtree(packs / "plugins" / "godot-skills")
    shutil.rmtree(packs / "plugins" / "game-skills" / "skills" / "game-review")
    for name in bsp.PACKS["godot-skills"][1]:
        _w(skills / name / "SKILL.md", f"# {name}\n")
    _w(skills / "game-review" / "SKILL.md", "# game review\n")
    _w(skills / "my-skill" / "SKILL.md", "mine\n")
    _w(home / ".agents" / "skills" / "dev" / "SKILL.md", "dev\n")
    _w(clone / "skills" / "code-audit" / "SKILL.md", "new\n")
    _w(skills / "code-audit" / "SKILL.md", "old\n")
    _w(packs / "plugins" / "mine" / "skills" / "p" / "SKILL.md", "p\n")
    mj = packs / ".claude-plugin" / "marketplace.json"
    _w(mj, {"name": "lp-skill-packs", "plugins": [{"name": "game-skills", "source": "./plugins/game-skills"},
                                                  {"name": "mine", "source": "./plugins/mine"}]})
    keep = [th(packs / "plugins" / "game-skills" / "skills" / "x"), th(skills / "my-skill"), th(home / ".agents")]
    bsp.build_packs, real = (lambda *a, **k: (_ for _ in ()).throw(AssertionError("build_packs called"))), bsp.build_packs
    try:
        code, out = go(home, clone, Stub(home), yes=True)
        assert code == 0 and "stale-skill code-audit" in out and "unverified-skill-source awesome-design-md" in out, out
        assert (skills / "code-audit" / "SKILL.md").read_text() == "old\n"
        assert (packs / "plugins" / "game-skills" / "skills" / "game-review" / "SKILL.md").is_file() and (skills / "game-review").is_dir()
        assert (packs / "plugins" / "godot-skills" / ".claude-plugin" / "plugin.json").is_file()
        names = [e["name"] for e in _load(mj)["plugins"]]
        assert "pixijs-skills" in names and "mine" in names, names
        assert "mine" in (jn.runs(home)[-1] / "files" / ".claude" / "skill-packs" / ".claude-plugin" / "marketplace.json").read_text()
        assert keep == [th(packs / "plugins" / "game-skills" / "skills" / "x"), th(skills / "my-skill"), th(home / ".agents")]
        code, out = go(home, clone, Stub(home), yes=True, overwrite=True)
        assert code == 0 and (skills / "code-audit" / "SKILL.md").read_text() == "new\n", out
        assert (jn.runs(home)[-1] / "skills" / "code-audit" / "SKILL.md").read_text() == "old\n"
        assert "no changes" in go(home, clone, Stub(home), yes=True)[1]
    finally:
        bsp.build_packs = real


def t19_wrong_source(root: Path) -> None:
    home, clone = make_clean(root)
    name = next(n for n, s in M["marketplaces"].items() if "github" in s and not s.get("optional"))
    km = home / ".claude" / "plugins" / "known_marketplaces.json"
    known = _load(km)
    known[name] = {"source": {"source": "github", "repo": "someone/elsewhere"}}
    _w(km, known)
    assert f"wrong-source {name}" in chk.check_marketplaces(io.read_state(home, M, clone), M)
    stub = Stub(home)
    code, out = go(home, clone, stub, yes=True)
    assert code == 0, out
    flat = [" ".join(c) for c in stub.calls]
    assert flat.index(f"plugin marketplace remove {name}") < flat.index(f"plugin marketplace add {M['marketplaces'][name]['github']}"), flat
    assert chk.check_marketplaces(io.read_state(home, M, clone), M) == [], chk.check_marketplaces(io.read_state(home, M, clone), M)


TESTS = [t1_t7_fresh_idempotent, t6_failure_recovery, t10_codex, t13_migration, t14_session_start, t15_skill_packs, t19_wrong_source]


def self_test() -> int:
    for t in TESTS:
        with tempfile.TemporaryDirectory() as d:
            t(Path(d))
    print(f"sync_machine_safety_test: {len(TESTS)}/{len(TESTS)} ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
