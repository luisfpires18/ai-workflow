# Current state

Updated 2026-12-03. Older history: `git log`.

## Done
- #113 (AIW-087, PRs #115, #116, #117): `presets/machine-manifest.json`, `scripts/sync_machine.py` (check/apply/restore/hooks/pinned skill sources), `session.sh` drift line, docs, 36/36 self-tests, CI registered. PR #117 fixed Windows UTF-8 subprocess decoding, structured CLI JSON parsing, Git Bash discovery, and hook-probe fail-closed. LP-UFOROG reconciled; #113 remains OPEN pending live VICTUS verification.
- Cleanup (`aiw-cleanup`): deleted merged branches, added `review_test.py` to `.ai/checks.sh`, split `tools_loading.py` self-test out, fixed stale doc refs and counts.
- Per-project tool scoping (`951dd9f`): `presets/base` + `overlays/`, per-preset `.mcp.json`, `lp-skill-packs`, `preset_apply.py`, `tools_loading.py`.
- #98 (AIW-075, PR #99) & PR #97: `master` canonical again; fallback chains `Codex -> Gemini -> Claude` (review) and `Gemini -> Codex -> Claude` (investigation); 97% Codex pause now opt-in.
- #89 (AIW-074, PR #96): `scripts/delegate-codex.sh` overflow delegation at >=85% Claude weekly.

## Open
- Update "Picture upload" in `modules/assets.md` when `lorevolve#635` merges.
- Gemini plan review benchmark assessment after 20 entries (`#62`).
- Fix `gate.py` integration-branch line in `woo-unwielded` and `woo-3d` (`#57`).
- Phase 7 game assets (`#11`): awaits owner go-ahead.
