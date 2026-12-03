# Current state

Updated 2026-12-03. Older history: `git log`.

## Done
- #114 (AIW-088, PR #120): five role agents `agents/wf-{planner,reviewer,coder,asset,tester}.md`, installed by `sync_machine.py apply` (step 2 in `sync_machine_files.py`); WORKFLOW.md role dispatch with one `general-purpose` fallback (missing tool, or a skill not preloaded, before or during the task) and the role-dispatch metadata contract. Role-model probes: startup 77-82% lower, all runs succeed. Codex ACCEPTED round 7 at `5130c71`. Profile test runs in CI via `sync_machine.py --test`.
- #113 (AIW-087, PRs #115, #116, #117, #118): `presets/machine-manifest.json`, `scripts/sync_machine.py` (check/apply/restore/hooks/pinned skill sources/domain capability exclusions), `session.sh` drift line, docs, 37/37 self-tests, CI registered. PR #118 excludes Unreal on VICTUS (`machine_profiles` + `~/.claude/ai-workflow-machine-local.json`, reported `NOT APPLICABLE`). LP-UFOROG reconciled; #113 remains OPEN pending live VICTUS verification.
- Cleanup (`aiw-cleanup`): deleted merged branches, added `review_test.py` to `.ai/checks.sh`, split `tools_loading.py` self-test out, fixed stale doc refs and counts.
- Per-project tool scoping (`951dd9f`): `presets/base` + `overlays/`, per-preset `.mcp.json`, `lp-skill-packs`, `preset_apply.py`, `tools_loading.py`.
- #98 (AIW-075, PR #99) & PR #97: `master` canonical again; fallback chains `Codex -> Gemini -> Claude` (review) and `Gemini -> Codex -> Claude` (investigation); 97% Codex pause now opt-in.
- #89 (AIW-074, PR #96): `scripts/delegate-codex.sh` overflow delegation at >=85% Claude weekly.

## Open
- AIW-088 owner-deferred: live `python scripts/sync_machine.py apply --yes` on LP-UFOROG and VICTUS, then `check` lists the five agents.
- AIW-088 follow-up PR from `aiw-088-ci-wiring`: lists `agent_profiles_test.py` in `.ai/checks.sh` and `check.yml` (protected paths).
- Update "Picture upload" in `modules/assets.md` when `lorevolve#635` merges.
- Gemini plan review benchmark assessment after 20 entries (`#62`).
- Fix `gate.py` integration-branch line in `woo-unwielded` and `woo-3d` (`#57`).
- Phase 7 game assets (`#11`): awaits owner go-ahead.
