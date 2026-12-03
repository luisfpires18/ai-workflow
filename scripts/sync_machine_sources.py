#!/usr/bin/env python3
"""Pinned upstream skill source validation, safe fetch, notice collection, and offline verification."""
from __future__ import annotations

import io as stdio
import json
import re
import shutil
import subprocess
import tarfile
from pathlib import Path, PurePosixPath

import build_skill_packs as bsp

DEFAULT_BASE = "https://github.com/"
_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_NOTICE_RE = re.compile(r"^(LICEN[CS]E|COPYING|NOTICE|AUTHORS|ATTRIBUTION)", re.I)


def validate(name: str, spec: dict) -> str | None:
    """Return an error reason if spec is invalid, else None."""
    if not isinstance(spec, dict):
        return "spec must be an object"
    if not _REPO_RE.match(str(spec.get("repo") or "")):
        return "invalid repo"
    if not _SHA_RE.match(str(spec.get("commit") or "")):
        return "invalid commit SHA"
    path = spec.get("path")
    if not isinstance(path, str) or not path or "\\" in path or path.startswith("/") or ":" in path:
        return "invalid path"
    if ".." in PurePosixPath(path).parts:
        return "path contains '..'"
    if not str(spec.get("license") or "").strip():
        return "missing license"
    if not str(spec.get("license_evidence") or "").strip():
        return "missing license_evidence"
    return None


def run_git(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], capture_output=True, stdin=subprocess.DEVNULL, timeout=120)


def _git_ok(git, args: list[str], msg: str) -> bytes:
    r = git(args)
    if r.returncode != 0:
        err = (r.stderr or b"").decode("utf-8", errors="replace").strip().splitlines()
        raise RuntimeError(f"{msg}: {err[-1] if err else f'exit {r.returncode}'}")
    return r.stdout


