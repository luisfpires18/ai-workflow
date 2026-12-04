# Current state

Updated 2026-12-04. Older history: `git log`.

## Done
- #124 (AIW-090, PR #127): native auto-compaction instead of successor sessions. Managed `autoCompactWindow` 100000 in `~/.claude/settings.json` and a `~/.claude/CLAUDE.md` pointer block via `sync_machine.py` (snapshot/restore byte-exact), context-hook stop message points to the six-field handoff, WORKFLOW/SETUP routing keeps work in the original session. Real Haiku probes at 100000: compaction at 83-86k, under the 200k hard cap, 0 hard-cap deny, 0 start_session (`docs/evidence/aiw090-compaction-probe.md`). Plan ACCEPTED by final Opus review after the 12-round Codex cap; code Codex ACCEPTED round 5 at `0959b78`.
- #106 (AIW-080, PR #122), hook side: `context-hook.py` measures subagents on their own transcript, per-role and per-phase caps (`AI_CONTEXT_<X>_<ROLE>`), hard cap allows the gate alone and push alone after a newer PASS (`context_gate.py`). WORKFLOW.md: six-part handoff format, continuation rule, #103 metadata contract. Real haiku child probe blocked at 46k on the child transcript. Codex ACCEPTED round 2 at `c7aba51`.
- #114 (AIW-088, PR #120): five role agents `agents/wf-{planner,reviewer,coder,asset,tester}.md`, installed by `sync_machine.py apply` (step 2 in `sync_machine_files.py`); WORKFLOW.md role dispatch with one `general-purpose` fallback (missing tool, or a skill not preloaded, before or during the task) and the role-dispatch metadata contract. Role-model probes: startup 77-82% lower, all runs succeed. Codex ACCEPTED round 7 at `5130c71`. Profile test runs in CI via `sync_machine.py --test`.
- #113 (AIW-087, PRs #115, #116, #117, #118): `presets/machine-manifest.json`, `scripts/sync_machine.py` (check/apply/restore/hooks/pinned skill sources/domain capability exclusions), `session.sh` drift line, docs, 37/37 self-tests, CI registered. PR #118 excludes Unreal on VICTUS (`machine_profiles` + `~/.claude/ai-workflow-machine-local.json`, reported `NOT APPLICABLE`). LP-UFOROG reconciled; #113 remains OPEN pending live VICTUS verification.
- Cleanup (`aiw-cleanup`): deleted merged branches, added `review_test.py` to `.ai/checks.sh`, split `tools_loading.py` self-test out, fixed stale doc refs and counts.
- Per-project tool scoping (`951dd9f`): `presets/base` + `overlays/`, per-preset `.mcp.json`, `lp-skill-packs`, `preset_apply.py`, `tools_loading.py`.
- #98 (AIW-075, PR #99) & PR #97: `master` canonical again; fallback chains `Codex -> Gemini -> Claude` (review) and `Gemini -> Codex -> Claude` (investigation); 97% Codex pause now opt-in.
- #89 (AIW-074, PR #96): `scripts/delegate-codex.sh` overflow delegation at >=85% Claude weekly.

## Open
- #123 (AIW-089): next task, same workflow.
- AIW-090 owner-deferred: live `python scripts/sync_machine.py apply --yes` writes `autoCompactWindow` and the CLAUDE.md pointer; pointer reload at startup and after compaction stays UNVERIFIED until then. VICTUS unverified.
- AIW-088 owner-deferred: live `python scripts/sync_machine.py apply --yes` on LP-UFOROG and VICTUS, then `check` lists the five agents.
- #106 stays open until #123 (AIW-089: progression, successor run, baseline, master transition) closes.
- Update "Picture upload" in `modules/assets.md` when `lorevolve#635` merges.
- Gemini plan review benchmark assessment after 20 entries (`#62`).
- Fix `gate.py` integration-branch line in `woo-unwielded` and `woo-3d` (`#57`).
- Phase 7 game assets (`#11`): awaits owner go-ahead.
