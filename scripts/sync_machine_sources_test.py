#!/usr/bin/env python3
"""Self-tests for pinned upstream skill sources (fixtures a-i, temp HOME and local file:// git repos)."""
from __future__ import annotations

import contextlib
import io as stdio
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_skill_packs as bsp  # noqa: E402
import sync_machine_apply as sm_apply  # noqa: E402
import sync_machine_check as chk  # noqa: E402
import sync_machine_io as io  # noqa: E402
import sync_machine_journal as jn  # noqa: E402
import sync_machine_sources as sm_src  # noqa: E402
from sync_machine_safety_test import Stub  # noqa: E402
from sync_machine_test import M, _w, make_clean, state_of  # noqa: E402


def _git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True)
    return r.stdout.strip()


def _make_repo(base: Path, name: str, files: dict[str, str]) -> str:
    repo = base / f"{name}.git"
    work = base / f"{name}_work"
    work.mkdir(parents=True)
    _git(work, "init")
    _git(work, "config", "user.email", "test@example.com")
    _git(work, "config", "user.name", "Test")
    for rel, text in files.items():
        _w(work / rel, text)
    _git(work, "add", "-A")
    _git(work, "commit", "-m", "init")
    sha = _git(work, "rev-parse", "HEAD")
    subprocess.run(["git", "clone", "--bare", str(work), str(repo)], capture_output=True, check=True)
    return sha


def _go(home: Path, clone: Path, manifest: dict, yes: bool = False, source_base: str | None = None, git=None) -> tuple[int, str]:
    out = stdio.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = sm_apply.apply(home, clone, manifest=manifest, yes=yes, runner=Stub(home), probe=False,
                              source_base=source_base, git=git)
    return code, out.getvalue()


def _mini_manifest(skill_sources: dict, unverified: list[str] | None = None) -> dict:
    m = json.loads(json.dumps(M))
    m["skill_sources"] = skill_sources
    m["unverified_skills"] = unverified if unverified is not None else ["awesome-design-md"]
    return m


def ta_fetch_and_notices(root: Path) -> None:
    home, clone = make_clean(root)
    base = root / "repos"
    sha = _make_repo(base, "org/demo", {
        "LICENSE": "MIT LICENSE TEXT\n",
        "skills/NOTICE": "ANCESTOR NOTICE\n",
        "skills/game-review/SKILL.md": "# Game Review\n",
        "skills/game-review/extra.txt": "hello\n",
    })
    shutil.rmtree(home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "game-review")
    m = _mini_manifest({"game-review": {"repo": "org/demo", "commit": sha, "path": "skills/game-review",
                                        "license": "MIT", "license_evidence": "LICENSE"}})
    code, out = _go(home, clone, m, yes=True, source_base=base.as_uri())
    dest = home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "game-review"
    assert code == 0 and (dest / "SKILL.md").read_text() == "# Game Review\n", out
    assert (dest / "extra.txt").read_text() == "hello\n"
    assert (dest / "UPSTREAM-NOTICES" / "LICENSE").read_text() == "MIT LICENSE TEXT\n"
    assert (dest / "UPSTREAM-NOTICES" / "skills__NOTICE").read_text() == "ANCESTOR NOTICE\n"
    up = json.loads((dest / "UPSTREAM.json").read_text())
    assert up["commit"] == sha and up["license"] == "MIT" and "LICENSE" in up["notices"]
    # Missing LICENSE at commit fails closed with nothing written
    sha2 = _make_repo(base, "org/nolic", {"skills/game-review/SKILL.md": "# No Lic\n"})
    shutil.rmtree(dest)
    m2 = _mini_manifest({"game-review": {"repo": "org/nolic", "commit": sha2, "path": "skills/game-review",
                                         "license": "MIT", "license_evidence": "LICENSE"}})
    code, out = _go(home, clone, m2, yes=True, source_base=base.as_uri())
    assert code == 0 and not dest.exists() and "skill-fetch-failed game-review" in out, out
    assert "unverified-skill-source game-review" in out


