# Current state

Updated 2026-11-13 (after #8).

## Done
- #1 to #5: the shared workflow, model routing, silent automated runs, the asset registry in game adoption, and Blender MCP plus `scripts/blender.sh` mandatory for games. They were merged before this repository had `.ai/PROJECT.md`, so none had a Codex review.
- #6: `toolkit/blender/`, the shared Blender Python toolkit (phase 1), with the proof asset, 38 tests, the `blender-toolkit` CI workflow, and this repository's own `.ai/PROJECT.md` and `.ai/STATE.md`.
- #7: the v0.2 plan (`toolkit/blender/PLAN-v0.2.md`), owner-approved with all six defaults and two conditions.
- #8: v0.2 step 1, `toolkit/blender/uv.py` and UV validation: unwrap, pack, texel density advisory and per asset, island and overlap checks. 60 tests.
- #9: v0.2 step 2, `toolkit/blender/bake.py`: six map types with high-to-low transfer through a cage, Unity and glTF channel packing, texture and normal-map validation against a committed dome fixture. 79 tests.

## Current / next
- Active: none.
- Next (`PLAN-v0.2.md`, section 9): step 3, manifests, comparison renders and the proof asset; the version becomes 0.2.0 there.
- Not authorized yet: adopting the toolkit in woo-runeforge or woo-rts. No game repository is touched during v0.2.
- Known gaps: procedural detail only reaches an engine once step 2 bakes it; toolkit FBX orientation is unchecked in a running engine; no Unreal or Godot export presets and no glTF export; Runeforge's existing blade bake uses the `DIFFUSE` pass, which empties a metal's base colour, which an adoption task should check.
