#!/usr/bin/env python3
"""Keep this PC's Claude Code and Codex setup in line with presets/machine-manifest.json.

  python scripts/sync_machine.py check [--quiet] [--hooks]   read-only drift report
  python scripts/sync_machine.py apply | restore             not implemented yet (AIW-087 step 2)
  python scripts/sync_machine.py --test                      self-tests (temp HOME only)

check exits 0 when clean and 1 on drift; --quiet prints one summary line and always exits 0.
Lines ending in "(optional)" are reported but never fail the check. Values are never printed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_machine_check as chk  # noqa: E402
import sync_machine_io as io  # noqa: E402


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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Machine sync: check this PC against presets/machine-manifest.json.")
    ap.add_argument("--test", action="store_true", help="Run self-tests")
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check", help="Read-only drift report")
    c.add_argument("--quiet", action="store_true", help="One summary line, always exit 0")
    c.add_argument("--hooks", action="store_true", help="Replay real hook events through the registered commands")
    sub.add_parser("apply", help="Not implemented yet")
    sub.add_parser("restore", help="Not implemented yet")
    args, _ = ap.parse_known_args(argv)
    if args.test:
        from sync_machine_test import self_test  # kept in its own file so each stays under 300 lines
        from sync_machine_mcp_test import self_test as mcp_test
        return self_test() or mcp_test()
    if args.cmd == "check":
        return run_check(Path.home(), args.quiet, args.hooks)
    if args.cmd in ("apply", "restore"):
        print(f"sync_machine {args.cmd}: not implemented yet (AIW-087 step 2). Nothing was changed.", file=sys.stderr)
        return 2
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
