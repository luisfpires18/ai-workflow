# Current state

Updated 2026-12-02. Older history: `git log`.

## Done
- Cleanup (`aiw-cleanup`): deleted merged branches, added `review_test.py` to `.ai/checks.sh`, split `tools_loading.py` self-test out, fixed stale doc refs and counts.
- Per-project tool scoping (`951dd9f`): `presets/base` + `overlays/`, per-preset `.mcp.json`, `lp-skill-packs`, `preset_apply.py`, `tools_loading.py`.
- #98 (AIW-075, PR #99) & PR #97: `master` canonical again; fallback chains `Codex -> Gemini -> Claude` (review) and `Gemini -> Codex -> Claude` (investigation); 97% Codex pause now opt-in.
- #89 (AIW-074, PR #96): `scripts/delegate-codex.sh` overflow delegation at >=85% Claude weekly.

## Open
- Update "Picture upload" in `modules/assets.md` when `lorevolve#635` merges.
- Gemini plan review benchmark assessment after 20 entries (`#62`).
- Fix `gate.py` integration-branch line in `woo-unwielded` and `woo-3d` (`#57`).
- Phase 7 game assets (`#11`): awaits owner go-ahead.
