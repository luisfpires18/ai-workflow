# Shared AI workflow

## Roles
- **Owner:** writes Issues, approves plans and production releases, holds explicit owner-only decisions.
- **Claude Code:** master orchestrator (`sonnet`), plans (`fable` > `opus`), implements (`sonnet` > `opus`), delegates mechanical/external CLI work (`haiku`), tests, reports, runs reviews, merges on ACCEPTED.
- **Codex CLI:** primary read-only reviewer (acceptance authority; fallback chain: `Codex -> Gemini -> Claude`, `REVIEW.md`) and optional Haiku-supervised worker for eligible low-risk/docs tasks at >=85% Claude weekly usage (`scripts/delegate-codex.sh`, never when mandatory Codex code review applies).
- **Gemini (`agy`):** strictly read-only (`--mode plan`) for optional pre-plan repository investigation (`scripts/investigate-gemini.sh`, fallback chain: `Gemini -> Codex -> Claude`), round-1 advisory plan review, and Backup 1 acting reviewer when Codex is unavailable (`REVIEW.md`); headless editing stays disabled (`#87` NO-GO).
- **Boundary (`ai-toolkit`):** `ai-workflow` owns orchestration, model selection, external CLI delegation, context caps, and reviews. `luisfpires18/ai-toolkit` owns asset, image, audio, and media production separately; Claude overflow never changes asset providers or authorizes paid calls.

ChatGPT or Claude may create Issues from the template only (`ROADMAP.md`, `scripts/roadmap.py`). No free-form Issues.

## Start of session
1. Read `WORKFLOW.md`, `OWNER.md`, `.ai/PROJECT.md`, the modules it lists, and its state file (default `.ai/STATE.md`). Read `REVIEW.md` before running or acting on a review.
2. Check the active Issue and PR (GitHub is current; `STATE.md` can lag).
3. Summarize state and next step. A queued task is not permission to start.

### Folder lock (one session per folder)
Pick an ID once (`claude-<yyyymmdd-hhmm>`) and fetch `session.sh`, `gate.py`, and `issue-lint.py` into `.ai/tmp/` (same `gh api` pattern as `REVIEW.md`). Main session only; subagents never claim. Locks idle >2 h are stale.
- Start: `bash .ai/tmp/session.sh claim <id>` (exit 3 `BUSY` -> leave folder untouched, tell owner, work read-only).
- Before branch switch or review: `bash .ai/tmp/session.sh check <id>`; pass `AI_SESSION=<id>` to `review.sh`.
- End: `bash .ai/tmp/session.sh release <id>`.
- Runner handover: start `scripts/milestone-loop.py` with `AI_SESSION=<id>`; it claims that ID before each task session and releases it at the end. `--detach` releases `<id>` and hands the folder to the background runner as `<id>-runner`; after an interruption, rerun with `AI_SESSION=<id>-runner`. A second runner in the folder refuses while the first lives. After the launch, report PID, runner lock and log path, then stop or work read-only.

## Task size
Claude sets tier and risk at intake (owner may override); PR header states both.

| Tier | When | Issue | Plan | Execution |
|---|---|---|---|---|
| **Small** | 1-2 files, one area, obvious, no open choice | None (chat request is scope) | None | Current session |
| **Standard** | Several files in one area, or a choice to review first | Required | Plan PR, Codex-reviewed | Subagent per step |
| **Large** | Too big for one context, or independently verifiable parts | Child Issues in a Milestone | Each child plans as Standard/Small | Master + subagent per task |

- **Risk:** **High** for data loss, auth, saves, networking, payments, migrations, secrets, deploy config; **Medium** for shared behavior across screens/callers; **Low** otherwise.
- Standard/Large without an Issue: ask for one (or Small confirmation); do not start.
- Small task needing a plan, decision, or second area: stop, ask for an Issue, run as Standard.
- Large task without children: propose split and create child Issues from template.

