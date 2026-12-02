# Shared AI workflow

## Roles
- **Owner:** writes Issues, approves plans, holds the decisions in "Issue scope and authorization".
- **Claude Code:** investigates, implements, tests, reports, runs the Codex review, merges on ACCEPTED.
- **Codex CLI:** read-only reviewer. Reviews the PR against its Issue (or PR body), returns one verdict, never edits.
- **Gemini (Antigravity CLI):** advisory plan reviewer (`REVIEW.md` "Gemini plan review"); never accepts or blocks.

ChatGPT or Claude may create Issues, from the template only (`ROADMAP.md`, `scripts/roadmap.py`). No free-form Issues.

## Start of session
1. Read `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `.ai/PROJECT.md`, the modules it lists and its state file (default `.ai/STATE.md`).
2. Read the active Issue and PR. GitHub is current; `STATE.md` can lag.
3. Summarize state and next step. A queued task is not permission to start it.

### One session per folder
Sessions in one folder share its branch and `.ai/tmp/`. Pick an ID once (`claude-<yyyymmdd-hhmm>`) and fetch `scripts/session.sh`, `gate.py` and `issue-lint.py` into `.ai/tmp/` (same `gh api` command as `review.sh` in `REVIEW.md`).
- Start: `bash .ai/tmp/session.sh claim <id>`. Exit 3 (`BUSY`): leave the folder alone, tell the owner, work read-only.
- Before each branch switch or review: `bash .ai/tmp/session.sh check <id>`; pass `AI_SESSION=<id>` to `review.sh`.
- End: `bash .ai/tmp/session.sh release <id>`.

A lock untouched for 2 hours is abandoned. Only the main session claims; subagents do not.

## Task size
Every task has one tier and one risk (low, medium, high). Claude sets both at intake; the owner can change them. The PR body's first line states them.

| Tier | Use when | Issue | Plan | Runs as |
|---|---|---|---|---|
| **Small** | One area, one or two files, obvious change, no open decision | None: the owner's chat request is the scope | None | Current session |
| **Standard** | Several files in one area, or a choice the owner must see first | Required | Plan PR, Codex-reviewed, before code | Subagent per step |
| **Large** | Too big for one context, or parts that can each be verified alone | Required: child task Issues in a GitHub Milestone | Each child plans as Standard or Small | Master plus one subagent per task |

Risk is high for data loss, auth, saves, networking, payments, migrations, secrets or deploy config; medium for shared behavior many screens or callers use; low otherwise.
- Standard or Large without an Issue: Claude asks for one (or Small confirmation). It does not start.
- A Small task that needs a plan, a decision or a second area: stop, ask for an Issue, run it as Standard.
- A Large task without child tasks: Claude proposes the split in its report and creates the Issues from the template.

## Issue scope and authorization
The active Issue is the source of truth. A Small task's PR body quotes the owner's request as its scope.
- **One Issue, one PR** into the integration branch named in `.ai/PROJECT.md`. Split only when one diff would be too large to review, and say on the Issue how and why. Never bundle another Issue's work.
- **Investigation or planning Issue:** authorizes the inspection and the plan it asks for, as a design doc in a draft PR for Codex. Its open choices are settled as "Plan" says. No implementation, commits or pushes unless it says so.
- **Implementation Issue:** starts only on the owner's word. That covers the whole delivery: branch, commits, draft PR, evidence, Codex review, in-scope fixes, merge on ACCEPTED. Do not re-ask for these steps unless the Issue withholds them.
- **Small task:** the request is the authorization. Same flow; review with `AI_SESSION=<id> bash .ai/tmp/review.sh <PR> none`.
- **Unclear scope or a real blocker:** finish the independent authorized work, publish findings and the exact decision needed, ask only that.

Start authorization carries across sessions. A verdict neither grants nor revokes it.

**Always needs explicit owner direction (the single list):** scope changes, starting a milestone run, production deploys and releases, repository settings, deleting branches, releases or evidence.

**Owner needed (everything else runs without them):** a stuck task, a PR Codex has not ACCEPTED at the cap, anything on the list above, and feel or fun checks at milestone end (games).

## Plan
Standard tasks and Large children plan first. Run `python .ai/tmp/issue-lint.py <issue>` first: `LINT: FAIL` means ask for the missing parts; a planning subagent writes the plan, dispatched with the Agent tool's `model: "fable"` (`"opus"` when Fable is unavailable or out of usage). The session never writes the plan in its own context. The plan is the body of a draft PR with one empty commit (`git commit --allow-empty`): files to touch, components and helpers to reuse, verification command, deferred owner checks. Every plan, implementation or investigation, settles open choices without the owner: take facts (commands, paths, versions) from the repository, and pick a sensible default for the rest (seeds, names, values). Record each choice and its reason in the plan. A `<command: find in repo>` or older `<command: ask owner>` placeholder in an Issue is such a fact: the plan names the command and cites the file it came from. "Owner decision" is only for items on the "Owner needed" list. Codex reviews it (`REVIEW.md`, "Plan-only PRs"). Gemini reviews round 1 in parallel; a fresh planning subagent posts the consolidation comment, and implementation waits for Codex ACCEPTED on the current revision (`REVIEW.md` "Gemini plan review"). ACCEPTED approves it; in a milestone run that is the owner's approval. Push the implementation to the same PR and review again. Plan rounds have their own cap; the count restarts at the first code push.

## Implement
- Check `git status` first. Never stash, reset, delete or commit unrelated work.
- Feature branch into the integration branch in `.ai/PROJECT.md`. Never change the branch strategy.
- Cut it from a freshly fetched base: `git fetch origin <integration branch> && git switch -c <task branch> origin/<integration branch>`. Never from a local or stale copy.
- **Dev pushes:** `apps` web projects push to dev without asking (the owner tests in dev). Games have no dev branch.
- **Pre-push gate:** before every push and every review, run `python .ai/tmp/gate.py`: it runs the integration branch's `.ai/checks.sh` (typecheck, lint, format, incremental build, spec load; the branch name comes from `.ai/PROJECT.md` on the remote default branch, never the task branch) and fails a branch that edits protected checks. Never the full build. Never push or review on a failed gate.
- **Tests:** only the filtered tests for the area touched (`.ai/PROJECT.md` "Tests for a task"). No full suite or build per task; check the PR's GitHub Actions instead. The full suite runs in "Milestone run".
- A push of only docs, workflow files or editor/agent settings skips the gate and tests; the report says so in one line.
- Report each verification level separately (compile, tests, runtime, visual, packaged build). One never proves another.

## Reuse before you build (mandatory)
Rules 1-4 apply to every UI codebase, rule 5 to all code. No screen, layout or component is rebuilt from scratch.
1. **Search first:** the locations in `.ai/PROJECT.md` "Shared code" (default: every `components/` folder and `packages/ui/`), and screens of the same kind in `pages/` or `app/`.
2. **Extend, don't fork:** if a component almost fits, add a prop or variant. Never copy, rename or near-duplicate it.
3. **New component last:** only when nothing can be reused or extended. Say why in one line in the report.
4. **One source of truth:** shared components live only in the shared locations, one per file, named for what they are; feature ones in the feature folder. Move one to shared when a second screen needs it (if in scope; otherwise note it). Screens of the same kind (list, detail, form, settings, dashboard) use the same layout and components.
5. **Backend too:** reuse services, helpers, queries and DTOs where they live. Extend them; never write a parallel version.

Before the first UI edit, read the UI rules doc named in `.ai/PROJECT.md` (`scripts/ui-rules-hook.py` blocks UI edits until then). The plan, or a Small task's report, names what it reuses or extends. A duplicated component or helper is a NEED CHANGES finding.

## Keep files small (mandatory)
For every code or markup file you create or edit:
1. Near 300 lines, split before adding more. 500 lines is the hard maximum.
2. Split by responsibility (partials, child components, hooks, helpers, modules), one job per file.
3. A file already over the limit: do not grow it. Split it only if the Issue (or Small request) covers that; otherwise name it in the report and propose a split Issue.

Exempt: Markdown docs, generated, vendored and lock files (`skills/`, `mods/`, `package-lock.json`, migrations, build output). Creating or growing a file past 500 lines is NEED CHANGES; `scripts/file-size-hook.py` (installed per PC by `SETUP.md`) blocks the edit.

## Task subagents and handoff
Every task step (plan, implement, fix, review consolidation) runs as a subagent: Agent tool, `general-purpose`, fresh context, no approval card. The current session only dispatches and checks GitHub. Never fork the conversation.
- **Models:** the master session (`opus`) only orchestrates. Planning, plan revisions and review consolidation: `fable`, else `opus` when Fable is unavailable or out of usage (say so in the status line). Implementing an approved plan and fixes: `sonnet` (default); `opus` for complex or design-heavy work or after a failed attempt. Mechanical or read-only work: `haiku`. Final review at the Codex cap: `fable`, else `opus`. Pass `model` on every Agent call: a call without it inherits the session's model (Opus, or the default in a `claude -p` task), so Fable steps silently run on Opus. This holds in `AI_ROLE=task` sessions too. `scripts/agent-model-hook.py` blocks a `general-purpose` or `Plan` Agent call without `model`.
- **Brief:** Issue or PR number, tier, risk, Milestone (if any), what done looks like. Return a short report.
- **Folder:** the dispatching session claims the folder and releases it at close-out; subagents do not. One subagent at a time per folder.
- **Context limit:** `scripts/context-hook.py` never blocks. At 30% of the model window a task (`AI_ROLE=task`) commits and pushes WIP, posts a handoff comment on the PR with **Done / Left / Next / Open findings**, and returns. Long tasks are expected; there is no limit on handoffs.
- **Next subagent:** the master starts a new one on the same PR while there is progress since the last handoff (new commits, or more checks passing). No progress over 2 consecutive handoffs means stuck: note it on the Issue and skip to the next independent task.
- **Self-split:** if the Left list has parts that can each be verified alone, the subagent creates child Issues from the template (`scripts/roadmap.py --create`), links them on the parent, and continues with the first.
- **Status line** per subagent: `Running #<issue> - <title> (<step>, <model>)`, then `Done #<issue> - <step>: <result>` or `Stopped #<issue> - <step>: <reason>`. Keep the task list current (`update_plan` or `TodoWrite`): one line per task, with its state.
- Keep design, combat or save logic and changes across three or more files out of `haiku`. Do not delegate steps under about three tool calls.
- **Parallel work** needs independent tasks, each in its own worktree (removed at close-out) or separate chat with one self-contained prompt (repository, Issue or PR, tier, scope, files, verification, done).
- Use the cheapest model that does the job. The main chat never changes model and never asks the owner to switch.

