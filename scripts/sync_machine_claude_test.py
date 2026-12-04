#!/usr/bin/env python3
"""Self-tests for the managed autoCompactWindow key and the CLAUDE.md pointer block. Temp HOME only; claude CLI is a stub."""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_machine_check as chk  # noqa: E402
import sync_machine_claude as cl  # noqa: E402
import sync_machine_journal as jn  # noqa: E402
from sync_machine_safety_test import M, Stub, go, run, th  # noqa: E402
from sync_machine_test import make_clean, state_of  # noqa: E402

KEY = "autoCompactWindow"
USER = "# My rules\nbe brief\n"


def drift(home, clone) -> list[str]:
    return [x for x in chk.check(state_of(home, clone), M) if x.startswith(("claude-", "stale-workflow"))]


def drifted(root: Path, md: bytes | None, extra: dict | None = None):
    """A clean temp HOME with the managed key removed, extra settings added and CLAUDE.md replaced by md (None = absent)."""
    home, clone = make_clean(root)
    s = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    del s[KEY]
    s.update(extra or {})
    (home / ".claude" / "settings.json").write_text(json.dumps(s), encoding="utf-8")
    p = home / ".claude" / "CLAUDE.md"
    p.unlink()
    if md is not None:
        p.write_bytes(md)
    mem = home / ".claude" / "projects" / "x" / "memory" / "m.md"
    mem.parent.mkdir(parents=True)
    mem.write_bytes(b"personal\r\nmemory\n")
    return home, clone, s, mem


def t_apply_check_idempotent(root: Path) -> None:
    extra = {"permissions": {"allow": ["Bash(ls)"]}, "model": "opus", "env": {"A": "1"}}
    home, clone, before, mem = drifted(root, USER.encode(), extra)
    kinds = sorted(x.split(" ")[0].rstrip(":") for x in drift(home, clone))
    assert kinds == ["claude-md-rule", "claude-setting"], kinds
    h0 = th(root)
    code, out = go(home, clone, Stub(home))
    assert code == 0 and "dry run:" in out and th(root) == h0, out
    assert "write " + str(home / ".claude" / "settings.json") in out and "write " + str(home / ".claude" / "CLAUDE.md") in out, out
    code, out = go(home, clone, Stub(home), yes=True)
    assert code == 0 and "applied" in out, out
    after = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert after[KEY] == 100000 and {k: v for k, v in after.items() if k != KEY} == before  # unrelated values equal
    md = (home / ".claude" / "CLAUDE.md").read_bytes()
    assert md.startswith(USER.encode()) and md.count(b"aiw:begin session-hierarchy") == 1 and md.endswith(b"<!-- aiw:end -->\n")
    assert mem.read_bytes() == b"personal\r\nmemory\n" and drift(home, clone) == []
    h1 = th(root)
    code, out = go(home, clone, Stub(home), yes=True)
    assert code == 0 and "no changes" in out and th(root) == h1, out


def t_crlf(root: Path) -> None:
    home, clone, _, _ = drifted(root, b"user\r\ntext\r\n")
    assert go(home, clone, Stub(home), yes=True)[0] == 0
    md = (home / ".claude" / "CLAUDE.md").read_bytes()
    assert md.startswith(b"user\r\ntext\r\n<!-- aiw:begin") and not re.search(rb"(?<!\r)\n", md), md
    assert cl.merge_claude_md(md.decode(), M) == md.decode()  # a rerun changes nothing
    lf = cl.merge_claude_md("a\nb", M)  # LF file without a final newline: only the block is added
    assert lf.startswith("a\nb\n<!-- aiw:begin") and "\r" not in lf
    stale = md.decode().replace(M["claude_settings"]["claude_md_rule"]["text"], "old text")
    assert cl.merge_claude_md(stale, M) == md.decode() and stale.startswith("user\r\ntext\r\n")  # replace in place


def t_restore(root: Path) -> None:
    for name, md in (("had", USER.encode()), ("none", None)):
        home, clone, _, _ = drifted(root / name, md)
        snap = {f: f.read_bytes() for f in (home / ".claude" / "CLAUDE.md", home / ".claude" / "settings.json") if f.is_file()}
        assert go(home, clone, Stub(home), yes=True)[0] == 0
        ts = jn.runs(home)[-1].name
        code, out = run(jn.restore, home, ts, Stub(home))
        assert code == 0, out
        md_path = home / ".claude" / "CLAUDE.md"
        if md is None:
            assert not md_path.exists() and "deleted .claude/CLAUDE.md (absent before apply)" in out, out
        else:
            assert md_path.read_bytes() == snap[md_path] and "restored .claude/CLAUDE.md" in out, out
        assert (home / ".claude" / "settings.json").read_bytes() == snap[home / ".claude" / "settings.json"]
    home, clone, _, _ = drifted(root / "old", USER.encode())  # snapshot from before this file was tracked
    assert go(home, clone, Stub(home), yes=True)[0] == 0
    run_dir = jn.runs(home)[-1]
    (run_dir / "files" / ".claude" / "CLAUDE.md").unlink()
    done = (home / ".claude" / "CLAUDE.md").read_bytes()
    code, out = run(jn.restore, home, run_dir.name, Stub(home))
    assert code == 0 and f"not tracked by snapshot {run_dir.name}: .claude/CLAUDE.md left as is" in out, out
    assert (home / ".claude" / "CLAUDE.md").read_bytes() == done


def t_drift(root: Path) -> None:
    home, clone = make_clean(root)
    assert drift(home, clone) == []
    s = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    s[KEY] = 150000
    (home / ".claude" / "settings.json").write_text(json.dumps(s), encoding="utf-8")
    assert [x.split(":")[0] for x in drift(home, clone)] == ["claude-setting autoCompactWindow"]
    s[KEY] = 100000
    (home / ".claude" / "settings.json").write_text(json.dumps(s), encoding="utf-8")
    p = home / ".claude" / "CLAUDE.md"
    p.write_text("keep\nPlease run /compact often\n" + p.read_text(encoding="utf-8").replace("Native", "Nope"), encoding="utf-8", newline="")
    d = drift(home, clone)
    assert any(x.startswith("claude-md-rule") for x in d) and any(x.startswith("stale-workflow-memory ~/.claude/CLAUDE.md:2:") for x in d), d
    h = p.read_bytes()
    chk.check(state_of(home, clone), M)
    assert p.read_bytes() == h  # check never edits


def self_test() -> int:
    tests = [t_apply_check_idempotent, t_crlf, t_restore, t_drift]
    for t in tests:
        with tempfile.TemporaryDirectory() as d:
            t(Path(d))
    print(f"sync_machine_claude_test: {len(tests)}/{len(tests)} ok")
    return 0
