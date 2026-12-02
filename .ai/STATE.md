# Current state

Updated 2026-12-02.

## Done
Details are in each PR.
- #76 (AIW-069): new `modules/image.md`; `modules/audio.md` covers `audio_provider` per category, `commercial:`, `licence_routes:`, approved budgets, `produce`, handoff and import, checked against `audio-v0.2.0` and `image-v0.2.0`; PROJECT, task, Milestone and ROADMAP templates get the provider and budget fields.
- #72: `scripts/agent-model-hook.py` blocks a `general-purpose` subagent call without `model`; milestone tasks run on `--model opus`. #71: Fable steps name their model explicitly.
- #66 (PR #77): the modules name full `Tools/.<kit>-toolkit/...` paths checked against ai-toolkits `asset-v0.10.0`, `audio-v0.1.0`, `image-v0.1.0`; new `modules/audio.md`; `scripts/blender.sh` is a wrapper over the pinned toolkit script, which holds the machine lock. #75: one owner-chosen 3D provider and the `produce` flow.
- #67: `modules/assets.md` "Paid calls and budget".
- #63 (Issue #62): advisory Gemini plan review in round 1; Codex stays the only verdict.
- #56, #57: `gate.py` runs the base `checks.sh` and reads the integration branch from the remote default branch.
- Blender toolkit: moved to luisfpires18/ai-toolkits (tag `asset-v0.7.0`). Its history and open items live there and on #11.

## Open
- Next: when lorevolve#635 merges, update "Picture upload" in `modules/assets.md`.
- Gemini benchmark assessment, due after 20 entries (#62).
- `woo-unwielded` and `woo-3d` write the gate line in a form `gate.py` cannot read (#57).
- PR #42 (`review.sh` UTF-8 on Windows) is open since 2026-11-24.
- Phase 7 game assets (#11): further work and the visual assessment need the owner's go-ahead.
