#!/usr/bin/env python3
"""Run folders, write-ahead journal and restore for sync_machine apply.

Each apply --yes that changes anything gets ~/.claude/ai-workflow-backups/<UTC ts>/ holding copies of the six
files apply or the Claude CLI may change, and journal.jsonl. Every operation logs an intent (fsynced) before it
runs and done or failed after, so a crash always leaves an intent. restore walks the intents in reverse."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
from pathlib import Path

import sync_machine_io as io

KEEP_RUNS = 5


class Unrecoverable(Exception):
    pass


def backups(home: Path) -> Path:
    return home / ".claude" / "ai-workflow-backups"


def snap_files(home: Path) -> list[Path]:
    c = home / ".claude"
    return [c / "settings.json", c / io.STATE_NAME, home / ".codex" / "config.toml",
            c / "plugins" / "known_marketplaces.json", c / "plugins" / "installed_plugins.json",
            c / "skill-packs" / ".claude-plugin" / "marketplace.json", c / "CLAUDE.md"]


def atomic_write(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def rm(path: Path) -> bool:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif path.exists() or path.is_symlink():
        path.unlink()
    else:
        return False
    return True


def runs(home: Path) -> list[Path]:
    root = backups(home)
    return sorted(p for p in root.iterdir() if (p / "journal.jsonl").is_file()) if root.is_dir() else []


def entries(run: Path) -> list[dict]:
    lines = (run / "journal.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(x) for x in lines if x.strip()]


def incomplete(home: Path) -> str | None:
    """Timestamp of the newest run if its last entry is an intent with no done (a crash), else None."""
    rs = runs(home)
    e = entries(rs[-1]) if rs else []
    return rs[-1].name if e and e[-1]["phase"] == "intent" else None


class Journal:
    def __init__(self, home: Path):
        root, ts = backups(home), time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        run, n = root / ts, 1
        while run.exists():
            run, n = root / f"{ts}-{n}", n + 1
        (run / "files").mkdir(parents=True)
        absent = []
        for f in snap_files(home):
            rel = f.relative_to(home)
            if f.is_file():
                (run / "files" / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, run / "files" / rel)
            else:
                absent.append(rel.as_posix())
        (run / "snapshot.json").write_text(json.dumps({"absent": absent}), encoding="utf-8")
        self.run, self.seq = run, 0
        self.f = (run / "journal.jsonl").open("a", encoding="utf-8")
        for old in runs(home)[:-KEEP_RUNS]:  # the newest is this run, never pruned
            shutil.rmtree(old)

    def log(self, entry: dict) -> None:
        self.f.write(json.dumps(entry) + "\n")
        self.f.flush()
        os.fsync(self.f.fileno())

    def op(self, kind: str, target: str, undo, fn) -> None:
        self.seq += 1
        self.log({"seq": self.seq, "phase": "intent", "kind": kind, "target": target, "undo": undo})
        try:
            fn()
        except Exception:  # SystemExit/KeyboardInterrupt pass through: the intent stays open, like a crash
            self.log({"seq": self.seq, "phase": "failed"})
            raise
        self.log({"seq": self.seq, "phase": "done"})

    def close(self) -> None:
        self.f.close()


def _undo(e: dict, done: bool, runner) -> str | None:
    kind, target, u = e["kind"], e["target"], e.get("undo")
    if kind == "file-write":  # the snapshot copy-back below restores the content
        rm(Path(target + ".tmp"))
        return None
    if u is None:
        return f"not reversible {kind} {target}"
    if "args" in u:
        if not done:
            code, out = runner(u["probe"])
            key = "name" if "marketplace" in u["probe"] else "id"
            if target not in io.parse_cli_json_ids(code, out, key=key):
                return f"skip {kind} {target}: probe shows it was not applied"
        code, out = runner(u["args"])
        if code:
            detail = f": {out.strip()[:200]}" if (out or "").strip() else ""
            raise RuntimeError(f"claude {' '.join(u['args'])} exited {code}{detail}")
        return f"undone {kind} {target}"
    p, tmp = Path(u["path"]), Path(u["tmp"])
    if kind == "path-created":
        hit = rm(tmp) | rm(p)
        return f"undone {kind} {target}" if hit else None
    bk = Path(u["backup"])  # path-replaced: decide by what exists, never by step number
    if not bk.exists():
        if p.exists():
            rm(tmp)
            return f"undone {kind} {target}: original untouched"
        raise Unrecoverable(f"unrecoverable-skill {p.name}: original and backup missing; kept {tmp}")
    rm(p)
    os.replace(bk, p)
    rm(tmp)
    return f"undone {kind} {target}: original moved back"


def restore(home: Path, ts: str, runner) -> int:
    run = backups(home) / ts
    if not (run / "journal.jsonl").is_file():
        io.emit(f"restore: no run folder {ts}")
        return 1
    log = entries(run)
    status = {e["seq"]: e["phase"] for e in log if e["phase"] in ("done", "failed")}
    bad = 0
    for e in reversed([x for x in log if x["phase"] == "intent"]):
        try:
            msg = _undo(e, status.get(e["seq"]) == "done", runner)
        except Unrecoverable as ex:
            io.emit(str(ex))
            return 1  # stop: delete nothing more, touch no snapshot
        except Exception as ex:
            msg, bad = f"undo-failed {e['kind']} {e['target']}: {ex}", 1
        if msg:
            io.emit(msg)
    absent = json.loads((run / "snapshot.json").read_text(encoding="utf-8"))["absent"]
    for f in snap_files(home):
        rel = f.relative_to(home).as_posix()
        if rel in absent:
            if rm(f):
                io.emit(f"deleted {rel} (absent before apply)")
        elif not (run / "files" / rel).is_file():  # older snapshot that never tracked this file
            io.emit(f"not tracked by snapshot {ts}: {rel} left as is")
        else:
            f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(run / "files" / rel, f)
            io.emit(f"restored {rel}")
    with (run / "journal.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"seq": len(log) + 1, "phase": "restored"}) + "\n")
    return bad


class Ctx:
    """One pass over the steps. j is None for the dry run: every write helper then only records the change."""

    def __init__(self, home, clone, manifest, runner, j=None, prune=False, overwrite=False, probe=True,
                 source_base=None, git=None):
        self.home, self.clone, self.m, self.runner, self.j = home, clone, manifest, runner, j
        self.prune, self.overwrite, self.probe = prune, overwrite, probe
        self.source_base, self.git = source_base, git
        self.ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        self.changes: list[str] = []
        self.notes: list[str] = []

    def ensure_dir(self, d: Path) -> None:
        missing = []
        while not d.exists():
            missing.append(d)
            d = d.parent
        for p in reversed(missing):
            self.j.op("path-created", str(p), {"path": str(p), "tmp": str(p)}, p.mkdir)

    def write(self, path: Path, text: str) -> None:
        self.changes.append(f"write {path}")
        if self.j:
            self.ensure_dir(path.parent)
            self.j.op("file-write", str(path), None, lambda: atomic_write(path, text))

    def copy_new(self, dest: Path, make) -> None:
        """make(tmp) fills a fresh dir; it lands at dest by one rename, so a partial copy is only ever the tmp dir."""
        self.changes.append(f"create {dest}")
        if not self.j:
            return
        self.ensure_dir(dest.parent)
        tmp = dest.with_name(f"{dest.name}.tmp-{self.ts}")

        def go():
            make(tmp)
            os.rename(tmp, dest)
        self.j.op("path-created", str(dest), {"path": str(dest), "tmp": str(tmp)}, go)

    def replace_dir(self, src: Path, dest: Path) -> None:
        self.changes.append(f"replace {dest} (old copy kept in the run folder)")
        if not self.j:
            return
        tmp, bk = dest.with_name(f"{dest.name}.tmp-{self.ts}"), self.j.run / "skills" / dest.name

        def go():
            shutil.copytree(src, tmp) if src.is_dir() else shutil.copy2(src, tmp)  # dirs (skills) or files (agents)
            bk.parent.mkdir(exist_ok=True)
            os.rename(dest, bk)
            os.rename(tmp, dest)
        self.j.op("path-replaced", str(dest), {"path": str(dest), "tmp": str(tmp), "backup": str(bk)}, go)

    def cli(self, kind: str, target: str, args: list[str], undo=None, probe=None) -> None:
        self.changes.append("claude " + " ".join(args))
        if not self.j:
            return

        def go():
            code, out = self.runner(args)
            if code:
                detail = f": {out.strip()[:200]}" if (out or "").strip() else ""
                raise RuntimeError(f"claude {' '.join(args)} exited {code}{detail}")
        self.j.op(kind, target, {"args": undo, "probe": probe} if undo else None, go)


def tree_hash(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        h.update(p.relative_to(root).as_posix().encode())
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()
