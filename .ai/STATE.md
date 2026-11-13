# Current state

Updated 2026-11-13 (after #8).

## Done
- #1 to #5: the shared workflow, model routing, silent automated runs, the asset registry in game adoption, and Blender MCP plus `scripts/blender.sh` mandatory for games. They were merged before this repository had `.ai/PROJECT.md`, so none had a Codex review.
- #6: `toolkit/blender/`, the shared Blender Python toolkit (phase 1), with the proof asset, 38 tests, the `blender-toolkit` CI workflow, and this repository's own `.ai/PROJECT.md` and `.ai/STATE.md`.
- #7: the v0.2 plan (`toolkit/blender/PLAN-v0.2.md`), owner-approved with all six defaults and two conditions.
- #8: v0.2 step 1, `toolkit/blender/uv.py` and UV validation: unwrap, pack, texel density advisory and per asset, island and overlap checks. 60 tests.
- #9: v0.2 step 2, `toolkit/blender/bake.py`: six map types with high-to-low transfer through a cage, Unity and glTF channel packing, texture and normal-map validation against a committed dome fixture. 79 tests.
- #10: v0.2 step 3 and the version itself, **toolkit 0.2.0**: `manifest.py` (per-asset record and folder index, with the Unity importer settings per texture), `validate.manifest_issues` / `urp_issues` / `urp_unconsumed`, `render.comparison_views`, and the panel proof asset. 100 tests.

## Current / next
- Active: none. v0.2 is complete.
- Next: nothing queued. Adoption of the toolkit in woo-runeforge and woo-rts through pinned versions is the owner's call and was said to be authorized separately after v0.2.
- Not authorized yet: adopting the toolkit in woo-runeforge or woo-rts. No game repository is touched during v0.2.
- Known gaps for an adoption task to settle: no Unity compatibility is claimed until a real engine import is tested, since `urp_issues` only reads URP Lit's documented rules inside Blender; FBX orientation is unchecked in a running engine; Runeforge's URP import has no metallic, roughness or AO slot, and its existing blade bake uses the `DIFFUSE` pass, which empties a metal's base colour; maps are 8-bit, so a normal map can band; no Unreal or Godot export presets and no glTF export.