## Scope and authorization
Active Issue is truth (Small PR body quotes owner's request).
- **One Issue, one PR** to `.ai/PROJECT.md`'s integration branch. Split only if too large to review (note why on Issue). Never bundle other Issues.
- **Investigation/plan Issue:** authorizes inspection and design doc in a draft PR for Codex. No code, commits, or pushes unless stated.
- **Implementation Issue:** starts on owner's word, covering branch, commits, draft PR, evidence, review, in-scope fixes, and merge on ACCEPTED. Do not re-ask.
- **Small task:** request authorizes full flow; review with `AI_SESSION=<id> bash .ai/tmp/review.sh <PR> none`.
- **Unclear/blocked:** finish independent authorized work, report findings and exact decision needed.

Start authorization carries across sessions; verdicts neither grant nor revoke it.
- **Explicit owner direction required (complete list):** scope changes, starting a milestone run, production deploys/releases, repo settings, deleting branches/releases/evidence.
- **Owner needed only for:** the list above, stuck tasks, cap reached without ACCEPTED, and game feel/fun checks at milestone end.

## Plan
Required for Standard tasks and Large children.
1. Run `python .ai/tmp/issue-lint.py <issue>`; on `LINT: FAIL`, ask for missing fields.
2. **Optional pre-plan investigation (large or unfamiliar areas only; chain `Gemini -> Codex -> Claude`):** run `bash scripts/investigate-gemini.sh <task-id> <prompt-or-issue-file> [focus-dir]` (or `.ai/tmp/investigate-gemini.sh`) before planning. Tries Gemini (`agy --mode plan`, `useG1Credits` false), then read-only Codex (`gpt-6.1-terra`, gated `<80%` week & `<85%` 5h & `<=2h` fresh to protect review quota) inside a detached worktree, writing a task-specific `<=80-line` brief at `.ai/tmp/brief-<task-id>.md`. Skip on localized fixes. Must finish before Fable starts; on `INVESTIGATE: SKIPPED` (Claude fallback), continue cleanly with native Claude without treating it as a completed investigation.
3. Dispatch a planning subagent (`fable`, else `opus` if unavailable; never plan in the main session). Pass `.ai/tmp/brief-<task-id>.md` if present to avoid unnecessary exploration; Fable may still read files to verify assumptions.
4. Open a draft PR with one empty commit (`git commit --allow-empty`). PR body holds the plan: files to touch, reused components/helpers, verification command, deferred owner checks.
5. **Settle open choices without the owner:** take facts (commands, paths, versions) from the repo and pick sensible defaults for the rest, recording each choice and reason. Resolve `<command: ...>` placeholders from the repo and cite the source file. Escalate to the owner only for the owner-needed list.
6. Run review (`REVIEW.md`): Codex reviews; Gemini runs advisory round 1 in parallel; a fresh planning subagent posts the consolidation comment. Implementation starts only after Codex ACCEPTED on the current revision (in a milestone run, ACCEPTED is approval). Push code to the same PR; review cap restarts at first code push.

## Implement
- Check `git status` first; never stash, reset, delete, or commit unrelated work.
- Default branch is `master` unless `.ai/PROJECT.md` specifies another integration branch. Cut task branches from freshly fetched base: `git fetch origin <base> && git switch -c <branch> origin/<base>`. Never change branch strategy.
- **Dev pushes:** web apps push to dev without asking; games have no dev branch.
- **Pre-push gate:** run `python .ai/tmp/gate.py` before every push and review (runs `origin/<base>`'s `.ai/checks.sh`, blocks protected-path edits, never full build). Never push or review on a failed gate. Each attempt is kept in `.ai/tmp/gate-history/`; `.ai/tmp/gate.log` holds only the latest.
- **Protected-path edits** (`.ai/checks.sh`, `.github/workflows/`, `.ai/PROJECT.md`, `.claude/settings.json`) go in their own workflow-only push under the exemption below, never mixed with code. The gate has no override.
- **Live machine changes:** code that syncs or manages configuration (for example `scripts/sync_machine.py`) may touch real persistent settings (`~/.claude`, `~/.codex`, another PC) only after Codex ACCEPTED on the exact head. Before that, use temporary fixtures (`HOME` in a temp dir) and dry runs (no `--yes`). Record the head sha with every live run.
- **Tests:** filtered tests for touched area only (`.ai/PROJECT.md`). No full suite/build per task; check PR GitHub Actions.
- **Docs/workflow/settings-only pushes** skip gate and tests (state in one line in the report).
- Report verification levels separately (`compile`, `tests`, `runtime`, `visual`, `packaged build`); one never proves another.

## Reuse before you build (mandatory)
Rules 1-4: UI codebases; rule 5: all code. No screen, layout, or component rebuilt from scratch.
1. **Search first:** `.ai/PROJECT.md` "Shared code" (default: `components/`, `packages/ui/`, same-kind screens in `pages/`/`app/`).
2. **Extend, don't fork:** add a prop or variant instead of copying or near-duplicating.
3. **New component last:** only if nothing fits; justify in one line in the report.
4. **One source of truth:** shared components in shared folders (1/file), feature ones in feature folders. Promote to shared when a second screen needs it (if in scope, else note). Same-kind screens (list, detail, form, settings, dashboard) share layout and components.
5. **Backend:** reuse/extend existing services, helpers, queries, DTOs; never write parallel versions.

Read `.ai/PROJECT.md`'s UI rules doc before the first UI edit (`scripts/ui-rules-hook.py` blocks until read). Plan/Small report lists reused/extended items. Duplication is NEED CHANGES.

## Keep files small (mandatory)
Every created or edited code/markup file:
1. Near **300 lines**: split before adding more. **500 lines**: hard maximum.
2. Split by responsibility (partials, child components, hooks, helpers, modules), one job per file.
3. Already over 500 lines: do not grow. Split only if in scope; else note in report and propose a split Issue.

Exempt: Markdown, generated, vendored, lock files (`skills/`, `mods/`, `package-lock.json`, migrations, build output). Past 500 lines = NEED CHANGES (`scripts/file-size-hook.py` blocks).

## Task subagents and handoff
Every step (plan, implement, fix, review consolidation) runs as a fresh `wf-<role>` subagent, fallback `general-purpose` (never fork; main session only dispatches and checks GitHub). Skip delegation under ~3 tool calls.
- **Models** (always pass explicit `model` on every Agent call, including `AI_ROLE=task`; `scripts/agent-model-hook.py` blocks `general-purpose`/`Plan`/`wf-*` calls without it; the model-router plugin may still re-pick a non-Fable model):
  - Roles (`agents/`, installed by `sync_machine.py apply`): `wf-planner` plan/revision/consolidation, `wf-reviewer` Claude review, `wf-coder` implement/fix, `wf-asset` ai-toolkit CLIs, `wf-tester` tests/gates. Use `general-purpose` with the same model (say "fallback" in the status line) when the profile is missing, lacks a needed tool, or failed once on the task; one fallback per task. A task that needs a skill the profile does not preload (for example a pack skill) goes to `general-purpose` before dispatch; a skill need found mid-task makes the profile stop and report, and the master dispatches the same task once to `general-purpose`.
  - Master (`sonnet`): orchestrates only; never changes model or asks owner to switch.
  - Plan, plan revision, consolidation, final cap review: `fable` (else `opus` if unavailable/out of usage; note in status line).
  - Implement and fix: `sonnet` default; `opus` for complex/design work or after a failed attempt.
  - Mechanical/read-only (<3 files, no design/combat/save logic) or external CLI delegation supervision: `haiku`.
- **Extended delegation (>=85% Claude weekly usage):** extends model selection with Haiku-supervised external delegation (`scripts/delegate-codex.sh`) without replacing native Claude subagents or forcing Gemini investigation on localized tasks.
  - **Activation (manual only):** enable via `AI_CLAUDE_OVERFLOW=1`, `--overflow`, or `.ai/tmp/claude-overflow` (`AI_CLAUDE_OVERFLOW=0` disables). Never infer an exact Claude subscription % from raw token counts; 5-hour Claude quota never activates overflow.
  - **Codex eligibility:** only tasks that do **not** require mandatory Codex code review (low-risk fixes/tests/isolated improvements — Standard/Large low-risk only after Fable plan + Codex plan review — and docs-only). **No Fable-for-Codex code-review substitution:** if scope expands to medium/high risk, protected paths, non-doc files on docs tasks, or sensitive domains, abort (`DELEGATE: FALLBACK`) and return to native Claude.
  - **Codex quota gate (fail closed):** requires fresh (`<=2h`) rollout log with future `resets_at`, weekly `<80%`, and 5h `<85%` (unknown/stale = refuse). Separate from review: at >=97% weekly, reviews use the fallback chain (see "Codex limit fallback").
  - **Antigravity (`agy`) limit:** stays strictly read-only (`--mode plan`); headless editing is disabled (`#87` verified `--mode accept-edits --sandbox` did not enforce workspace write boundaries on Windows).
  - **Shared contract:** external workers run inside the assigned worktree, never commit/push/merge/approve PRs, return compact summaries (`raw_log` stays in `.ai/tmp/`), and fall back safely to native Claude on failure/timeout. Claude keeps task ownership, checks, review orchestration, and merging.
- **Brief:** Issue/PR, tier, risk, Milestone, done criteria; request a short report.
- **Folder:** one subagent per folder at a time.
- **Context limit (`scripts/context-hook.py`):** caps at `min(110k, 30%)` for `AI_ROLE=task` (commit/push WIP, post PR handoff **Done / Left / Next / Open findings / Issue-PR / Checkpoint**, return), `min(140k, 35%)` for interactive/master, and hard-blocks non-handoff tools at `min(180k, 50%)` (allowing `Bash` and `.ai/HANDOFF.md`/`.ai/STATE.md` so handoff/push always succeeds). At the hard cap the gate runs only as the whole command `python .ai/tmp/gate.py`, and push only as the whole command `git push [-u] origin <current branch>` after a newer gate PASS for HEAD; chained or `git -C` pushes are denied. Caps are per role and phase (`AI_CONTEXT_<WARN|STOP|HARD>_<ROLE>`, `_PCT`); subagents are measured on their own transcript. A fresh session that reads this handoff is an authorized continuation: it resumes Left in order and keeps every existing stop (owner-only decisions, protected paths, gate, Codex ACCEPTED). Continue dispatching while progress exists (new commits or more passing checks); 2 consecutive handoffs without progress = stuck (note on Issue, move to next independent task).
- **Self-split:** if Left has independently verifiable parts, create child Issues (`scripts/roadmap.py --create`), link on parent, continue with first.
- **Status line:** `Running #<issue> - <title> (<step>, <model>)` -> `Done|Stopped #<issue> - <step>: <result|reason>`. Keep task list current (`update_plan`/`TodoWrite`).
- **Parallel work:** independent tasks in own worktrees (removed at close-out) or separate chats with self-contained brief.

## Milestone run
Milestones are GitHub Milestones (never Issues); description holds Outcome, Out of scope, `## Tasks` (run order), Owner checks, Open questions, `## Run log` (`templates/MILESTONE.md`). "Run milestone `<M<n>|title>`" authorizes all open tasks in order.
1. Read `## Run log`; pick first startable open task and open PR (skip blocked dependencies).
2. Check `.ai/PROJECT.md` preconditions and `bash .ai/tmp/review.sh --usage`.
3. Dispatch subagents with `MILESTONE_RUN="<milestone title>"`.
4. Confirm PR merged (includes `.ai/STATE.md`) or stop note; close Issue if merged.
5. Append one Run log line (task, result, PR, handoffs) and repeat.

- **Master memory is GitHub.** Master stays in its session; native auto-compaction handles length and the Run log is the memory. There is no mid-run switch between master and runner. At `min(140k, 35%)` the hook asks for a handoff note to the Run log.
- **Runner (opt-in):** `AI_SESSION=<id> python scripts/milestone-loop.py "M<n>" --accept-unverified-boundary --detach` runs each task in a fresh `claude -p` session (own session ID and name, registered in Desktop) after a subscription check (pro, max, team or enterprise) and a lock check. Only the owner gives `--accept-unverified-boundary`; a session never adds it. A failed Desktop registration stops the run; the finished task stays done, and the next run retries the registration before the deny probe. A PR counts for a task only through its body line `Issue: #<n>`. A close-out without a valid result (one that drops or changes a task counts as invalid) holds the Milestone until the owner checks `## Tasks` and deletes its `close-out unverified` Run log line. After an interrupted run, a rerun refuses while an earlier session may still be running, and the lock stays held. The owner-only boundary is NOT VERIFIED: rules plus a narrow deny list that a reworded command gets past. The runner is used only for compatible owner-authorized parallel milestone work, under its existing subscription, lock, `--accept-unverified-boundary` and Desktop registration checks (`scripts/milestone-loop.py`). `--dry-run` needs no flag.
- Deferred owner checks never block tasks; list them per PR.
- Stuck, cap, DECLINED, scope change, or blocker halts only that task; report on Issue and continue next independent task.
- **Full suite & build:** once after last task merges (also midway for 8+ tasks); post all results.
- **Close-out (no final task Issue):** once all Tasks are closed, run full check + `.ai/PROJECT.md` "Milestone checks". Each defect becomes a fix Issue added to `## Tasks` (auto-authorized); repeat until clean (max 3 rounds).
- **Done:** when no startable task remains, append `## Run summary` (done, blocked + why, TBD decisions, owner check checklist), report in chat, stop. Closing Milestone or starting next needs owner.
- **Codex limit fallback (replaces mandatory 97% pause):** at >=97% weekly Codex usage (or when Codex is unavailable/unsubscribed), `scripts/review.sh` and `scripts/milestone-loop.py` automatically continue through the `Codex -> Gemini -> Claude` review fallback chain (`REVIEW.md`) instead of pausing. Set `MILESTONE_STRICT_CODEX=1` only if you want `milestone-loop.py` to pause at >=97% Codex weekly and wait for reset. Pause only if all review providers fail (`exit 30`).

## Session hierarchy
- **Reuse first:** before dispatching a session for an Issue, master checks for an existing session already working it (same Issue number in its name or brief) and sends the work there. A second session for an active Issue is never dispatched.
- **Default:** stay in the original session. Ordinary Issues, sequential milestones and plan-only milestones run in the session that started them. No nested session, no runner switch.
- **Nested Issue sessions:** only for an owner-authorized parallel milestone, main plus up to four Issue sessions, and only when at least two Issues are eligible at once. An Issue is eligible only if all its dependencies are merged, it gets its own worktree, its engine and machine are available here, and it shares no resource (file, port, DB, device, `~/.claude`) with another running Issue. If any of these is unknown, it runs sequentially in the original session.
- **Linked child Issues:** an Issue whose body names a parent Issue runs in the parent's session. Exception (Issue #124): a linked child that needs independent parallel execution may nest under the parent's session, under the same owner authorization and the same limits, and it takes one of the four slots.
- **Memory is GitHub** (Run log, PR handoff comments, `.ai/STATE.md`), not the session.
- **Length:** native auto-compaction, managed by `autoCompactWindow: 100000` (trigger about 71k; the lowest value Claude Code accepts, because a 120000 window was observed compacting at ~103k, past the 200k hard cap) in `~/.claude/settings.json` via `scripts/sync_machine.py`. Env `CLAUDE_CODE_AUTO_COMPACT_WINDOW` overrides it. Nobody types a compaction command.
- **Roles** run in fresh role-specific native subagents, never in forked history.
- **Archival:** a nested session is archived only when its durable outcome is verified (merged PR, or acknowledged transfer with handoff evidence) and it has no remaining execution responsibility (no open PR, running subagent, or pending review or handoff). A blocker record alone is not enough. If the Desktop archive tool is missing or unverified, leave it unarchived and log UNVERIFIED. Evidence is never deleted.
- **Emergency:** the hook hard cap (#126) still tells the session to `start_session`; that is the only successor prompt. Successor recovery (dispatch on failure, attempt IDs, ACK, archival tooling) is #123.
- The owner-only boundary stays NOT VERIFIED; `--accept-unverified-boundary` is the owner's flag only.

## Kinds
- **Games:** 1 job/folder; silent runs (`OWNER.md`); validate with ai-toolkit; `modules/blender.md` and `modules/assets.md` mandatory; renders = evidence; feel/fun checks at milestone end.
- **Web:** 2-3 parallel tasks in worktrees; Playwright screenshots = evidence; dev deploy automatic.
- **Backend:** contract check + migration dry run in gate; Codex always reviews data/auth; 1 job per schema.
- **Other:** mostly Small; CI self-tests.

## Evidence and handoff
- **Handoff format:** every handoff (PR comment or fresh-session note) has **Done / Left / Next / Open findings / Issue-PR / Checkpoint** (Checkpoint = branch, commit SHA, pushed or local, gate result).
- **Frontend apps (mandatory):** verify UI changes in a real browser via `playwright-cli` (`npx playwright cli`) and commit screenshots with the PR (if unable, explain why).
- Before ending any session, publish a report on the active PR (else Issue): refs (Issue, PR, commit), done/not done, commands + results, known limits, owner decision needed.
- **Role-dispatch metadata (#106/#103):** per subagent run record only `{task_id, role_agent, model, fallback, startup_tokens, cache_create, cache_read, input, output, wall_s, success, retries, handoffs}`. Never store prompts or transcript text.
- **Context metadata contract (#103):** a context event may carry only `{session_id, agent_id, agent_type, role, context_tokens, window, warn, stop, hard, event, decision}`. Unknown fields stay `null`. Never store prompts, tool inputs or secrets. Nothing is stored yet. Keep current context, cumulative usage and provider quota as separate numbers.
- Draft PR body uses `templates/github/pull_request_template.md` (no auto-closing keywords).
- Mark every check: `executed`, `reported`, `code inspection`, `image-inspected`, or `video-sampled`. Never claim unrun checks. On publish failure, keep report locally, show exact error, do not claim handoff.

## Review
First match wins (domain beats risk):
1. Docs-only -> no Codex.
2. Save, networking, or security -> Codex plan + code.
3. Standard or Large -> Codex plan; code by risk.
4. Medium or high risk -> Codex code.
5. Low risk -> no Codex.

Reassess risk if diff touches sensitive files. Run and handle caps/failures per `REVIEW.md`. Never skip a required review.
- **ACCEPTED:** close-out. Outside a milestone run, investigation/planning Issues or owner-approval criteria mark PR ready and wait for owner's word to merge.
- **NEED CHANGES:** fix listed in-scope items, verify, push, report, re-review. Never change scope, deploy, or start another task from a verdict.
- **DECLINED:** stop and report to owner.

## Close-out
On ACCEPTED (or no review required + checks pass), without asking:
1. Update `.ai/STATE.md` (current and next), commit, push to PR branch.
2. Mark PR ready and merge into integration branch.
3. Close Issue (if any); report merge and next task.
4. Clean worktrees: run `git worktree list`. For each worktree this task created (`.ai/tmp/gemini-worktree` if listed, plus any added with `git worktree add`): if `git -C <path> status --porcelain` is empty, run `git worktree remove <path>`; if it prints changes, leave it and report path and changes. Never touch main checkout or others' worktrees. Run `git worktree prune` and report output. Stopping without merging also runs this after handoff push.

Then stop unless a milestone run is active. `scripts/sync-preset.sh` PRs skip STATE update and delete branch on merge.

## Record locations
Milestones: GitHub Milestones | Tasks: Issues `[<PREFIX>-<NNN>] <outcome>` | Plans: plan PR body | Reports/evidence/reviews: PRs | Run state: Milestone `## Run log` | Handoffs: PR comments | Current state: `.ai/STATE.md` | Lasting decisions: linked Issues or decisions doc | Project facts/commands: `.ai/PROJECT.md`.

## Ask Terra
Before stopping for an owner decision on scope, design, or options, use the `Codex -> Gemini -> Claude` read-only chain:
1. **Codex Terra:**
```bash
timeout 900 codex exec -m gpt-6.1-terra -c model_reasoning_effort="low" -s read-only "<question, options, relevant files>" < /dev/null
```
2. **Gemini fallback** (if Codex is missing, `>=97%` weekly, or fails/times out): run read-only `agy --mode plan` in a detached worktree (`useG1Credits` false, `agy usage` `>0%`).
3. **Claude fallback** (if both Codex and Gemini fail): run a fresh read-only `fable` (else `opus`) subagent, or pick a sensible default and record it as unanswered by Terra/Gemini.

Keep `timeout` and `< /dev/null` (prevents hangs). Use `medium` effort only for large scope. Timeout (exit 124) gets 1 retry before falling back. Record provider, answer, and reason on PR/Issue. Escalate to owner only per `OWNER.md`.
