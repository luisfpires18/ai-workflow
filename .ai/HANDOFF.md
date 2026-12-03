# Handoff: #113 [AIW-087] machine sync (PR #115)

Branch `aiw-087-machine-sync`, draft PR #115. Plan Codex ACCEPTED (round 7 of 12). Tier Standard, risk Medium. Owner directions (2026-12-03): no gate override, no hash approval; keep #115 free of protected-path edits; VICTUS untouched until ACCEPTED.

## Done
- Commits 6787c24, dacfdf7, ef2cf90, 13b546b pushed earlier. LP-UFOROG real apply ran before code review (plan-sanctioned; backup `~/.claude/ai-workflow-backups/20261203T092834Z`).
- Gate failed on `.ai/checks.sh` and `.github/workflows/check.yml` (protected). Reverted both to `origin/master` on this branch (new commit). The registration is kept in a patch: `C:\Users\luisf\AppData\Local\Temp\claude\s\554563917442\scratchpad\register.patch` (adds `"sync_machine.py --test"` to checks.sh and a "Machine sync self-checks" step to check.yml). Plan: after #115 merges, push it as its own workflow-only PR under WORKFLOW.md "Docs/workflow/settings-only pushes", run the self-tests explicitly, no gate override.
- `scripts/gate.py`: every attempt now kept in `.ai/tmp/gate-history/<UTC>-<sha>-<PASS|FAIL>.log`; self-test added; `gate.py --test` passes. Copy to `.ai/tmp/gate.py` (gitignored).
- `WORKFLOW.md`: gate-history note, protected-path rule, live-machine rule (Codex ACCEPTED on exact head before touching real `~/.claude`, `~/.codex` or another PC; temp fixtures and dry runs first).
- #106: context-hook handoff deadlock recorded (gate command missing from `context_handoff.py` allowlist) plus acceptance addition. No new issue.

## Left
1. Run `python .ai/tmp/gate.py` (slow: takes over 2 min, run in background) on the committed tree. Push only on PASS.
2. Missing skills (26 pack skills + `tech-debt-audit`): owner has not decided. Provenance found: `pixijs` = `pixijs/pixijs-skills` (MIT); godot-* appear to be `thedivergentai` agentic-skills (path unconfirmed); `game-feel-audit` appears in `mike007jd/game-superpowers`; others no source found; no licences or pinned commits; repo is PUBLIC, so vendoring unlicensed content is an owner decision. Options: pin upstream (manifest records repo/commit/licence only where verified; plan has no fetch code, so needs a plan amendment) or vendor only MIT/owner-confirmed ones. Ask again if not answered.
3. Update PR #115 body: tick proven boxes, Checks table with real results, `Tested commit`, Done / Not done, Known limits (skills).
4. Re-verify LP-UFOROG against the final head: `python scripts/sync_machine.py check`, `apply` dry run, `check --hooks`. Live `apply --yes` only after ACCEPTED.
5. Codex code review: `AI_SESSION=<id> bash .ai/tmp/review.sh 115 113 medium`. Fix in-scope findings, re-review until ACCEPTED.
6. On ACCEPTED: update `.ai/STATE.md`, mark PR ready, merge, close #113, M3 Run log line, lp-config follow-up issue (check existing issues first), then the workflow-only registration PR.

## Next
- Remaining LP-UFOROG drift is intentional: 4 `retired-plugin`, 3 `unsupported` `anthropic-plugin-directory` items.
- shellcheck not installed locally; CI runs it.
- VICTUS UNVERIFIED; owner steps in the PR body "Deferred".

## Open findings
- None from review yet (code review not run).
