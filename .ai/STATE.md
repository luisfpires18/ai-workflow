# Current state

Updated 2026-11-14 (Phase 3 complete; milestone runs now use a master session with one child session per task, PR #18).

The Blender toolkit follows the seven-phase roadmap in issue #11, which is the source of truth for its sequence; the v0.x numbers below are its releases. Phase 1 is v0.1.0, Phase 2 is v0.2.0, Phase 3 is v0.3.0, Phase 4 is v0.4.0, Phase 5 is v0.5.0 and Phase 6 is v0.6.0, all complete. On 2026-11-14 the owner approved Phases 4 to 6 in the shared toolkit ("i approve everything") and skipped Phase 7: adoption in the game repositories is not authorized.

## Done
- #29: Phase 6 step 3 and the version itself, **toolkit 0.6.0**: the README's list of what was and was not verified in a real engine, `.ai/STATE.md`.
- #28: Phase 6 step 2: `engines/` smoke run in Unity 6000.5.7f1 (URP), Unreal 5.8.4 and Godot 4.7.1, headless, 93 checks passed, report committed, `compare.py` replayed in CI. It found that `render.comparison_views` and `detail_views` reset every face to the first material (fixed). 282 tests.
- #27: Phase 6 step 1: `export.gltf`, `gltf_issues`, `PRESETS` / `for_engine`, `unreal_issues`, `godot_issues`, `manifest.ENGINE_AXES` / `ENGINE_IMPORT` / `engine_entry`. 263 tests.
- #26: the Phase 6 plan (`toolkit/blender/PLAN-v0.6.md`), Codex ACCEPTED under the milestone-run rule.
- #25: Phase 5 step 3 and the version itself, **toolkit 0.5.0**: `examples/hammer_lods.py` (the hammer unchanged as LOD0, LOD1 and LOD2 at 0.36 and 0.72 mm, budgets, one FBX, manifest `lods` and `budget`, three renders), and a fix to `fbx_issues` for materials shared by several models. 255 tests.
- #24: Phase 5 step 2: `triangulate` methods as parameters (defaults unchanged), `geometry.batch`, `triangle_quality_issues`, `draw_calls`, `texture_memory` (estimate), `budget` / `budget_report`, manifest `budget`. Material atlases measured and left out. 253 tests.
- #23: Phase 5 step 1: `lod.py` (`lod_chain`, `deviation`, `normal_deviation`, `screen_heights`), `validate.lod_issues`, manifest `lods`. 246 tests.
- #22: the Phase 5 plan (`toolkit/blender/PLAN-v0.5.md`), Codex ACCEPTED under the milestone-run rule.
- #21: Phase 4 step 3 and the version itself, **toolkit 0.4.0**: the lamp proof asset (four bones, scripted weights, clips `idle` and `reach`, rig FBX checked after import, manifest `rig` entry, three pose renders). The first `reach` leaned backwards while every check passed; the render caught it. 229 tests.
- #20: Phase 4 step 2, `anim.py` (clips through Blender 5's layered actions, one NLA track each), `export.fbx_rig` with `FBX_RIG_SETTINGS` (`FBX_SETTINGS` unchanged), `validate.clip_issues`, `fbx_rig_issues` (reimport and compare the deformed mesh frame by frame) and `rig_report`, `manifest.rig_entry`. 225 tests.
- #17: Phase 4 step 1, `rig.py` (skeletons from plain values, chains, mirroring, bone collections, `bind` with automatic or scripted weights, limited and normalized, undone on failure), `validate.bone_issues` and `skin_issues`. 208 tests.
- #16: the Phase 4 plan (`toolkit/blender/PLAN-v0.4.md`), Codex ACCEPTED under the milestone-run rule on the owner's direction of 2026-11-14.
- #15: Phase 3 step 3 and the version itself, **toolkit 0.3.0**: the bracket proof asset, `asset_report`'s opt-in geometry checks, `render.detail_views` (with the baked material), `bake_map(cage=False)`, `engrave_profile(surface=, floor=)` as one mitred sweep, and two fixes to step 2's `engrave` (the panel and band landed in the wrong place; a border that folds the faces is now refused). The bracket's bake artefacts had four causes: a folded high poly, the automatic cage tilting rays 17 degrees, a 3 mm ray start inside the ribs, and a square groove that a normal map cannot carry. 172 tests.
- #1 to #5: the shared workflow, model routing, silent automated runs, the asset registry in game adoption, and Blender MCP plus `scripts/blender.sh` mandatory for games. They were merged before this repository had `.ai/PROJECT.md`, so none had a Codex review.
- #6: `toolkit/blender/`, the shared Blender Python toolkit (phase 1), with the proof asset, 38 tests, the `blender-toolkit` CI workflow, and this repository's own `.ai/PROJECT.md` and `.ai/STATE.md`.
- #7: the v0.2 plan (`toolkit/blender/PLAN-v0.2.md`), owner-approved with all six defaults and two conditions.
- #8: v0.2 step 1, `toolkit/blender/uv.py` and UV validation: unwrap, pack, texel density advisory and per asset, island and overlap checks. 60 tests.
- #9: v0.2 step 2, `toolkit/blender/bake.py`: six map types with high-to-low transfer through a cage, Unity and glTF channel packing, texture and normal-map validation against a committed dome fixture. 79 tests.
- #12: the Phase 3 plan (`toolkit/blender/PLAN-v0.3.md`), owner-approved with six defaults and three corrections.
- #14: Phase 3 step 2, engraving and modular geometry: `carve.engrave`/`emboss` (a band or a panel), `carve.engrave_profile` (a groove along a path, in any of the three planes), `geometry.repeat`/`mirror_seam`/`mirror_copy`/`shells`, and a normal-map validator that tells edge pixels from the rest and bounds both. 152 tests.
- #13: Phase 3 step 1, `toolkit/blender/carve.py`: boolean carving with the solver chosen from the geometry and the result and its effect checked, `finish_edges`, and the geometry checks (shells, interior faces, n-gons, self-intersection). 124 tests.
- #10: v0.2 step 3 and the version itself, **toolkit 0.2.0**: `manifest.py` (per-asset record and folder index, with the Unity importer settings per texture), `validate.manifest_issues` / `urp_issues` / `urp_unconsumed`, `render.comparison_views`, and the panel proof asset. 100 tests.

## Current / next
- Active: none. Phases 4, 5 and 6 are complete (toolkit 0.6.0).
- Next: nothing queued. Phase 7, adoption in the game repositories, was skipped by the owner and is not authorized; it needs the owner's per-repository authorization.
- Not authorized: adopting the toolkit in any game repository, which is Phase 7 and needs the owner's per-repository authorization. No game repository has been touched.
- Open on #11: the owner's visual assessment of the hammer, panel, bracket, lamp and hammer LOD renders, and in-engine screenshots (the engine run was headless). Technical completion is not artistic approval.
- Decided in Phase 3: `self_intersection_issues` runs in `asset_report` only when the build asks (`self_intersection=True`). The v0.1 hammer reports 178 crossing pairs because its parts overlap by design. Bake ray settings are per asset: a flat-shaded low poly with shallow detail cut into its copy wants `cage=False` and a start just off the surface, checked by baking onto an untouched copy, which must come out flat.
- Known gaps for an adoption task to settle: engine imports were verified once, headless, on this machine's Unity 6000.5.7f1, Unreal 5.8.4 and Godot 4.7.1 (`toolkit/blender/README.md`, "What has been verified in a real engine"), not in a game's own import pipeline; Unreal imports static meshes facing +Y and adds a root bone to rigs; Runeforge's URP import has no metallic, roughness or AO slot and its blade bake uses the `DIFFUSE` pass; maps are 8-bit; no engine runs in CI.