def _safe_extract(tar_bytes: bytes, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    with tarfile.open(fileobj=stdio.BytesIO(tar_bytes), mode="r:") as tf:
        for m in tf.getmembers():
            p = PurePosixPath(m.name)
            if p.is_absolute() or ".." in p.parts or "\\" in m.name:
                raise ValueError(f"unsafe archive member: {m.name}")
            if m.issym() or m.islnk():
                raise ValueError(f"link member refused: {m.name}")
            if not (dest / m.name).resolve().is_relative_to(root):
                raise ValueError(f"archive member escapes dest: {m.name}")
        tf.extractall(dest, filter="data")


def _collect_notices(bare: Path, spec: dict, dest: Path, git) -> list[str]:
    commit, path, evidence = spec["commit"], spec["path"], spec["license_evidence"]
    ancestors = [""]
    if path != ".":
        parts = PurePosixPath(path).parts[:-1]
        for i in range(1, len(parts) + 1):
            ancestors.append("/".join(parts[:i]))
    ev_pat = re.compile(r"^LICEN[CS]E", re.I) if evidence.upper() == "LICENSE" else re.compile(rf"^{re.escape(evidence)}(\.md)?$", re.I)
    notices, found_ev = [], False
    ndir = dest / "UPSTREAM-NOTICES"
    for anc in ancestors:
        tree = f"{commit}:{anc}" if anc else f"{commit}^{{tree}}"
        raw = _git_ok(git, ["-C", str(bare), "ls-tree", "--name-only", tree], f"ls-tree {anc or '.'}")
        for fname in raw.decode("utf-8", errors="replace").splitlines():
            is_ev = (anc == "" and bool(ev_pat.match(fname)))
            if is_ev:
                found_ev = True
            if is_ev or _NOTICE_RE.match(fname):
                rel = f"{anc}/{fname}" if anc else fname
                out_name = f"{anc.replace('/', '__')}__{fname}" if anc else fname
                data = _git_ok(git, ["-C", str(bare), "show", f"{commit}:{rel}"], f"show {rel}")
                ndir.mkdir(parents=True, exist_ok=True)
                (ndir / out_name).write_bytes(data)
                notices.append(out_name)
    if not found_ev:
        raise ValueError(f"license evidence {evidence} not found at root of {commit[:7]}")
    return sorted(notices)


def fetch(name: str, spec: dict, dest: Path, work: Path, base: str = DEFAULT_BASE, git=run_git) -> None:
    bare, hooks = work / "repo.git", work / "empty-hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    _git_ok(git, ["init", "--bare", str(bare)], "git init")
    url = f"{base.rstrip('/')}/{spec['repo']}.git"
    _git_ok(git, ["-C", str(bare), "-c", f"core.hooksPath={hooks}", "fetch", "--depth", "1", "--no-tags", url, spec["commit"]], "fetch failed")
    got = _git_ok(git, ["-C", str(bare), "rev-parse", "FETCH_HEAD^{commit}"], "rev-parse FETCH_HEAD").decode().strip()
    if got != spec["commit"]:
        raise ValueError(f"FETCH_HEAD {got[:7]} != pinned {spec['commit'][:7]}")
    tree = f"{spec['commit']}^{{tree}}" if spec["path"] == "." else f"{spec['commit']}:{spec['path']}"
    r = git(["-C", str(bare), "rev-parse", "--verify", tree])
    if r.returncode != 0:
        raise ValueError("path not in commit")
    tar_bytes = _git_ok(git, ["-C", str(bare), "archive", "--format=tar", tree], "git archive")
    _safe_extract(tar_bytes, dest)
    if not (dest / "SKILL.md").is_file():
        raise ValueError("SKILL.md missing at top of skill tree")
    notices = _collect_notices(bare, spec, dest, git)
    meta = {"repo": spec["repo"], "commit": spec["commit"], "path": spec["path"],
            "license": spec["license"], "license_evidence": spec["license_evidence"], "notices": notices}
    (dest / "UPSTREAM.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")


def fetch_skill(c, name: str, spec: dict, dest: Path, base: str = DEFAULT_BASE, git=run_git) -> bool:
    err = validate(name, spec)
    if err:
        c.notes += [f"invalid-skill-source {name}: {err}", f"unverified-skill-source {name}"]
        return False
    if not c.j:
        c.changes.append(f"fetch {name} from {spec['repo']}@{spec['commit'][:7]} ({spec['license']})")
        return True
    work = c.j.run / "fetch" / name
    staged = work / "tree"
    try:
        fetch(name, spec, staged, work, base=base, git=git)
        c.copy_new(dest, lambda t, s=staged: shutil.copytree(s, t))
        return True
    except Exception as e:
        c.notes += [f"skill-fetch-failed {name}: {e}", f"unverified-skill-source {name}"]
        return False
    finally:
        if work.exists():
            bsp._rmtree(work)


def _check_pinned(name: str, present: bool, up: dict | None, spec: dict) -> list[str]:
    if not present:
        return [f"missing-skill {name}", f"unverified-skill-source {name}: pinned source not fetched"]
    if up is None:
        return [f"local-skill-copy {name}: not fetched from the pin"]
    if (up.get("repo"), up.get("commit"), up.get("path")) != (spec["repo"], spec["commit"], spec["path"]):
        return [f"unverified-skill-source {name}: provenance differs from manifest"]
    return []


def check_sources(state: dict, manifest: dict) -> list[str]:
    """Offline verification of required universal and pack skills."""
    s = manifest.get("skills", {})
    srcs = manifest.get("skill_sources", {})
    vendored = state["vendored"]
    out: list[str] = []
    for name in s.get("universal", []):
        present = name in state["skills"]
        if name in srcs:
            out += _check_pinned(name, present, state.get("skill_upstreams", {}).get(name), srcs[name])
        elif not present:
            out.append(f"missing-skill {name}")
            if name not in vendored:
                out.append(f"unverified-skill-source {name}")
    for pack in s.get("packs", []):
        if pack not in state["packs"]:
            out.append(f"missing-pack {pack}")
        ps = state.get("pack_skills", {}).get(pack, {})
        for name in bsp.PACKS.get(pack, ("", []))[1]:
            present = name in ps
            if name in srcs:
                out += _check_pinned(name, present, ps.get(name), srcs[name])
            elif name in vendored:
                if not present:
                    out.append(f"missing-skill {name}")
            else:
                if not present:
                    out.append(f"missing-skill {name}")
                out.append(f"unverified-skill-source {name}")
    return out
