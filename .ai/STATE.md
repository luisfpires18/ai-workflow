# Current state

Updated 2026-11-13 (after #6).

## Done
- #1 to #5: the shared workflow, model routing, silent automated runs, the asset registry in game adoption, and Blender MCP plus `scripts/blender.sh` mandatory for games. They were merged before this repository had `.ai/PROJECT.md`, so none had a Codex review.
- #6: `toolkit/blender/`, the shared Blender Python toolkit (phase 1), with the proof asset, 38 tests, the `blender-toolkit` CI workflow, and this repository's own `.ai/PROJECT.md` and `.ai/STATE.md`.

## Current / next
- Active: none.
- Next: none queued. Phase 2 of the toolkit (game-specific asset generators in the game repositories) needs the owner.
- Known gaps: procedural materials are not baked to textures, so the FBX carries only flat Principled values; toolkit FBX orientation is unchecked in a running engine; no Unreal or Godot export presets and no glTF export; the proof asset has no owner visual approval yet.
