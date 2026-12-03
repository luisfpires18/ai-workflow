# Handoff: #114 [AIW-088] role-specific agents (PR #120)

Branch `aiw-088-role-agents`, draft PR #120. Tier Standard, risk Medium, M3 task 3. Plan Codex ACCEPTED (round 3 of 12); the accepted plan is the PR #120 body. Fable needs usage credits on this account: every Fable role runs on `opus`. #102 (PR #119) is open on another PC: do not depend on it, avoid its WORKFLOW.md hunks.

## Done
- Plan PR #120, Codex plan rounds 1-3 (ACCEPTED r3).
- Step 1 probes F1-F11 (haiku, scratch project `.ai/tmp/aiw088-scratch`, real `~/.claude` untouched). Results: `.ai/tmp/aiw088-probes.md` (gitignored, local only); summary below.
  - F1 VERIFIED project agents load by `subagent_type`. F2 VERIFIED `tools` allowlist enforced.
  - F3 partial: no `tools` line inherits all 218 tools (46.8k startup); `tools` set means zero MCP unless listed; `mcpServers: [github]` did not narrow. List `mcp__*` explicitly where needed.
  - F4 `skills:` preload +1.0k. F5 skill listing about 8.4k. F6 REFUTED: `ENABLE_TOOL_SEARCH` auto/auto:5/true no delta; do not change.
  - F7 VERIFIED `agent-model-hook.py` fires in subagents.
  - F8 REFUTED here: per-call `model` did not override frontmatter (ran haiku). Cause unresolved (parent `--model haiku` or model-router plugin). Must be isolated before relying on "explicit model overrides frontmatter" (plan's Preserved dispatch table and WORKFLOW.md model rules depend on it).
  - F9 `Skill` must be listed to invoke skills; costs about 11.2k per dispatch. F10 plugin skill reachable only with `Skill`.
  - F11 `skillListingBudgetFraction` / `skillListingMaxDescChars` cut startup 14-18% in one scratch pair; live-setting change, keep-rule candidate for step 5.
  - Startup by tools (haiku): Read 6.2k, +ToolSearch 6.2k, +Grep 7.5k, +Bash 8.1k, +Skill 17.4k, none 46.8k.

## Left
1. Isolate F8 (one cheap probe: parent without `--model`, plugin model-router on/off in scratch settings). If override really fails, revise the plan (frontmatter model per role, or keep `general-purpose` for non-default models) and get Codex plan ACCEPTED again before step 2.
2. Update PR #120 body: probe summary, adjusted Role profiles (ToolSearch everywhere; `Skill` only for roles that need skills; explicit `mcp__*` for wf-asset).
3. Steps 2-7 of the accepted plan (profiles, install, hook/workflow, measure, Codex code review, close-out).

## Next
Fresh session: claim folder (`bash .ai/tmp/session.sh claim <id>`), read PR #120 body and this file, do Left 1.
