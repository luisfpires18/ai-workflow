# Current state

Updated 2026-11-30 (#63: Gemini plan reviews, Fable-first planning; toolkit 0.6.0 current).

The Blender toolkit follows the seven-phase roadmap in issue #11, which is the source of truth for its sequence. Phases 1 to 6 are releases v0.1.0 to v0.6.0, all complete. Phase 7 (a first asset in each game) is done; further adoption needs the owner's go-ahead.

## Done
Details are in each PR.
- Shared workflow: #1 to #5, #18.
- #67 (split from #66): `modules/assets.md` "Paid calls and budget": check the provider balance before a paid call, never buy credits. FFmpeg was already in `SETUP.md`. #66 (toolkit commands in the modules) waits on the ai-toolkits M1 releases.
- #56: `gate.py` runs the base `checks.sh` from `.ai/`, so scripts that locate the root from their own path work.
- #63 (Issue #62): plan round 1 adds an advisory Gemini review through Antigravity CLI (`scripts/review-gemini.sh`, disposable worktree); Codex stays the only verdict. Planning runs on Fable, else Opus; the Opus review after Sonnet is gone; close-out removes the task's worktrees. Open: the Gemini benchmark assessment is due after 20 entries.
- #57: `gate.py` reads the integration branch name from the remote default branch and uses full ref names, so a task branch or a pushed tag cannot redirect the base. Open: `woo-unwielded` and `woo-3d` write the line in a form the gate cannot read.
- Toolkit 0.1.0: #6. 0.2.0: #7, #8, #9, #10. 0.3.0: #12, #13, #14, #15. 0.4.0: #16, #17, #20, #21. 0.5.0: #22, #23, #24, #25. 0.6.0: #26, #27, #28, #29 (282 tests).
- Phase 7 first assets: luisfpires18/woo-runeforge#444 (`steel_sword`), luisfpires18/woo-rts#301 (`Rock`; Unity import not run here), luisfpires18/rpg_woo#44 (`fallen_tree`). woo-arsenal and woo-3d have no Blender models. Each game pinned toolkit `2e6e3cd` (0.6.0); the toolkit now lives in luisfpires18/ai-toolkits and games move to tag `asset-v0.7.0`.

## Current / next
- Active: none. Phases 4, 5 and 6 are complete (toolkit 0.6.0).
- Next: nothing queued. Further Phase 7 work (more assets per game, the runeforge bake fix, RTS buildings and rigs, toolkit geometry for rpg_woo props) needs the owner's decision after the first-asset results on #11.
- Not authorized: any game-repository change beyond the first assets above; each next step needs the owner's go-ahead.
- Open on #11: the owner's visual assessment of the hammer, panel, bracket, lamp and hammer LOD renders, and in-engine screenshots (the engine run was headless). Technical completion is not artistic approval.
- Decided in Phase 3: `self_intersection_issues` runs in `asset_report` only when the build asks (`self_intersection=True`). The v0.1 hammer reports 178 crossing pairs because its parts overlap by design. Bake ray settings are per asset: a flat-shaded low poly with shallow detail cut into its copy wants `cage=False` and a start just off the surface, checked by baking onto an untouched copy, which must come out flat.
- Known gaps for an adoption task to settle: engine imports were verified once, headless, on this machine's Unity 6000.5.7f1, Unreal 5.8.4 and Godot 4.7.1 (ai-toolkits `asset/README.md`, "What has been verified in a real engine"), not in a game's own import pipeline; Unreal imports static meshes facing +Y and adds a root bone to rigs; Runeforge's URP import has no metallic, roughness or AO slot and its blade bake uses the `DIFFUSE` pass; maps are 8-bit; no engine runs in CI.
