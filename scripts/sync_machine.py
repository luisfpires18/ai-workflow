#!/usr/bin/env python3
"""Keep this PC's Claude Code and Codex setup in line with presets/machine-manifest.json.

  python scripts/sync_machine.py check [--quiet] [--hooks]   read-only drift report
  python scripts/sync_machine.py apply [--yes [--prune] [--overwrite-skills]]   dry run unless --yes
  python scripts/sync_machine.py restore [<timestamp>]       list run folders, or undo one run
  python scripts/sync_machine.py --test                      self-tests (temp HOME only)

check exits 0 when clean and 1 on drift; --quiet prints one summary line and always exits 0.
Lines ending in "(optional)" are reported but never fail the check. Values are never printed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_machine_apply as sm_apply  # noqa: E402
import sync_machine_check as chk  # noqa: E402
import sync_machine_io as io  # noqa: E402
import sync_machine_journal as jn  # noqa: E402


def run_check(home: Path, quiet: bool = False, hooks: bool = False, manifest: dict | None = None,
              clone: Path = io.CLONE) -> int:
    manifest = manifest if manifest is not None else io.load_manifest()
    state = io.read_state(home, manifest, clone)
    lines = chk.check(state, manifest)
    if hooks:
        for label, fail in chk.replay_hooks(state["settings"], manifest):
            lines.append(f"hook-probe {label}: {fail or 'ok'}")
    failures = [x for x in lines if chk.is_failure(x)]
    if quiet:
        io.emit(f"machine-sync: {len(failures)} drift items, run python \"{clone.as_posix()}/scripts/sync_machine.py\" check"
                if failures else "machine-sync: clean")
        return 0
    for line in lines:
        io.emit(line)
    io.emit(f"check: {len(failures)} drift, {len(lines) - len(failures)} optional or ok" if lines else "check: clean")
    return 1 if failures else 0


def run_restore(home: Path, ts: str | None, runner=sm_apply.cli) -> int:
    if ts:
        return jn.restore(home, ts, runner)
    found = jn.runs(home)
    for r in found:
        io.emit(r.name + ("  (incomplete)" if r.name == jn.incomplete(home) else ""))
    io.emit(f"restore: {len(found)} run folders" + ("; run: restore <timestamp>" if found else ""))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Machine sync: check this PC against presets/machine-manifest.json.")
    ap.add_argument("--test", action="store_true", help="Run self-tests")
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check", help="Read-only drift report")
    c.add_argument("--quiet", action="store_true", help="One summary line, always exit 0")
    c.add_argument("--hooks", action="store_true", help="Replay real hook events through the registered commands")
    a = sub.add_parser("apply", help="Show planned changes; --yes applies them with a journal and backups")
    a.add_argument("--yes", action="store_true", help="Write the changes")
    a.add_argument("--prune", action="store_true", help="Also uninstall retired plugins and marketplaces (not reversible)")
    a.add_argument("--overwrite-skills", action="store_true", help="Replace vendored skills that differ from the repo")
    r = sub.add_parser("restore", help="List run folders, or undo the run <timestamp>")
    r.add_argument("timestamp", nargs="?")
    args, _ = ap.parse_known_args(argv)
    if args.test:
        from sync_machine_test import self_test  # kept in its own file so each stays under 300 lines
        from sync_machine_mcp_test import self_test as mcp_test
        from sync_machine_safety_test import self_test as safety_test
        from sync_machine_crash_test import self_test as crash_test
        from sync_machine_sources_test import self_test as sources_test
        from sync_machine_agents_test import self_test as agents_test
        from sync_machine_claude_test import self_test as claude_test
        from agent_profiles_test import main as profiles_test  # profile rules ride the CI `--test` run; checks.sh is protected
        return self_test() or mcp_test() or safety_test() or crash_test() or sources_test() or agents_test() or claude_test() or profiles_test()
    if args.cmd == "check":
        return run_check(Path.home(), args.quiet, args.hooks)
    if args.cmd == "apply":
        return sm_apply.apply(Path.home(), yes=args.yes, prune=args.prune, overwrite=args.overwrite_skills)
    if args.cmd == "restore":
        return run_restore(Path.home(), args.timestamp)
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
