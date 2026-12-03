# Handoff: #114 [AIW-088] role-specific agents (PR #120)

Branch `aiw-088-role-agents`, draft PR #120. Tier Standard, risk Medium, M3 task 3. Plan Codex ACCEPTED (round 3). Fable needs usage credits on this account: every Fable role runs on `opus`. #102 (PR #119) is open on another PC: do not depend on it. Never change the real `~/.claude` before Codex ACCEPTED on the exact head.

## Done
- Plan rounds 1-3; step 1 probes F1-F11 (`.ai/tmp/aiw088-probes.md`, local only).
- F8 isolated: per-call `model` does override frontmatter. The model-router plugin (ai-toolkits) re-picks non-Fable subagent models at spawn by design. No plan revision; WORKFLOW.md and the PR body note the router.
- PR body updated: probe summary, step 5 table, profile changes (ToolSearch in all; `Skill` in none, F9 costs about 11.2k; prose roles preload `stop-slop`, not lp-humanizer, which is project-only).
- Steps 2-4: `agents/wf-{planner,reviewer,coder,asset,tester}.md`; `reconcile_agents` (copy new, `stale-agent` note, `--overwrite-skills` replaces with backup in the run folder); `replace_dir` handles files; `check_agents` + `state["agents"]`; hook blocks `wf-*` without `model`; `tools_loading` lists agents and `ENABLE_TOOL_SEARCH`; WORKFLOW.md role bullet; presets/README line. Tests: `sync_machine.py --test` 41/41, `agent_profiles_test.py` 5/5, hook `--test` ok, `tools_loading.py --test` PASS. Commit 388efe4.
- Step 5: 5 pairs / 10 runs, startup drop 75-82%, all succeeded, keep rule met.
- CI wiring (`.ai/checks.sh` loop + check.yml step for `agent_profiles_test.py`): edited, in a separate workflow-only commit (protected path, call out in PR).

## Left
1. Branch rebased onto origin/master e20ba7e (PR #119 / #102 merged). `.ai/checks.sh` passed (exit 0) before the rebase; rerun it on the rebased head.
2. The #102 fresh-CLI-session path now exists: exercise the role profiles through it as the accepted plan requires (no longer UNVERIFIED). Record results in the PR body.
3. Push note: the last commit edits `.ai/checks.sh` and check.yml (protected path); call it out in a PR comment.
4. Step 6: Codex code review per REVIEW.md (`bash .ai/tmp/review.sh 120 114`). Fix NEED CHANGES items.
5. Step 7 after ACCEPTED: STATE.md, PR ready, merge, close #114, worktree cleanup. Live `sync_machine.py apply --yes` stays an owner-deferred check.

## Next
Fresh session: claim folder, read this file and PR #120 body, do Left 1.