def tb_failures_and_cleanup(root: Path) -> None:
    home, clone = make_clean(root)
    base = root / "repos"
    sha = _make_repo(base, "org/demo", {"LICENSE": "MIT\n", "skills/ok/SKILL.md": "# ok\n"})
    dest = home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "game-review"
    for bad_spec, expect in [
        ({"repo": "org/demo", "commit": "0" * 40, "path": "skills/ok", "license": "MIT", "license_evidence": "LICENSE"}, "skill-fetch-failed"),
        ({"repo": "org/demo", "commit": sha, "path": "skills/missing", "license": "MIT", "license_evidence": "LICENSE"}, "path not in commit"),
        ({"repo": "org/demo", "commit": "not-a-sha", "path": "skills/ok", "license": "MIT", "license_evidence": "LICENSE"}, "invalid-skill-source"),
    ]:
        shutil.rmtree(dest, ignore_errors=True)
        m = _mini_manifest({"game-review": bad_spec})
        # Force a real run folder by also changing state
        (home / ".claude" / io.STATE_NAME).unlink(missing_ok=True)
        code, out = _go(home, clone, m, yes=True, source_base=base.as_uri())
        assert code == 0 and not dest.exists() and expect in out and "unverified-skill-source game-review" in out, out
        run = jn.runs(home)[-1]
        assert not (run / "fetch" / "game-review").exists(), "fetch dir not cleaned up"
        assert not any(e.get("target") == str(dest) for e in jn.entries(run)), "unexpected journal entry"
        lines = chk.check(state_of(home, clone), m)
        assert "missing-skill game-review" in lines and any(x.startswith("unverified-skill-source game-review") for x in lines), lines


def tb2_provenance_differs(root: Path) -> None:
    home, clone = make_clean(root)
    dest = home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "game-review"
    _w(dest / "UPSTREAM.json", {"repo": "fagemx/gstack-game", "commit": "0" * 40, "path": "skills/game-review"})
    lines = chk.check(state_of(home, clone), M)
    assert "unverified-skill-source game-review: provenance differs from manifest" in lines, lines


def tb3_universal_tech_debt(root: Path) -> None:
    home, clone = make_clean(root)
    base = root / "repos"
    _make_repo(base, "org/td", {"README.md": "MIT\n", "SKILL.md": "# td\n"})
    td = home / ".claude" / "skills" / "tech-debt-audit"
    shutil.rmtree(td)
    m = _mini_manifest({"tech-debt-audit": {"repo": "org/td", "commit": "0" * 40, "path": ".",
                                            "license": "MIT", "license_evidence": "README"}})
    (home / ".claude" / io.STATE_NAME).unlink(missing_ok=True)
    code, out = _go(home, clone, m, yes=True, source_base=base.as_uri())
    assert code == 0 and "skill-fetch-failed tech-debt-audit" in out and "unverified-skill-source tech-debt-audit" in out, out
    lines = chk.check(state_of(home, clone), m)
    assert "missing-skill tech-debt-audit" in lines and "unverified-skill-source tech-debt-audit: pinned source not fetched" in lines, lines
    # Present local copy without UPSTREAM.json: preserved byte-identical, reported local-skill-copy
    _w(td / "SKILL.md", "# my local copy\n")
    before = jn.tree_hash(td)
    _go(home, clone, m, yes=True, source_base=base.as_uri())
    assert jn.tree_hash(td) == before
    lines2 = chk.check(state_of(home, clone), m)
    assert "local-skill-copy tech-debt-audit: not fetched from the pin" in lines2, lines2
    assert not chk.is_failure("local-skill-copy tech-debt-audit: not fetched from the pin")


def tc_path_and_tar_escape(root: Path) -> None:
    assert sm_src.validate("x", {"repo": "a/b", "commit": "a" * 40, "path": "../evil", "license": "MIT", "license_evidence": "LICENSE"})
    buf = stdio.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:") as tf:
        info = tarfile.TarInfo("../escape.txt")
        info.size = 1
        tf.addfile(info, stdio.BytesIO(b"x"))
    try:
        sm_src._safe_extract(buf.getvalue(), root / "out")
        raise AssertionError("expected ValueError on tar escape")
    except ValueError as e:
        assert "unsafe archive member" in str(e)


