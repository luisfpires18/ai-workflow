#!/usr/bin/env python3
"""sync_machine apply: dry run by default; --yes journals every change (sync_machine_journal). Fixed order: 1 run folder,
2 skill packs, 3 marketplaces, 4 plugins (CLI), 5-6 settings.json merge (last writer), 7 Codex, 8 hook probes, state."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import build_skill_packs as bsp
import sync_machine_check as chk
import sync_machine_io as io
import sync_machine_journal as jn
import sync_machine_sources as sm_src

_load = io.preset_apply._load_json
cli = io.cli


def _new_pack(tmp: Path, pack: str, desc: str) -> None:
    (tmp / "skills").mkdir(parents=True)
    bsp._write_json(tmp / ".claude-plugin" / "plugin.json",
                    {"name": pack, "version": "1.0.0", "description": desc, "skills": "./skills/"})


def reconcile_skills(c: jn.Ctx) -> None:
    """Copy-only: never moves or deletes a skill and never calls build_skill_packs.build_packs."""
    packs, skills = c.home / ".claude" / "skill-packs", c.home / ".claude" / "skills"
    sources = [p.name for p in skills.iterdir() if p.is_dir()] if skills.is_dir() else []
    pinned = c.m.get("skill_sources", {})
    base, git = c.source_base or sm_src.DEFAULT_BASE, c.git or sm_src.run_git
    for pack, (desc, names) in bsp.PACKS.items():
        pdir = packs / "plugins" / pack
        if not pdir.is_dir():
            c.copy_new(pdir, lambda t, p=pack, d=desc: _new_pack(t, p, d))
        for name in sorted(set(names) | {s for s in sources if bsp._pack_for(s) == pack}):
            dest = pdir / "skills" / name
            if dest.exists():
                if name not in pinned and not (c.clone / "skills" / name).is_dir() and name in names:
                    c.notes.append(f"unverified-skill-source {name}")
                continue
            if (skills / name).is_dir():
                c.copy_new(dest, lambda t, s=skills / name: shutil.copytree(s, t))
            elif (c.clone / "skills" / name).is_dir():
                c.copy_new(dest, lambda t, s=c.clone / "skills" / name: shutil.copytree(s, t))
            elif name in pinned:
                sm_src.fetch_skill(c, name, pinned[name], dest, base=base, git=git)
            else:
                c.notes.append(f"unverified-skill-source {name}")
    mj = packs / ".claude-plugin" / "marketplace.json"
    cur = _load(mj)
    want = [{"name": p, "source": f"./plugins/{p}", "description": d, "version": "1.0.0"} for p, (d, _) in bsp.PACKS.items()]
    have = {e.get("name"): e for e in cur.get("plugins", [])}
    if not cur or any(have.get(w["name"], {}).get("source") != w["source"] for w in want):
        keep = [e for e in cur.get("plugins", []) if e.get("name") not in bsp.PACKS
                and e.get("source") and (packs / e["source"]).is_dir()]
        doc = {"name": "lp-skill-packs", "owner": {"name": "luisfpires18"}, **cur, "plugins": want + keep}
        c.write(mj, json.dumps(doc, indent=2) + "\n")
    for name in c.m["skills"]["universal"]:
        src, dest = c.clone / "skills" / name, skills / name
        if src.is_dir():
            if not dest.exists():
                c.copy_new(dest, lambda t, s=src: shutil.copytree(s, t))
            elif jn.tree_hash(dest) != jn.tree_hash(src) and c.overwrite:
                c.replace_dir(src, dest)
            elif jn.tree_hash(dest) != jn.tree_hash(src):
                c.notes.append(f"stale-skill {name}: differs from the repo copy (--overwrite-skills replaces it)")
        elif name in pinned:
            if not dest.exists():
                sm_src.fetch_skill(c, name, pinned[name], dest, base=base, git=git)
        elif not dest.exists():
            c.notes.append(f"unverified-skill-source {name}")


def reconcile_agents(c: jn.Ctx) -> None:
    """Copy manifest agents/<name>.md to ~/.claude/agents; only manifest names are touched (skills pattern)."""
    for name in c.m.get("agents", []):
        src, dest = c.clone / "agents" / f"{name}.md", c.home / ".claude" / "agents" / f"{name}.md"
        if not src.is_file():
            c.notes.append(f"missing-agent-source {name}")
        elif not dest.exists():
            c.copy_new(dest, lambda t, s=src: shutil.copy2(s, t))
        elif dest.read_bytes() != src.read_bytes():
            if c.overwrite:
                c.replace_dir(src, dest)
            else:
                c.notes.append(f"stale-agent {name}: differs from the repo copy (--overwrite-skills replaces it)")


def step_marketplaces(c: jn.Ctx) -> None:
    known = _load(c.home / ".claude" / "plugins" / "known_marketplaces.json")
    for name, spec in c.m["marketplaces"].items():
        if spec.get("builtin") or spec.get("optional"):
            continue
        if name in known and chk._source_ok(spec, known[name].get("source", {}), c.home):
            continue
        if name in known:  # wrong source: remove the entry first so add registers the manifest source
            old = known[name].get("source", {})
            c.cli("marketplace-remove", name, ["plugin", "marketplace", "remove", name],
                  ["plugin", "marketplace", "add", old.get("repo") or old.get("url") or old.get("path")],
                  ["plugin", "marketplace", "list", "--json"])
        src = spec.get("github") or spec.get("git") or spec["directory"].replace("${HOME}", str(c.home))
        c.cli("marketplace-add", name, ["plugin", "marketplace", "add", src],
              ["plugin", "marketplace", "remove", name], ["plugin", "marketplace", "list", "--json"])


def step_plugins(c: jn.Ctx) -> None:
    p, pl = c.m["plugins"], c.home / ".claude" / "plugins"
    installed, known = set(_load(pl / "installed_plugins.json").get("plugins", {})), _load(pl / "known_marketplaces.json")
    builtin = {n for n, s in c.m["marketplaces"].items() if s.get("builtin") and n not in known}
    excluded = io.excluded_plugins(c.home, c.m)
    c.notes += [f"excluded-plugin {x}: NOT APPLICABLE" for x in p["domain_off"] if x in excluded]
    want = [x for x in p["core_on"] + [d for d in p["domain_off"] if d not in excluded]
            if x not in installed and x.partition("@")[2] not in builtin]
    for pid in want:
        c.cli("plugin-install", pid, ["plugin", "install", pid], ["plugin", "uninstall", pid], ["plugin", "list", "--json"])
    listed = io.parse_cli_json_ids(*c.runner(["plugin", "list", "--json"]), key="id") if (c.j and want) or c.prune else set()
    miss = [x for x in want if c.j and x not in listed]
    if miss:
        raise RuntimeError("not listed by claude plugin list --json after install: " + ", ".join(miss))
    if not c.prune:
        return
    new = [x for x in p["core_on"] if x.endswith("@ai-toolkits")]
    absent = [x for x in new if x not in listed]
    if absent:
        c.notes.append(f"prune skipped: {len(absent)} of {len(new)} @ai-toolkits ids not installed")
        return
    old = sorted(x for x in installed if x.endswith("@token-saving-mods") or x.partition("@")[0] in p["retired_names"])
    for pid in old:
        c.cli("plugin-uninstall", pid, ["plugin", "uninstall", pid])
        c.notes.append(f"not reversible by restore; re-add with: claude plugin install {pid}")
    for name in [m for m in c.m["retired_marketplaces"] if m in known]:
        src = known[name].get("source", {})
        c.cli("marketplace-remove", name, ["plugin", "marketplace", "remove", name])
        c.notes.append(f"not reversible by restore; re-add with: claude plugin marketplace add "
                       f"{src.get('repo') or src.get('url') or src.get('path')}")


def merge_settings(s: dict, m: dict, clone: Path, prune: bool, excluded: set[str] = frozenset()) -> None:
    """Steps 5-6 on a fresh copy: enabledPlugins booleans and our hook entries. No other key is touched."""
    p, ep = m["plugins"], s.setdefault("enabledPlugins", {})
    for pid in p["core_on"]:
        ep[pid] = True
    for pid in p["domain_off"]:
        if pid not in excluded:
            ep[pid] = False
    for pid in list(ep):
        name, _, market = pid.partition("@")
        if ep[pid] and (pid in p["optional_off"] or name in p["retired_names"] or market in m["retired_marketplaces"]
                        or any(pid.endswith(old) for old in p["renamed"])):
            ep[pid] = False
    hooks, want_dir = s.setdefault("hooks", {}), chk.tools_dir(clone)
    for h in m["hooks"]:
        blocks = hooks.setdefault(h["event"], [])
        block = next((b for b in blocks if (b.get("matcher") or "") == h["matcher"]), None)
        if block is None:
            block = {"matcher": h["matcher"], "hooks": []}
            blocks.append(block)
        entry = next((e for e in block.setdefault("hooks", []) if (io.script_of(e.get("command", "")) or ("", ""))[1] == h["script"]), None)
        if entry is None:
            block["hooks"].append({"type": "command", "command": io.hook_command(h["script"], clone), "timeout": h["timeout"]})
        elif io.script_of(entry["command"])[0] != want_dir:
            entry["command"] = io.hook_command(h["script"], clone)  # only the stale string; position and timeout kept
    if prune:  # drop only our own entries (scripts in this clone) that the manifest no longer lists
        ours = {(h["event"], h["matcher"], h["script"]) for h in m["hooks"]}
        for event, blocks in hooks.items():
            for b in blocks:
                b["hooks"] = [e for e in b.get("hooks", []) if not (sc := io.script_of(e.get("command", "")))
                              or sc[0] != want_dir or (event, b.get("matcher") or "", sc[1]) in ours]


def step_merge(c: jn.Ctx) -> None:
    path = c.home / ".claude" / "settings.json"
    s = _load(path)
    before = json.dumps(s, sort_keys=True)
    merge_settings(s, c.m, c.clone, c.prune, io.excluded_plugins(c.home, c.m))
    if json.dumps(s, sort_keys=True) != before:
        c.write(path, json.dumps(s, indent=2) + "\n")


def fix_table(text: str, name: str, want: dict) -> str:
    """Append the managed table or set its managed key lines; other lines and tables stay byte-identical.
    shortcut: line-level edit of one table with single-line values, upgrade to tomlkit if more Codex tables become managed."""
    lines = text.splitlines()
    heads = {f"[mcp_servers.{name}]", f'[mcp_servers."{name}"]'}
    kv = {k: f"{k} = {json.dumps(v)}" for k, v in want.items()}
    start = next((i for i, x in enumerate(lines) if x.strip() in heads), None)
    if start is None:
        return "\n".join(lines + ([""] if lines and lines[-1].strip() else []) + [f"[mcp_servers.{name}]", *kv.values()]) + "\n"
    for k, line in kv.items():
        end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
        i = next((i for i in range(start + 1, end) if re.match(rf'\s*"?{re.escape(k)}"?\s*=', lines[i])), None)
        if i is None:
            lines.insert(max(i for i in range(start, end) if lines[i].strip()) + 1, line)
        else:
            lines[i] = line
    return "\n".join(lines) + "\n"


def step_codex(c: jn.Ctx) -> None:
    path = c.home / ".codex" / "config.toml"
    if not path.parent.is_dir():
        c.notes.append("codex: ~/.codex not found, skipped")
        return
    have, text = io.read_codex(c.home, c.m), path.read_text(encoding="utf-8") if path.is_file() else ""
    new = text
    for name, want in c.m["mcp"]["codex"].items():
        if have.get(name) != want:
            new = fix_table(new, name, want)
    if new != text:
        servers = tomllib.loads(new).get("mcp_servers", {})  # a parse error aborts the step, file unchanged
        bad = [n for n, w in c.m["mcp"]["codex"].items() if any(servers.get(n, {}).get(k) != v for k, v in w.items())]
        if bad:
            raise ValueError(f"codex table edit did not validate: {', '.join(bad)}")
        c.write(path, new)


def step_state(c: jn.Ctx) -> None:
    if c.j and c.probe:
        settings = _load(c.home / ".claude" / "settings.json")
        bad = [(label, fail) for label, fail in chk.replay_hooks(settings, c.m) if fail]
        c.notes += [f"hook-probe {label}: {fail}" for label, fail in bad]
        if bad:
            raise RuntimeError(f"{len(bad)} mandatory hook probe(s) failed")
    path, cur = c.home / ".claude" / io.STATE_NAME, _load(c.home / ".claude" / io.STATE_NAME)
    want = {"manifest_sha256": io.manifest_sha256(), "clone": c.clone.as_posix()}
    if any(cur.get(k) != v for k, v in want.items()):
        applied = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        c.write(path, json.dumps({**want, "applied_at": applied}, indent=2) + "\n")


STEPS = [(2, reconcile_skills), (2, reconcile_agents), (3, step_marketplaces), (4, step_plugins),
         (6, step_merge), (7, step_codex), (8, step_state)]


def _run(c: jn.Ctx) -> int:
    for n, fn in STEPS:
        try:
            fn(c)
        except Exception as e:
            c.notes.append(f"step {n} failed: {e}")
            return n
    return 0


def _show(c: jn.Ctx, setup: list[str]) -> None:
    for line in [("step: " if c.j else "plan: ") + x for x in c.changes] + c.notes + setup:
        io.emit(line)


def apply(home: Path, clone: Path = io.CLONE, manifest: dict | None = None, yes: bool = False, prune: bool = False,
          overwrite: bool = False, runner=cli, probe: bool = True, source_base: str | None = None, git=None) -> int:
    m = manifest if manifest is not None else io.load_manifest()
    ts = jn.incomplete(home) if yes else None
    if ts:
        io.emit(f"apply refused: run {ts} did not finish; run: python scripts/sync_machine.py restore {ts}", sys.stderr)
        return 1
    setup = [x for x in chk.check_mcp(io.read_state(home, m, clone), m) if x.startswith("needs-setup")]
    dry = jn.Ctx(home, clone, m, runner, None, prune, overwrite, source_base=source_base, git=git)  # j=None: dry run
    failed = _run(dry)
    if failed or not dry.changes or not yes:
        bad = [(l, f) for l, f in chk.replay_hooks(_load(home / ".claude" / "settings.json"), m) if f] if not failed and not dry.changes and probe else []
        dry.notes += [f"hook-probe {l}: {f}" for l, f in bad]
        _show(dry, setup)
        io.emit(f"dry run stopped at step {failed}; nothing written" if failed
                else f"hook probes failed ({len(bad)}); apply not clean" if bad
                else "no changes" if not dry.changes
                else f"dry run: {len(dry.changes)} changes, nothing written. Rerun with --yes to apply.")
        return 1 if (failed or bad) else 0
    j = jn.Journal(home)
    try:
        failed = _run(c := jn.Ctx(home, clone, m, runner, j, prune, overwrite, probe, source_base=source_base, git=git))
    finally:
        j.close()
    _show(c, setup)
    io.emit(f"apply stopped at step {failed}; run: python scripts/sync_machine.py restore {j.run.name}" if failed
            else f"applied; backup and journal in {j.run}")
    return 1 if failed else 0