## Milestone run
Milestones are GitHub Milestones, never Issues; Issues are tasks only. A Milestone's description holds its outcome, out of scope, "Tasks" list in run order, owner checks, open questions and `## Run log` (template: `templates/MILESTONE.md`). "Run milestone <M<n> or title>" authorizes every open task Issue in it, in order.
1. Read the Run log, then find the first startable open task and any open PR for it. Skip a task whose dependency is blocked.
2. Check preconditions: `.ai/PROJECT.md` tool preconditions, and `bash .ai/tmp/review.sh --usage`.
3. Dispatch the task's subagents with `MILESTONE_RUN="<milestone title>"` on every review.
4. Check GitHub: PR merged, or stop note. Confirm the merged PR includes `.ai/STATE.md`. Close the task Issue if merged.
5. Append one line to the Run log (task, result, PR, handoffs). Go to step 1.

- **Master memory is GitHub.** The Run log is the record; after `/compact` or a restart the master re-reads it. At 35% the master (`AI_ROLE=master`), like any interactive chat, writes its handoff to the Run log and continues in a fresh session (`/compact` if it cannot start one). For long or overnight runs `scripts/milestone-loop.py` is a script master with no context. Both read the same Run log, so they can be swapped mid-milestone.
- Owner checks inside a task are deferred to the milestone end. They never block a task; each PR lists them.
- A stuck task, a Codex cap, DECLINED, a scope change or a real blocker halts only that task. Report it on its Issue and continue with the next independent task.
- Full test suite and build: once after the last task merges (for about 8+ tasks, also at the midpoint). Post results, failures included.
- **Close-out (no final task Issue):** when every task in "Tasks" is closed, the master runs the full check and the "Milestone checks" in `.ai/PROJECT.md` (e.g. save/load regression, dev export). Each defect becomes a fix Issue from the template, added to this Milestone's "Tasks"; the Milestone authorizes it, and it runs like any task. Repeat until a close-out adds no fix (the loop stops after 3). Owners add tasks at any time; the close-out always runs last.
- No startable task left: append "## Run summary" to the Milestone description (done, blocked and why, TBD decisions, one checklist of owner checks), say it in chat, and stop. Closing the Milestone or starting another needs the owner.

