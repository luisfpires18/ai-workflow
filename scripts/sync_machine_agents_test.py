#!/usr/bin/env python3
"""reconcile_agents and check_agents on a temp HOME only (AIW-088)."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_machine_apply as ap  # noqa: E402
import sync_machine_check as chk  # noqa: E402
import sync_machine_journal as jn  # noqa: E402

M = {"agents": ["wf-coder", "wf-tester"]}


def _setup(root: Path) -> tuple[Path, Path]:
    home, clone = root / "home", root / "clone"
    (clone / "agents").mkdir(parents=True)
    (home / ".claude").mkdir(parents=True)
    for a in M["agents"]:
        (clone / "agents" / f"{a}.md").write_text(f"repo {a}\n", encoding="utf-8")
    return home, clone


def _run(home: Path, clone: Path, overwrite: bool = False) -> jn.Ctx:
    j = jn.Journal(home)
    c = jn.Ctx(home, clone, M, None, j, overwrite=overwrite)
    ap.reconcile_agents(c)
    j.close()
    return c


def _state(home: Path, clone: Path) -> dict:
    d = home / ".claude" / "agents"
    return {"clone": clone, "agents": {p.stem: p.read_bytes() for p in d.glob("wf-*.md")} if d.is_dir() else {}}


def t_fresh(root: Path) -> None:
    home, clone = _setup(root)
    assert chk.check_agents(_state(home, clone), M) == ["missing-agent wf-coder", "missing-agent wf-tester"]
    dry = jn.Ctx(home, clone, M, None, None)
    ap.reconcile_agents(dry)
    assert len(dry.changes) == 2 and not (home / ".claude" / "agents").exists(), dry.changes
    _run(home, clone)
    assert (home / ".claude" / "agents" / "wf-coder.md").read_text(encoding="utf-8") == "repo wf-coder\n"
    assert chk.check_agents(_state(home, clone), M) == []
    assert not _run(home, clone).changes  # second run is a no-op


def t_stale_and_overwrite(root: Path) -> None:
    home, clone = _setup(root)
    _run(home, clone)
    dest = home / ".claude" / "agents" / "wf-coder.md"
    dest.write_text("user edit\n", encoding="utf-8")
    assert chk.check_agents(_state(home, clone), M) == ["stale-agent wf-coder"]
    c = _run(home, clone)
    assert dest.read_text(encoding="utf-8") == "user edit\n" and any(n.startswith("stale-agent wf-coder") for n in c.notes)
    c = _run(home, clone, overwrite=True)
    assert dest.read_text(encoding="utf-8") == "repo wf-coder\n", c.changes
    assert list((jn.runs(home)[-1] / "skills").glob("wf-coder.md")), "old copy kept in the run folder"


def t_user_agent_untouched(root: Path) -> None:
    home, clone = _setup(root)
    mine = home / ".claude" / "agents" / "my-agent.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("mine\n", encoding="utf-8")
    _run(home, clone, overwrite=True)
    assert mine.read_text(encoding="utf-8") == "mine\n"


def t_missing_source(root: Path) -> None:
    home, clone = _setup(root)
    (clone / "agents" / "wf-tester.md").unlink()
    c = _run(home, clone)
    assert "missing-agent-source wf-tester" in c.notes and not (home / ".claude" / "agents" / "wf-tester.md").exists()
    assert chk.check_agents(_state(home, clone), M) == ["missing-agent-source wf-tester"]
    (home / ".claude" / "agents" / "wf-tester.md").write_text("old install\n", encoding="utf-8")
    assert chk.check_agents(_state(home, clone), M) == ["missing-agent-source wf-tester"], "installed copy does not hide a lost source"


def t_failed_replace_recovers(root: Path) -> None:
    import os
    for kill_at in (1, 2):  # 1: before dest moves to the backup; 2: after, before tmp moves in
        home, clone = _setup(root / str(kill_at))
        _run(home, clone)
        dest = home / ".claude" / "agents" / "wf-coder.md"
        dest.write_text("user edit\n", encoding="utf-8")
        real, n = os.rename, [0]

        def rename(a, b):
            n[0] += 1
            if n[0] == kill_at:
                raise SystemExit("killed")
            real(a, b)
        os.rename = rename
        try:
            _run(home, clone, overwrite=True)
        except SystemExit:
            pass
        finally:
            os.rename = real
        run_dir = jn.runs(home)[-1]
        assert jn.restore(home, run_dir.name, lambda a: (0, "")) == 0, kill_at
        assert dest.read_text(encoding="utf-8") == "user edit\n", kill_at
        assert not list(dest.parent.glob("wf-coder.md.tmp-*")) and not (run_dir / "skills" / "wf-coder.md").exists(), kill_at


TESTS = [t_fresh, t_stale_and_overwrite, t_user_agent_untouched, t_missing_source, t_failed_replace_recovers]


def self_test() -> int:
    for t in TESTS:
        with tempfile.TemporaryDirectory() as d:
            t(Path(d))
    print(f"sync_machine_agents_test: {len(TESTS)}/{len(TESTS)} ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
