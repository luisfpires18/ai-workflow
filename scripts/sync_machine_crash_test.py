#!/usr/bin/env python3
"""Self-tests for sync_machine partial failure, hook replay and crash recovery: fixtures 16, 17, 18 and 18b.
Temp HOME only; the Claude CLI is the Stub from sync_machine_safety_test. Run: python scripts/sync_machine.py --test"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_machine  # noqa: E402
import sync_machine_apply as ap  # noqa: E402
import sync_machine_check as chk  # noqa: E402
import sync_machine_io as io  # noqa: E402
import sync_machine_journal as jn  # noqa: E402
from sync_machine_safety_test import Stub, _load, fresh, go, last_run, run, th  # noqa: E402
from sync_machine_test import M, _w, make_clean  # noqa: E402


def t16_partial_failure(root: Path) -> None:
    home, clone = make_clean(root)
    (home / ".claude" / io.STATE_NAME).unlink()
    pl = home / ".claude" / "plugins"
    km, inst = _load(pl / "known_marketplaces.json"), _load(pl / "installed_plugins.json")
    del km["ponytail"], inst["plugins"]["ponytail@ponytail"], inst["plugins"]["caveman@caveman"]
    _w(pl / "known_marketplaces.json", km)
    _w(pl / "installed_plugins.json", inst)
    shutil.rmtree(home / ".claude" / "skill-packs" / "plugins" / "pixijs-skills")
    _w(home / ".claude" / "skill-packs" / "plugins" / "mine" / "skills" / "p" / "SKILL.md", "p\n")
    before, snaps = th(home), [f.read_bytes() if f.is_file() else None for f in jn.snap_files(home)]
    stub = Stub(home, fail=lambda st, a: (1, "") if a == ["plugin", "install", "caveman@caveman"] else None)
    code, out = go(home, clone, stub, yes=True)
    assert code == 1 and "apply stopped at step 4" in out and not (home / ".claude" / io.STATE_NAME).exists(), out
    log = jn.entries(jn.runs(home)[-1])
    by = {}
    for e in log:
        by.setdefault(e["seq"], []).append(e["phase"])
    assert all(v == ["intent", "done"] for v in list(by.values())[:-1]) and list(by.values())[-1] == ["intent", "failed"], by
    stub.calls.clear()
    code, out = run(sync_machine.run_restore, home, last_run(home), stub)
    undo = [c for c in stub.calls if c[1] in ("uninstall", "marketplace") and c[-1] != "--json"]
    assert undo == [["plugin", "uninstall", "ponytail@ponytail"], ["plugin", "marketplace", "remove", "ponytail"]], stub.calls
    assert code == 0 and th(home) == before, out
    assert snaps == [f.read_bytes() if f.is_file() else None for f in jn.snap_files(home)]


def t17_hook_replay(root: Path) -> None:
    if not (shutil.which("bash") and shutil.which("python")):
        return  # skipped: bash not found
    home, _ = fresh(root)
    assert go(home, io.CLONE, Stub(home), yes=True)[0] == 0
    fails = [(label, f) for label, f in chk.replay_hooks(_load(home / ".claude" / "settings.json"), M) if f]
    assert not fails, fails


def t18_crash_recovery(root: Path) -> None:
    for case in ("a", "b", "c"):
        home, clone = make_clean(root / case)
        ip = home / ".claude" / "plugins" / "installed_plugins.json"
        inst = _load(ip)
        inst["plugins"].pop("ponytail@ponytail")
        _w(ip, inst)
        if case == "c":
            _w(home / ".claude" / "skills" / "game-review" / "a.md", "a\n")
            _w(home / ".claude" / "skills" / "game-review" / "b.md", "b\n")
        before = th(home)

        def kill(st, a):
            if a[:2] == ["plugin", "install"]:
                if case == "a":
                    st.fail = None
                    st(a)
                raise SystemExit("killed")
        real = shutil.copytree

        def half(src, dst, *a, **k):
            os.makedirs(dst)
            shutil.copy2(Path(src) / "a.md", Path(dst) / "a.md")
            raise SystemExit("killed mid-copy")
        shutil.copytree = half if case == "c" else real
        try:
            run(ap.apply, home, clone, M, runner=Stub(home, fail=kill), probe=False, yes=True)
        except SystemExit:
            pass
        finally:
            shutil.copytree = real
        ts = last_run(home)
        code, out = go(home, clone, Stub(home), yes=True)
        assert code == 1 and f"restore {ts}" in out, out
        stub = Stub(home)
        code, out = run(sync_machine.run_restore, home, ts, stub)
        uninstalled = ["plugin", "uninstall", "ponytail@ponytail"] in stub.calls
        assert code == 0 and uninstalled == (case == "a") and th(home) == before, (case, out)


def t18b_path_replaced(root: Path) -> None:
    for case in ("i", "ii", "iii", "iv"):
        home, clone = make_clean(root / case)
        skills = home / ".claude" / "skills"
        _w(clone / "skills" / "code-audit" / "SKILL.md", "new\n")
        _w(skills / "code-audit" / "SKILL.md", "old\n")
        real, n = os.rename, [0]

        def rename(a, b):
            n[0] += 1
            if case == "iii" and n[0] == 2:
                real(a, b)
            if n[0] == {"i": 1}.get(case, 2):
                raise SystemExit("killed")
            real(a, b)
        os.rename = rename
        try:
            run(ap.apply, home, clone, M, runner=Stub(home), probe=False, yes=True, overwrite=True)
        except SystemExit:
            pass
        finally:
            os.rename = real
        run_dir = jn.runs(home)[-1]
        if case == "iv":
            shutil.rmtree(run_dir / "skills" / "code-audit")
        code, out = run(sync_machine.run_restore, home, run_dir.name, Stub(home))
        tmps = list(skills.glob("code-audit.tmp-*"))
        if case == "iv":
            assert code == 1 and "unrecoverable-skill code-audit" in out and tmps and not (skills / "code-audit").exists(), out
            continue
        assert code == 0 and (skills / "code-audit" / "SKILL.md").read_text() == "old\n" and not tmps, (case, out)
        assert not (run_dir / "skills" / "code-audit").exists()


def t20_victus_regressions(root: Path) -> None:
    # 1. Structured JSON parsing: fails closed on non-zero exit, invalid JSON, non-list, malformed entries, and substring traps
    for bad in [(1, "[]"), (0, "not-json"), (0, "{}"), (0, '[{"wrong": "x"}]'), (0, '["raw"]')]:
        try:
            io.parse_cli_json_ids(*bad)
            raise AssertionError(f"expected RuntimeError for {bad}")
        except RuntimeError:
            pass
    ids = io.parse_cli_json_ids(0, json.dumps([{"id": "a@m", "extra": "b@m"}]), key="id")
    assert ids == {"a@m"} and "b@m" not in ids, ids
    # Malformed probe JSON during restore must raise (not silently skip undo)
    try:
        jn._undo({"kind": "plugin-install", "target": "a@m", "undo": {"args": ["plugin", "uninstall", "a@m"], "probe": ["plugin", "list", "--json"]}},
                 False, lambda _: (0, '[{"wrong": "a@m"}]'))
        raise AssertionError("expected RuntimeError on malformed probe entry")
    except RuntimeError:
        pass
    # 2. UTF-8 subprocess decoding (byte 0x9d in UTF-8 smart quote) and stderr preservation in io.cli
    real_which, real_run = io.shutil.which, io.subprocess.run
    try:
        io.shutil.which = lambda _: "fake-claude"
        seen = {}

        def fake_run(cmd, **kw):
            seen.update(kw)
            return io.subprocess.CompletedProcess(cmd, 1, stdout="", stderr="err \u201d fail")

        io.subprocess.run = fake_run
        code, out = ap.cli(["plugin", "list", "--json"])
        assert code == 1 and "err \u201d fail" in out and seen.get("encoding") == "utf-8", (code, out, seen)
    finally:
        io.shutil.which, io.subprocess.run = real_which, real_run
    # 3. Missing Git Bash fails closed (not optional) in replay_hooks
    import gate
    real_find = gate.find_bash
    try:
        gate.find_bash = lambda: None
        res = chk.replay_hooks({}, M)
        assert res == [("hook replay", "Git Bash not found")] and chk.is_failure(f"hook-probe {res[0][0]}: {res[0][1]}")
    finally:
        gate.find_bash = real_find
    # 4. Failed mandatory hook probe stops apply at step 8, does NOT write state file, and remains observable on retry even with prior state
    home, clone = make_clean(root)
    (home / ".claude" / io.STATE_NAME).unlink()
    real_replay = chk.replay_hooks
    try:
        chk.replay_hooks = lambda *a, **k: [("file-size 501 lines", "exit 1, want 2")]
        code, out = run(ap.apply, home, clone, M, runner=Stub(home), yes=True, probe=True)
        assert code == 1 and "step 8 failed" in out and not (home / ".claude" / io.STATE_NAME).exists(), out
        # Even if a prior state file exists and dry run finds no changes, retry still fails on hook probes
        _w(home / ".claude" / io.STATE_NAME, {"manifest_sha256": io.manifest_sha256(), "clone": clone.as_posix()})
        code2, out2 = run(ap.apply, home, clone, M, runner=Stub(home), yes=True, probe=True)
        assert code2 == 1 and "hook-probe file-size 501 lines" in out2 and "no changes" not in out2, out2
    finally:
        chk.replay_hooks = real_replay


def t21_excluded_capability(root: Path) -> None:
    """Machine without Unreal (VICTUS profile or machine-local file) skips Unreal plugins and reports NOT APPLICABLE."""
    home, clone = make_clean(root)
    unreal_ids = set(M["domain_capabilities"]["unreal"])
    assert "unreal-engine-skills-for-claude-code@claude-plugins-official" in unreal_ids
    # Remove Unreal plugins from installed & settings; also force a real apply (drop state file)
    ip = home / ".claude" / "plugins" / "installed_plugins.json"
    inst = _load(ip)
    for u in unreal_ids:
        inst["plugins"].pop(u, None)
    _w(ip, inst)
    s = _load(home / ".claude" / "settings.json")
    for u in unreal_ids:
        s["enabledPlugins"].pop(u, None)
    _w(home / ".claude" / "settings.json", s)
    (home / ".claude" / io.STATE_NAME).unlink()
    # Stub hostname as VICTUS; also verify machine-local file works on any host
    real_host = io.socket.gethostname
    try:
        io.socket.gethostname = lambda: "VICTUS"
        stub = Stub(home)
        code, out = run(ap.apply, home, clone, M, runner=stub, yes=True, probe=False)
        assert code == 0 and (home / ".claude" / io.STATE_NAME).is_file(), out
        assert not any(c[0:2] == ["plugin", "install"] and c[2] in unreal_ids for c in stub.calls), stub.calls
        assert not any(c[0:2] == ["plugin", "uninstall"] for c in stub.calls), stub.calls
        assert all(f"excluded-plugin {u}: NOT APPLICABLE" in out for u in unreal_ids), out
        # Second apply reports no changes
        code2, out2 = run(ap.apply, home, clone, M, runner=stub, yes=True, probe=False)
        assert code2 == 0 and "no changes" in out2, out2
        # Check reports NOT APPLICABLE (non-failing) and no missing-plugin for Unreal
        lines = chk.check(io.read_state(home, M, clone), M)
        for u in unreal_ids:
            line = f"excluded-plugin {u}: NOT APPLICABLE"
            assert line in lines and not chk.is_failure(line), lines
            assert f"missing-plugin {u}" not in lines, lines
        # Also verify ~/.claude/ai-workflow-machine-local.json works on a non-VICTUS host
        io.socket.gethostname = lambda: "OTHER-PC"
        assert not (io.excluded_plugins(home, M) & unreal_ids)
        _w(home / ".claude" / io.LOCAL_NAME, {"exclude_capabilities": ["unreal"]})
        assert unreal_ids <= io.excluded_plugins(home, M)
    finally:
        io.socket.gethostname = real_host


TESTS = [t16_partial_failure, t17_hook_replay, t18_crash_recovery, t18b_path_replaced, t20_victus_regressions, t21_excluded_capability]


def self_test() -> int:
    for t in TESTS:
        with tempfile.TemporaryDirectory() as d:
            t(Path(d))
    print(f"sync_machine_crash_test: {len(TESTS)}/{len(TESTS)} ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