**Codex limit pause:** at 97% or more of the weekly limit, start no new task (finish the current one if its review passed). Post a pause note with the reset time, schedule a one-time wake-up then (for example `CronCreate`), and resume. Usage refreshes only after the next Codex run, so trust the clock after the reset.

## Kinds
- **Games:** one job at a time (one editor, one folder). Runs are silent (`OWNER.md`). Validate assets with the ai-toolkits CLI. Blender is mandatory: `modules/blender.md`. Asset flow and registry: `modules/assets.md`. Renders are the evidence. Feel and fun checks go to the owner at milestone end.
- **Web:** 2-3 tasks in parallel, each in its own worktree. Playwright screenshots are the evidence. A dev deploy needs no asking.
- **Backend:** contract check and migration dry run belong in the gate. Codex always reviews data or auth work. One job per schema at a time.
- **Other:** mostly Small. Self-tests run in CI.

## Evidence and handoff
- **Frontend apps (mandatory):** check every UI change in a real browser with `playwright-cli` (or `npx playwright cli`), and commit its screenshots with the PR so Codex sees them. If it cannot run, say why.

Before ending any session, publish without asking one of: investigation result, implementation and test report, or blocker report, on the active PR (else the Issue). It states references (Issue, PR, commit), work done and not done, actual commands and results, known limits, and the owner decision needed. A draft PR body follows the PR template (`templates/github/pull_request_template.md` in this repository, served to every repository by GitHub): Issue link, acceptance boxes with proof, checks table, evidence index; no auto-closing keywords.

