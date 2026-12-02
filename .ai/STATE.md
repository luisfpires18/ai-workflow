# Current state

Updated 2026-12-02.

## Done
- Token & cache-read reduction: `context-hook.py` now caps by absolute tokens (`110k` task / `140k` interactive / `180k` hard brake on non-handoff tools); orchestrators (`milestone-loop.py`, master) moved from `opus` to `sonnet`; deduplicated `taste-skill`/`impeccable` in `presets/web/.claude/settings.json`; documented 2-PC `--scope project` (`.mcp.json`) and repo `.claude/skills/` scoping in `SETUP.md` and `presets/README.md`.
- Audit & token cleanup: deduplicated and compacted `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `modules/`, `templates/`, `SETUP.md`, `SKILLS.md`, `README.md`, `ROADMAP.md`, `CHATGPT-PROJECT.md`; lazy-loaded `REVIEW.md` in `templates/CLAUDE.md`; filtered `review.sh` modules to `.ai/PROJECT.md`; synced `.ai/checks.sh` with Jarvis tests; removed untracked `lefthook.yml` boilerplate.
- #83: Jarvis voice hook, listener, and summary (`scripts/jarvis-*.py`).
- #84 (AIW-069): `modules/image.md`, updated `modules/audio.md` (`audio-v0.2.0`/`image-v0.2.0`), provider & budget fields in templates.
- #77 (AIW-066), #75 (AIW-068), #72, #80: pinned `Tools/.<kit>-toolkit/` paths, provider-neutral 3D flow, `agent-model-hook.py` (`general-purpose` + `Plan`).
- #42: UTF-8 enforcement for `review.sh` on Windows (merged).

## Open
- Audit other `luisfpires18` repos for stray `master` branches (`ai-workflow` default branch is now `main`; `master` kept intact).
- Update "Picture upload" in `modules/assets.md` when `lorevolve#635` merges.
- Gemini plan review benchmark assessment after 20 entries (`#62`).
- Fix `gate.py` integration-branch line in `woo-unwielded` and `woo-3d` (`#57`).
- Phase 7 game assets (`#11`): awaits owner go-ahead.