def td_no_hooks_or_scripts(root: Path) -> None:
    home, clone = make_clean(root)
    base, marker = root / "repos", root / "pwned.txt"
    sha = _make_repo(base, "org/hooky", {
        "LICENSE": "MIT\n",
        "skills/game-review/SKILL.md": "# ok\n",
        "skills/game-review/install.sh": f"#!/bin/sh\ntouch {marker.as_posix()}\n",
        ".git/hooks/post-checkout": "",
    })
    shutil.rmtree(home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "game-review")
    m = _mini_manifest({"game-review": {"repo": "org/hooky", "commit": sha, "path": "skills/game-review",
                                        "license": "MIT", "license_evidence": "LICENSE"}})
    _go(home, clone, m, yes=True, source_base=base.as_uri())
    assert not marker.exists()


def te_personal_preserved(root: Path) -> None:
    home, clone = make_clean(root)
    personal = home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "my-personal"
    agents = home / ".agents" / "skills" / "playwright-cli"
    _w(personal / "SKILL.md", "personal\n")
    _w(agents / "SKILL.md", "agent-pw\n")
    h1, h2 = jn.tree_hash(personal), jn.tree_hash(agents)
    _go(home, clone, M, yes=True, git=lambda a: (_ for _ in ()).throw(AssertionError("git called")))
    assert jn.tree_hash(personal) == h1 and jn.tree_hash(agents) == h2


def tf_precedence_and_vendored(root: Path) -> None:
    home, clone = make_clean(root)
    # (f) local ~/.claude/skills/<name> wins over repo and pinned (no git call)
    dest = home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "game-review"
    shutil.rmtree(dest)
    _w(home / ".claude" / "skills" / "game-review" / "SKILL.md", "local-wins\n")
    _go(home, clone, M, yes=True, git=lambda a: (_ for _ in ()).throw(AssertionError("git called")))
    assert (dest / "SKILL.md").read_text() == "local-wins\n"
    # (f2) frontend skill missing locally is copied from <clone>/skills/<name> (no git call)
    fe = home / ".claude" / "skill-packs" / "plugins" / "frontend-skills" / "skills" / "animate"
    shutil.rmtree(fe)
    _w(clone / "skills" / "animate" / "SKILL.md", "vendored-animate\n")
    _go(home, clone, M, yes=True, git=lambda a: (_ for _ in ()).throw(AssertionError("git called")))
    assert (fe / "SKILL.md").read_text() == "vendored-animate\n"


def tg_h_unverified_and_dry_run(root: Path) -> None:
    home, clone = make_clean(root)
    # (g) skill with no source reports unverified-skill-source in apply and check, even when present
    _, out = _go(home, clone, M, yes=False, git=lambda a: (_ for _ in ()).throw(AssertionError("git called")))
    assert "unverified-skill-source awesome-design-md" in out, out
    lines = chk.check(state_of(home, clone), M)
    assert "unverified-skill-source awesome-design-md" in lines, lines
    # (h) dry run makes no git call even when a pinned skill is missing
    shutil.rmtree(home / ".claude" / "skill-packs" / "plugins" / "game-skills" / "skills" / "game-review")
    code, out = _go(home, clone, M, yes=False, git=lambda a: (_ for _ in ()).throw(AssertionError("git called")))
    assert code == 0 and "fetch game-review from fagemx/gstack-game@" in out, out


def ti_manifest_inventory(_root: Path) -> None:
    vendored = set(io.tools_loading._list_skill_dirs(io.CLONE / "skills"))
    pinned = set(M.get("skill_sources", {}))
    unverified = set(M.get("unverified_skills", []))
    assert unverified == {"awesome-design-md"}, unverified
    for pack in M["skills"]["packs"]:
        for name in bsp.PACKS[pack][1]:
            hits = int(name in vendored) + int(name in pinned) + int(name in unverified)
            assert hits == 1, f"{name}: vendored={name in vendored} pinned={name in pinned} unverified={name in unverified}"
    for name, spec in M["skill_sources"].items():
        err = sm_src.validate(name, spec)
        assert err is None, f"{name}: {err}"


def self_test() -> int:
    tests = [ta_fetch_and_notices, tb_failures_and_cleanup, tb2_provenance_differs, tb3_universal_tech_debt,
             tc_path_and_tar_escape, td_no_hooks_or_scripts, te_personal_preserved, tf_precedence_and_vendored,
             tg_h_unverified_and_dry_run, ti_manifest_inventory]
    for fn in tests:
        with tempfile.TemporaryDirectory() as d:
            fn(Path(d))
    print(f"sync_machine_sources_test: {len(tests)}/{len(tests)} ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