Mark each check: executed, reported, code inspection, image-inspected or video-sampled. Never claim a check that did not run. If publishing fails, give the exact error, keep the report locally, and do not claim the handoff.

## Review
Codex review by precedence, first match wins. Domain rules beat risk.
1. Docs-only: no Codex.
2. Save, networking or security domain: Codex plan review and code review, always.
3. Standard or Large: Codex plan review; code review by risk (below).
4. Medium or high risk: Codex code review.
5. Low risk: no Codex.

Reassess risk if the diff touches sensitive files intake did not flag (see "Task size"). When Codex is required, `REVIEW.md` says how to run it. Codex unavailable: retry, then pause (see "Codex limit pause"). Never skip a required review.

The verdict decides:
- **ACCEPTED:** close-out. For investigation or planning Issues, or Issues whose criteria need owner approval, ACCEPTED means the plan is complete: mark ready, ask the owner, merge only on their word. In a milestone run ACCEPTED is the approval.
- **NEED CHANGES:** authorizes the listed in-scope corrections. Make them, verify, push, report, re-review.
- **DECLINED:** stop and report to the owner.

**Cap: 12 Codex reviews per phase.** Rounds 1–3 Luna low; 4–9 Terra low; 10–12 Sol medium. The plan and the code are separate phases, so the count restarts at the first code push. The same finding (same issue at the same location) unresolved after 2 consecutive rounds: escalate to the owner at once. At the cap without ACCEPTED: run one final Claude review (Fable at low effort, else Opus, thinking hard; `REVIEW.md` "At the cap"). Its ACCEPTED continues the task. Anything else: stop, report the full history, and wait (in a milestone run, mark stuck and move on).

A correction that changes scope, deploys or starts another task is never made from a verdict; report it.

## Close-out
On ACCEPTED (or when no Codex review was required and checks pass), without asking:
1. Update `.ai/STATE.md` (current and next), commit, push to the PR branch.
2. Mark the PR ready and merge into the integration branch.
3. Close the Issue, if any, and report the merge and the next task.
4. Clean up worktrees: run `git worktree list`. For each worktree this task created (`.ai/tmp/gemini-worktree` if it is still listed, and any task worktree this session added with `git worktree add`): if `git -C <path> status --porcelain` prints nothing, run `git worktree remove <path>`; if it prints changes, leave it and report its path and the changes. Never touch the main checkout or a worktree another session or the owner created. Then run `git worktree prune` and report anything it printed. A task that stops without merging does this after its handoff push.

Then stop, unless a milestone run is active. A merge may deploy a dev or staging site; production releases come only after dev testing and on the owner's word. `scripts/sync-preset.sh` PRs change only `.claude/settings.json`: no STATE update, and the script deletes the branch on merge.

## Record locations
Milestones: GitHub Milestones. Tasks: Issues titled `[<PREFIX>-<NNN>] <outcome>` (prefix from `.ai/PROJECT.md` "Task prefix", e.g. `[RTS-001]`). Plans: the plan PR body. Reports, evidence, reviews: PRs. Run state: the Milestone's `## Run log`. Handoffs: PR comments. Current pointers: `.ai/STATE.md`. Lasting decisions: linked Issues or the decisions file in `.ai/PROJECT.md` "Documentation index". Project facts and commands: `.ai/PROJECT.md`.

## Codex questions go to Terra
When a step would stop for an owner decision (scope, design, which option to take), ask Codex instead: `timeout 900 codex exec -m gpt-6.1-terra -c model_reasoning_effort="low" -s read-only "<question>" < /dev/null`, with the question, the options and the relevant files. Always keep the `timeout` and the `< /dev/null`: without them a stuck run waits forever. A timeout (exit 124) gets one retry; after a second one, pick the sensible default, record it as unanswered by Terra, and continue. Use effort `medium` only when the question involves too much scope. Record the answer and its reason in the PR or Issue. Write the owner only when `OWNER.md` says so. Owner direction of 2026-11-27.
