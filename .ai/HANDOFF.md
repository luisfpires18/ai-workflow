# Handoff: #113 [AIW-087] machine sync (PR #115)

Branch `aiw-087-machine-sync`, draft PR #115. Plan Codex ACCEPTED (round 7 of 12). Tier Standard, risk Medium. Owner directions (2026-12-03): 4fab133 changes approved in principle; no gate override, no hash approval; keep #115 free of protected-path edits; VICTUS untouched until ACCEPTED.

## Done
- Commits 6787c24, dacfdf7, ef2cf90, 13b546b pushed earlier. LP-UFOROG real apply ran before code review (plan-sanctioned; backup `~/.claude/ai-workflow-backups/20261203T092834Z`).
- Gate failed on `.ai/checks.sh` and `.github/workflows/check.yml` (protected). Reverted both to `origin/master` on this branch (new commit). The registration is kept in a patch: `C:\Users\luisf\AppData\Local\Temp\claude\s\554563917442\scratchpad\register.patch` (adds `"sync_machine.py --test"` to checks.sh and a "Machine sync self-checks" step to check.yml). Plan: after #115 merges, push it as its own workflow-only PR under WORKFLOW.md "Docs/workflow/settings-only pushes", run the self-tests explicitly, no gate override.
- `scripts/gate.py`: every attempt now kept in `.ai/tmp/gate-history/<UTC>-<sha>-<PASS|FAIL>.log`; self-test added; `gate.py --test` passes. Copy to `.ai/tmp/gate.py` (gitignored).
- `WORKFLOW.md`: gate-history note, protected-path rule, live-machine rule (Codex ACCEPTED on exact head before touching real `~/.claude`, `~/.codex` or another PC; temp fixtures and dry runs first).
- #106: context-hook handoff deadlock recorded (gate command missing from `context_handoff.py` allowlist) plus acceptance addition. No new issue.

## Left
1. Run `python .ai/tmp/gate.py` (slow: takes over 2 min, run in background) on the committed tree. Push only on PASS.
2. Missing skills (26 pack skills + `tech-debt-audit`): OWNER APPROVED pin-upstream (2026-12-03). Do not vendor third-party skills by default. Registration patch is durable at https://github.com/luisfpires18/ai-workflow/pull/115#issuecomment-7376012257.
   - Audit each skill: provenance, licence, relevance, duplication (the four packs; 26 listed by `build_skill_packs.PACKS` minus `skills/`). Known leads: `pixijs` = `pixijs/pixijs-skills` (MIT, official marketplace `/plugin marketplace add pixijs/pixijs-skills`); godot-* maybe `thedivergentai/gd-agentic-skills` (unconfirmed); `game-feel-audit` maybe `mike007jd/game-superpowers`; `playwright-cli` (also in `~/.agents/skills`); others no source found.
   - Reuse official marketplace install where one exists. For standalone third-party skills the manifest declares canonical repo, immutable commit SHA, skill path and verified licence. Never download from an unverified source; never run upstream install scripts. Preserve personal skills and local config.
   - Unresolved sources: report UNVERIFIED. Do not downgrade required skills to optional or claim full machine parity.
   - Coordinate the mandatory skill baseline with #114 (comment only), do not implement #114. No new issue; it belongs to #113.
   - Amend the #113 plan (PR body) for the source-reconciliation behaviour and get Codex plan ACCEPTED (round 8+) BEFORE implementing. Then implement, tests, gate, code review.
3. Update PR #115 body: tick proven boxes, Checks table with real results, `Tested commit`, Done / Not done, Known limits (skills).
4. Re-verify LP-UFOROG against the final head: `python scripts/sync_machine.py check`, `apply` dry run, `check --hooks`. Live `apply --yes` only after ACCEPTED.
5. Codex code review: `AI_SESSION=<id> bash .ai/tmp/review.sh 115 113 medium`. Fix in-scope findings, re-review until ACCEPTED.
6. After code ACCEPTED: re-check and reconcile LP-UFOROG against the final head; verify VICTUS when available. Then: update `.ai/STATE.md`, mark PR ready, merge, close #113, M3 Run log line, lp-config follow-up issue (check existing issues first), then the workflow-only registration PR.

