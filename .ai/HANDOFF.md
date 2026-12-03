# Handoff: #113 [AIW-087] machine sync (PR #115)

Branch `aiw-087-machine-sync`, draft PR #115. Plan Codex ACCEPTED (round 7 of 12). Tier Standard, risk Medium.

## Done
- Commits 6787c24 (manifest + drift check), dacfdf7 (apply, journal, restore), ef2cf90 (docs + CI wiring), all pushed.
- Tests: `python scripts/sync_machine.py --test` runs 8/8, 6/6, 6/6, 4/4; `bash .ai/checks.sh` PASS; `tools_loading.py --repo . --audit` exit 0.
- LP-UFOROG real run: `apply --yes` (backup `~/.claude/ai-workflow-backups/20261203T092834Z`) restored all four hooks and installed 11 `@ai-toolkits` mods; second apply `no changes`; `check --hooks` 18/18 ok. Evidence comment posted on PR #115.

## Left
- Update PR #115 body: tick proven acceptance boxes, fill Checks table with real results, `Tested commit`, Done / Not done.
- `python .ai/tmp/gate.py`, then Codex code review: `AI_SESSION=<id> bash .ai/tmp/review.sh 115 113 medium` (scripts/ changed: medium). Fix in-scope findings, re-review until ACCEPTED.
- On ACCEPTED: update `.ai/STATE.md`, mark PR ready, merge, close #113, append M3 Run log line, open the lp-config follow-up issue (drop overlapping plugin/marketplace keys there).

## Next
- Remaining drift on LP-UFOROG is intentional: 4 `retired-plugin` (only `apply --prune` removes them; not run), 3 `unsupported` `anthropic-plugin-directory` items (UNVERIFIED).
- shellcheck is not installed locally; CI runs it.
- VICTUS UNVERIFIED; owner steps are in the PR body "Deferred".

## Open findings
- None from review yet (code review not run).
