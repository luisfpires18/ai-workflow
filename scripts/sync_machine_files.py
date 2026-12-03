#!/usr/bin/env python3
"""sync_machine apply step 2: skill packs and role agents copied from the clone into ~/.claude (split from sync_machine_apply)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import build_skill_packs as bsp
import sync_machine_io as io
import sync_machine_journal as jn
import sync_machine_sources as sm_src
_load = io.preset_apply._load_json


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
