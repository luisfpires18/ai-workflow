# Current state

Updated 2026-12-02.

## Done
- Per-project tool scoping (owner-directed direct merge to `master`): flipped user plugins default-OFF (`~/.claude/settings.json`), packed 64 domain skills into toggleable `lp-skill-packs` (`scripts/build_skill_packs.py`), moved portable MCPs into preset `.mcp.json` templates (`presets/base`, `unity`, `godot`, `unreal`, `rpgmaker`, `web`) with composable `presets/overlays/` (`azure`, `cloudflare`, `lorevolve`, `claude-docs`, `pixijs`) and connector filtering (`disableClaudeAiConnectors`/`deniedMcpServers`), added `scripts/preset_apply.py` + `scripts/tools_loading.py` (`tools_loading.md` visibility + `--audit` leak checks), updated `adopt.sh`/`sync-preset.sh`/`SETUP.md`/`presets/README.md`, and wired all 3 self-tests into `.ai/checks.sh` & CI.
- #98 (AIW-075, PR #99) & PR #97: restored `master` as canonical default/integration branch (deleted `main`, `publish-templates` verified green on `master`), implemented full provider fallback chains (`Codex -> Gemini -> Claude` in `scripts/review.sh` + `scripts/review-fallback.sh` + `scripts/review-media.sh`, `Ask Terra`, and `WORKFLOW.md`/`REVIEW.md`; `Gemini -> Codex -> Claude` in `scripts/investigate-gemini.sh` + `scripts/investigate-codex.sh`), removed mandatory 97% Codex pause in `scripts/milestone-loop.py` (opt-in `MILESTONE_STRICT_CODEX=1`), preserved the 12-round Luna -> Terra -> Sol -> Fable/Opus crescendo, and added mocked tests (`scripts/review_fallback_test.py`) wired into `.ai/checks.sh` & CI.
- #89 (AIW-074, PR #96): added >=85% Claude manual overflow delegation helper `scripts/delegate-codex.sh` (fail-closed Codex week >=80% / 5h >=85% / >2h stale / past `resets_at`, mandatory-review & post-run protected/non-doc/sensitive/commit guards, compact stdout) + split mocked tests (`scripts/delegate_codex_harness.py`, `scripts/delegate_codex_test.py`) wired into `.ai/checks.sh` & CI, updated `scripts/agent-model-hook.py`, and unified `WORKFLOW.md`, `REVIEW.md`, `CHATGPT-PROJECT.md`, `SETUP.md`, `SKILLS.md`, and `README.md`.
- #88 (AIW-073, PR #93): added read-only pre-plan Gemini investigation helper `scripts/investigate-gemini.sh` (detached worktree, `useG1Credits` + `agy usage` guards, canonical `focus-dir` containment, staged/unstaged `tree_state` detection, deterministic `<=80-line` task-specific brief, fail-open `OK`/`SKIPPED`) + split mocked tests (`scripts/investigate_gemini_harness.py`, `scripts/investigate_gemini_test.py`) wired into `.ai/checks.sh` and CI.
- #87 (AIW-072, PR #92): validated `agy 1.5.22 --mode accept-edits --sandbox` in disposable repos; **NO-GO** for headless file editing (does not enforce workspace boundary on Windows — modified sibling `../outside.txt`), so `agy` stays read-only (`--mode plan`) with `agy usage` TSV parsing and `useG1Credits` guard.
- #86 (AIW-071, PR #90) & PR #91: workflow token cleanup (-26.9%), hardened `context-hook.py` (110k/140k/180k + strict handoff allowlist), Sonnet orchestrator, declared-only module filtering in `review.sh`, deduplicated `presets/web`, `main` canonical default branch + `publish-templates` green on `main`.
- #83: Jarvis voice hook, listener, and summary (`scripts/jarvis-*.py`).
- #84 (AIW-069): `modules/image.md`, updated `modules/audio.md` (`audio-v0.2.0`/`image-v0.2.0`), provider & budget fields in templates.
- #77 (AIW-066), #75 (AIW-068), #72, #80: pinned `Tools/.<kit>-toolkit/` paths, provider-neutral 3D flow, `agent-model-hook.py` (`general-purpose` + `Plan`).
- #42: UTF-8 enforcement for `review.sh` on Windows (merged).

## Open
- Update "Picture upload" in `modules/assets.md` when `lorevolve#635` merges.
- Gemini plan review benchmark assessment after 20 entries (`#62`).
- Fix `gate.py` integration-branch line in `woo-unwielded` and `woo-3d` (`#57`).
- Phase 7 game assets (`#11`): awaits owner go-ahead.
