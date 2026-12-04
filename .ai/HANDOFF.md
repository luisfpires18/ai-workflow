# Handoff: #107 [AIW-081] watchdog (2026-12-04)

## Owner instruction (verbatim, chat, 2026-12-04)
Choose option B. Simplify #107 and finish it.
Update the Issue and PR #125 to remove deterministic subagent-level outcome attribution and automatic model-selection enforcement from the watchdog's scope. Preserve the existing WORKFLOW.md Opus escalation rule, managed by the Claude orchestrator.
The watchdog should focus on repeated failures, meaningful progress, bounded retries, verified process ownership, safe timeouts and stuck-task handling.
Resolve all remaining round-10 findings under the simplified scope. Use UNKNOWN for unverified outcomes, with bounded investigation and truthful blocker reporting. Never count legitimate provider waits as failures.
Use a fresh Opus planning subagent to consolidate the plan before spending the remaining two Codex review rounds. I authorize continuation past the current same-finding stop, but not an increase to the review cap.
Continue autonomously through plan acceptance, implementation, testing, gate, code review, merge and Issue closure.
No routine owner questions, paid credits or Fable usage. Preserve all existing safeguards.
Finish #107 only, then stop.

## Done
- PR #126 merged (hard-cap start_session allowance).
- #107 body updated to option B scope; owner instruction posted (issuecomment-7410326401).
- Plan consolidated by fresh Opus subagent; rounds 11 and 12 run. Both NEED CHANGES. Plan cap 12 of 12 reached.
- Blocker posted on #107 and PR #125.

- Owner instruction 2 (2026-12-04, chat): run the mandatory final read-only Opus review; if NEED CHANGES/DECLINED, park #107 (keep PR and evidence) and proceed to #124, then #123; return to #107 after the revised orchestration architecture exists. No cap increase, no child Issues, no routine owner decision.
- Final Claude review (opus) = NEED CHANGES (PR #125 issuecomment-7410740328). #107 PARKED (issuecomment-7410740762). PR #125 stays draft.

- Owner instruction 3 (2026-12-04, chat, verbatim):
  > Proceed with #124 followed by #123. Keep #107 parked and preserve PR #125.
  > Prioritize native Claude features over custom orchestration. Use automatic compaction as the default recovery mechanism, fresh native subagents for execution, and automatic successors only as an emergency fallback.
  > PR #126 must remain functional until its replacement is verified.
  > Read the latest GitHub Issue descriptions before implementation. Synchronize the resulting configuration and workflow instructions/memory on both PCs through the existing machine-sync mechanism.
  > Keep the implementation simple. Do not expand the scope unnecessarily.
  > No routine owner confirmations, manual continuation prompts, paid credits or Fable usage. Preserve review requirements and existing safeguards.
  > Complete #124 and #123, then stop and report. Do not resume #107 yet.

## Left
1. #124 (full normal workflow to merge and close).
2. Then #123.
3. Later: resume #107 against the final review's 5 required changes, once the revised orchestration architecture is in place.

## Next
Fresh session: start #124 from master on its own branch. Rules: no Fable (opus for Fable roles), no paid credits, no routine owner questions, never change real ~/.claude before Codex ACCEPTED on the exact head, record blocked checks UNVERIFIED, at the context cap write HANDOFF and start a successor.

## Checkpoint
Branch `aiw-081-watchdog`; plan = PR #125 body (round 12 version). Review logs: .ai/tmp/rev125-plan11.log, rev125-plan12.log.
