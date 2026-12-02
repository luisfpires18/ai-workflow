#!/usr/bin/env python3
"""Organize domain skills from ~/.claude/skills/ into toggleable lp-skill-packs plugins."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import tempfile
from pathlib import Path


def _rmtree(path: Path) -> None:
    target = str(path.resolve())
    if os.name == "nt" and not target.startswith("\\\\?\\"):
        target = "\\\\?\\" + target

    def _onerr(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)

    shutil.rmtree(target, onerror=_onerr)

PACKS: dict[str, tuple[str, list[str]]] = {
    "game-skills": (
        "Game design audits, review, asset enhancement, and Blender image-to-3D skills.",
        [
            "blender-image-to-3d",
            "decision-flow-audit",
            "elegance-audit",
            "emotion-engine-audit",
            "game-assets-enhancer",
            "game-design-director",
            "game-feel-audit",
            "game-interface-audit",
            "game-narrative-tools",
            "game-review",
            "multiplayer-dynamics-audit",
            "playtest-protocol",
            "reward-psychology-audit",
            "skill-curve-audit",
        ],
    ),
    "godot-skills": (
        "Godot genre and system skills.",
        [
            "godot-ability-system",
            "godot-audio-systems",
            "godot-combat-system",
            "godot-genre-action-rpg",
            "godot-genre-rts",
            "godot-procedural-generation",
            "godot-tilemap-mastery",
        ],
    ),
    "frontend-skills": (
        "Frontend QA, Playwright CLI, design guidelines, and web animation skills.",
        [
            "animate",
            "animation-performance",
            "animation-vocabulary",
            "apple-design",
            "ask-sonner",
            "awesome-design-md",
            "break-ui",
            "emil-design-eng",
            "find-animation-opportunities",
            "image-to-code",
            "improve-animations",
            "mobile-native",
            "pick-ui-library",
            "playwright-cli",
            "prototype",
            "review-animations",
            "web-design-guidelines",
        ],
    ),
    "pixijs-skills": (
        "PixiJS v8 rendering, scene graph, and performance skills.",
        ["pixijs"],  # plus any pixijs-* prefix matched dynamically
    ),
}
REMOVE_SKILLS = {
    # Duplicates of installed plugins
    "caveman",
    "humanizer",
    "impeccable",
    "prompt-master",
    "taste-skill",
    # Accidental repo-dev skill from microsoft/playwright-cli
    "dev",
    # Unused mobile/native/overlapping skills (copies remain in ai-workflow/skills/)
    "animate-expo",
    "write-swift",
    "huashu-design",
    # Broken Windows symlink folders (no SKILL.md)
    "music",
    "setup-api-key",
    "sound-effects",
    "text-to-speech",
}


def _pack_for(skill_name: str) -> str | None:
    if skill_name == "pixijs" or skill_name.startswith("pixijs-"):
        return "pixijs-skills"
    for pack, (_, names) in PACKS.items():
        if skill_name in names:
            return pack
    return None


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def build_packs(home: Path, repo_root: Path, *, dry_run: bool = False) -> dict:
    skills_dir = home / ".claude" / "skills"
    packs_root = home / ".claude" / "skill-packs"
    moved, removed, kept = [], [], []

    # 1. Move domain skills into packs and drop duplicates/broken dirs
    if skills_dir.is_dir():
        for entry in sorted(skills_dir.iterdir()):
            if not entry.is_dir() or entry.name == "synced":
                continue
            if entry.name == ".trash" or entry.name in REMOVE_SKILLS:
                removed.append(entry.name)
                if not dry_run:
                    _rmtree(entry)
                continue
            pack = _pack_for(entry.name)
            if pack:
                dest = packs_root / "plugins" / pack / "skills" / entry.name
                moved.append((entry.name, pack))
                if not dry_run:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.exists():
                        _rmtree(dest)
                    shutil.move(str(entry), str(dest))
            else:
                kept.append(entry.name)

    # 2. Remove accidental `dev` from ~/.agents/skills/
    agents_dev = home / ".agents" / "skills" / "dev"
    if agents_dev.is_dir():
        removed.append("~/.agents/skills/dev")
        if not dry_run:
            _rmtree(agents_dev)

    # 3. Ensure stop-slop is available universally
    stop_src = repo_root / "skills" / "stop-slop"
    stop_dst = skills_dir / "stop-slop"
    if stop_src.is_dir() and not stop_dst.exists():
        kept.append("stop-slop (copied)")
        if not dry_run:
            shutil.copytree(stop_src, stop_dst)

    # 4. Write plugin.json + marketplace.json manifests
    if not dry_run:
        plugins_meta = []
        for pack, (desc, _) in PACKS.items():
            pdir = packs_root / "plugins" / pack
            (pdir / "skills").mkdir(parents=True, exist_ok=True)
            _write_json(pdir / ".claude-plugin" / "plugin.json", {
                "name": pack,
                "version": "1.0.0",
                "description": desc,
                "skills": "./skills/",
            })
            plugins_meta.append({
                "name": pack,
                "source": f"./plugins/{pack}",
                "description": desc,
                "version": "1.0.0",
            })
        _write_json(packs_root / ".claude-plugin" / "marketplace.json", {
            "name": "lp-skill-packs",
            "owner": {"name": "luisfpires18"},
            "plugins": plugins_meta,
        })

        # 5. Register local directory marketplace & default-OFF entries in ~/.claude/settings.json
        settings_path = home / ".claude" / "settings.json"
        settings = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.is_file() else {}
        settings.setdefault("extraKnownMarketplaces", {})["lp-skill-packs"] = {
            "source": {"source": "directory", "path": str(packs_root)}
        }
        ep = settings.setdefault("enabledPlugins", {})
        for pack in PACKS:
            ep.setdefault(f"{pack}@lp-skill-packs", False)
        _write_json(settings_path, settings)

    return {"moved": moved, "removed": removed, "kept": kept, "packs_root": str(packs_root)}


def _run_tests() -> int:
    with tempfile.TemporaryDirectory() as td:
        home = Path(td) / "home"
        repo = Path(td) / "repo"
        for s in ("code-audit", "game-review", "godot-genre-rts", "playwright-cli", "pixijs-math", "caveman", "dev"):
            d = home / ".claude" / "skills" / s
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"# {s}\n", encoding="utf-8")
        (home / ".agents" / "skills" / "dev").mkdir(parents=True)
        (repo / "skills" / "stop-slop").mkdir(parents=True)
        (repo / "skills" / "stop-slop" / "SKILL.md").write_text("# stop-slop\n", encoding="utf-8")
        res = build_packs(home, repo, dry_run=False)
        assert ("game-review", "game-skills") in res["moved"]
        assert ("godot-genre-rts", "godot-skills") in res["moved"]
        assert ("playwright-cli", "frontend-skills") in res["moved"]
        assert ("pixijs-math", "pixijs-skills") in res["moved"]
        assert "caveman" in res["removed"] and "dev" in res["removed"]
        assert not (home / ".agents" / "skills" / "dev").exists()
        assert (home / ".claude" / "skills" / "code-audit").is_dir()
        assert (home / ".claude" / "skills" / "stop-slop").is_dir()
        assert (home / ".claude" / "skill-packs" / ".claude-plugin" / "marketplace.json").is_file()
        sdata = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sdata["enabledPlugins"]["game-skills@lp-skill-packs"] is False
    print("build_skill_packs.py: PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Build local lp-skill-packs plugin marketplace from ~/.claude/skills.")
    ap.add_argument("--dry-run", action="store_true", help="Show planned moves/removals without modifying files")
    ap.add_argument("--test", action="store_true", help="Run self-tests")
    args = ap.parse_args()
    if args.test:
        return _run_tests()
    res = build_packs(Path.home(), Path(__file__).resolve().parent.parent, dry_run=args.dry_run)
    prefix = "[DRY RUN] " if args.dry_run else ""
    print(f"{prefix}Moved {len(res['moved'])} skills into {res['packs_root']}")
    print(f"{prefix}Removed {len(res['removed'])} duplicate/broken/unused dirs: {', '.join(res['removed'])}")
    print(f"{prefix}Kept in ~/.claude/skills/: {', '.join(res['kept'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