## Next
- Remaining LP-UFOROG drift is intentional: 4 `retired-plugin`, 3 `unsupported` `anthropic-plugin-directory` items.
- shellcheck not installed locally; CI runs it.
- VICTUS UNVERIFIED; owner steps in the PR body "Deferred".

## Open findings
- None from review yet (code review not run).

## Session 2026-12-03 (aiw087-s3)
- Gate PASS on b5c0deb; pushed.
- Skill audit done: 26 of 27 pinned/marketplace verified (byte-identical blobs via gh api); table in PR #115 body section "Skill sources (revision 8)". awesome-design-md UNVERIFIED. pixijs -> official marketplace pixijs/pixijs-skills.
- #114 comment posted: https://github.com/luisfpires18/ai-workflow/issues/114#issuecomment-7376195205
- Codex review ran (review.sh has no plan mode once a diff exists, so it ran code phase round 1): NEED CHANGES. (1) step_marketplaces() cannot repair a wrong-source marketplace; fix plus test that check is clean after. (2) self-tests not registered in checks.sh/CI: conflicts with owner decision (protected paths go in separate workflow-only PR); answer in PR with that decision, report real check results (gate, tools_loading --audit, shell checks). Codex did not explicitly ACCEPT or reject revision 8.

## Left (next session)
1. Get Codex to explicitly ACCEPT plan revision 8. Before implementing, ask the owner, or the session that started this one, whether an ACCEPTED on the code phase that covers the amendment counts.
2. Fix review finding 1. Reply to finding 2 with the owner decision. Implement revision 8 (scripts/sync_machine_sources.py and tests (a)-(i), manifest skill_sources, pixijs marketplace). Then gate, push, review.
3. Then steps 3-6 above unchanged.

## Session 2026-12-03 (aiw087-s4, orchestrator)
### Done
- fa6548f verified: `python scripts/sync_machine.py --test` 25/25 ok (sync 8, mcp 6, safety 7 incl. t19_wrong_source, crash 4).
- Plan phase finished. Plan-only Codex rounds 9-12 (`codex exec -m gpt-6.1-terra -c model_reasoning_effort="medium" -s read-only`, input `.ai/tmp/planreview/`: PR body plus plan-phase comments, no diff; prompt `.ai/tmp/planreview/prompt.txt`). Each NEED CHANGES answered in PR body (revisions 9-12). Cap reached; REVIEW.md "At the cap" final Claude review (opus; fable 429) ACCEPTED revision 12: https://github.com/luisfpires18/ai-workflow/pull/115#issuecomment-7377055620
- Revision 12 key points: PixiJS pinned `pixijs/pixijs-skills` `83760c6f53462ca9cecd68055041f5a8c94758ce` `skills/pixijs` (no marketplace switch, no renamed/domain_off change); UPSTREAM-NOTICES/ + UPSTREAM.json per fetched skill; failure cleanup in `<run>/fetch/<name>/`; `local-skill-copy` note; parity rule covers pack and universal (`tech-debt-audit`); file/line budget table.
### Left
1. Implement revision 12 exactly as in the PR body section "Skill sources": `scripts/sync_machine_sources.py`, `scripts/sync_machine_sources_test.py` (fixtures a, b, b2, b3, c, d, e, f, f2, g, h, i), apply/check/io/sync_machine.py edits within budgets, manifest `skill_sources` (26) + `unverified_skills` (awesome-design-md). Use amendment labels (`unverified-skill-source`, not `unavailable-skill-source`; tech-debt-audit `missing-skill`, not `unsupported`); update older fixtures that assert the old labels.
2. Tests, then gate in background, push on PASS only, no override, no protected paths.
3. PR body: Checks table real results, Tested commit, Done/Not done, Known limits; fix stale "Done"/"Review" lines (still say revision 8 / round 6 pending).
4. Code review `AI_SESSION=<id> bash .ai/tmp/review.sh 115 113 medium` (code phase round 2; round 1 findings: 1 fixed in fa6548f, 2 answered with owner decision in comment 7376836842). Loop to ACCEPTED.
5. Then merge steps, live LP-UFOROG reconcile, workflow-only registration PR (patch in comment 7376012257), VICTUS UNVERIFIED if unavailable.
### Open findings
- None open in plan phase. Code phase round 1 items addressed; re-review pending.
