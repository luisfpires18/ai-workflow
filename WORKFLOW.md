# Shared AI workflow

## Roles
- **Owner:** writes Issues, approves plans, holds the decisions in "Issue scope and authorization".
- **Claude Code:** investigates, implements, tests, reports, runs the Codex review, merges on ACCEPTED. Creates Issues only when the owner asks.
- **Codex CLI:** read-only reviewer. Reviews the PR against its Issue (or PR body), returns one verdict, never edits.

## Start of session
1. Read `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `.ai/PROJECT.md`, the modules it lists and its state file (default `.ai/STATE.md`).
2. Read the active Issue and PR. GitHub is current; `STATE.md` can lag.
3. Summarize state and next step. A queued task is not permission to start it.

### One session per folder
Sessions in one folder share its branch and `.ai/tmp/`. Pick an ID once (`claude-<yyyymmdd-hhmm>`) and fetch `scripts/session.sh` to `.ai/tmp/session.sh`.
- Start: `bash .ai/tmp/session.sh claim <id>`. Exit 3 (`BUSY`): leave the folder alone, tell the owner, work read-only.
- Before each branch switch or review: `bash .ai/tmp/session.sh check <id>`; pass `AI_SESSION=<id>` to `review.sh`.
- End: `bash .ai/tmp/session.sh release <id>`.

A lock untouched for 2 hours is abandoned. Only the main session claims; subagents do not.

## Task size
Claude sets one tier per task; the owner can change it. The PR body's first line states it.

| Tier | When | Issue | Plan | Runs as |
|---|---|---|---|---|
| **Small** | One area, 1-2 files, obvious, no open decision | None: the chat request is the scope | None | Current session |
| **Standard** | Several files in one area, or a choice the owner must see | Required, owner-created | Plan PR, Codex-reviewed | Plan subagent (`opus`), then implement subagent (`sonnet`) |
| **Large** | Over one context (about 300k tokens), or parts verifiable alone | Child task Issues in a GitHub Milestone | Each child as Standard or Small | Master session, one child at a time |

- Standard or Large without an Issue: ask the owner to create one or to confirm Small. Do not start.
- A Small task that needs a plan, a decision or a second area: stop, ask for an Issue, run it as Standard.
- Large without child tasks: propose the split (order, scope, tier) and wait. A child still too big is split into child Issues first; the owner creates them.

## Issue scope and authorization
The active Issue is the source of truth. A Small task's PR body quotes the owner's request as its scope.
- **Investigation or planning Issue:** authorizes the inspection and the plan it asks for, as a design doc in a draft PR for Codex. Open choices go under "TBD" or "Owner decision". No implementation, commits or pushes unless it says so.
- **Implementation Issue:** starts only on the owner's word. That covers the whole delivery: branch, commits, draft PR, evidence, Codex review, in-scope fixes, merge on ACCEPTED. Do not re-ask for these steps unless the Issue withholds them.
- **Small task:** the request is the authorization. Same flow; review with `AI_SESSION=<id> bash .ai/tmp/review.sh <PR> none`.
- **Unclear scope or a real blocker:** finish the independent authorized work, publish findings and the exact decision needed, ask only that.

Start authorization carries across sessions. A verdict neither grants nor revokes it.

**Owner-only (the single list):** scope changes, starting a milestone run, production deploys and releases, repository settings, deleting branches, releases or evidence.

## Plan
Standard tasks and Large children plan first. The plan is the body of a draft PR with one empty commit (`git commit --allow-empty`): files to touch, components and helpers to reuse, verification command, deferred owner checks. Codex reviews it (`REVIEW.md`, "Plan-only PRs"). ACCEPTED approves it; in a milestone run that is the owner's approval. Push the implementation to the same PR and review again. Plan rounds count toward the 15-review cap.

## Implement
- Check `git status` first. Never stash, reset, delete or commit unrelated work.
- Feature branch into the integration branch in `.ai/PROJECT.md`. Never change the branch strategy.
- **Dev pushes:** `apps` web projects push to dev without asking (the owner tests in dev). Games have no dev branch.
- **Pre-push gate:** before every push, run `.ai/PROJECT.md` "Pre-push gate" (typecheck, lint, format, incremental build, spec load). Never the full build. Never push on an unrun gate.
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

## Subagents and separate chats
Before each delegation, tell the owner in one line which route and why.
- **Subagent:** a small or sequential step the main session needs right away. Agent tool, `general-purpose`. `model`: `opus` for planning, design-heavy or novel work, or after a failed attempt; `sonnet` to implement an approved plan (default); `haiku` for mechanical or read-only work; `fable` only when the owner asks. Brief it with Issue or PR, tier, Milestone and what done looks like; never fork the conversation. One at a time: they share the folder. It returns a short report; check GitHub (merged PR or stop note), not the transcript. The context hook warns at 300k tokens and blocks other tools at 350k; on the warning it commits, pushes, comments what is left on the PR and returns; start a new subagent on the same PR.
- **Separate chat:** independent tasks that can run in parallel; do not queue many subagents. Give the owner one self-contained prompt per chat: repository and folder, Issue or PR, tier, scope and out of scope, files, verification command, what done looks like. Each chat claims its own folder or worktree and branch.
- **Main chat keeps:** steps under about three tool calls, design, combat or save logic, review fixes, changes across three or more files.

Status line per subagent, on its own line: `Running #<issue> - <title> (<step>, <MODEL>)` at start (e.g. `Running #32 - Polish UI (implement, SONNET)`); `Done #<issue> - <step>: <result>` or `Stopped #<issue> - <step>: <reason>` at the end. Keep the task list current (`update_plan` in the desktop app, `TodoWrite` in the CLI): one line per task Issue with its state (pending, running, merged, stopped).

Use the cheapest setting that does the job. The main chat never changes model and never asks the owner to switch; route work through subagents.

## Milestone run
Milestones are GitHub Milestones, never Issues. The description holds outcome, out of scope, owner checks, open questions and a "Tasks" list in run order (`templates/MILESTONE.md`); its open task Issues are what is left. "Run milestone <M<n> or title>" authorizes every open task Issue in it, in that order.

The master keeps its context small: it may start one task session per task without asking. It must run in `bypassPermissions`, or each start waits on an approval card. One task session at a time (shared folder and claim), unless each has its own worktree and the project allows it. The task session runs its plan and implement subagents and stops at Codex ACCEPTED; the master checks GitHub, merges, updates `STATE.md` and starts the next.
1. Pick the first startable open task (skip one whose dependency is blocked) and any open PR for it.
2. Check `.ai/PROJECT.md` tool preconditions (e.g. Unity editor closed) and `bash .ai/tmp/review.sh --usage`.
3. Run it with `MILESTONE_RUN="<milestone title>"` on every review.
4. Check GitHub: PR merged and its files include `.ai/STATE.md` (`gh pr view <PR> --json files`), then close the Issue; or a stop note. Go to step 1.

- Owner checks inside a task are deferred to the milestone end and never block. Each PR lists them.
- A stop (15-review cap, 3 failed Codex runs, DECLINED, scope change, real blocker) halts only that task. Report it on its PR or Issue and go on with the next independent task.
- Full test suite and build: once after the last merge, and at the midpoint for 8+ tasks. Post results, failures included.
- Nothing startable left: append "## Run summary" to the Milestone description (done, blocked and why, TBD decisions, one checklist of deferred owner checks), say it in chat, stop. Closing the Milestone or starting another needs the owner.

**Codex limit pause:** at 97% or more of the weekly limit, start no new task (finish the current one if its review passed). Post a pause note with the reset time, schedule a one-time wake-up then (e.g. `CronCreate`), and resume. Usage refreshes only after the next Codex run, so trust the clock after the reset.

## Evidence and handoff
- **Games (mandatory):** `modules/blender.md` applies to every game repository; `scripts/adopt.sh` installs `scripts/blender.sh`.
- **Frontend apps (mandatory):** check every UI change in a real browser with `playwright-cli` (or `npx playwright cli`), and commit its screenshots with the PR so Codex sees them. If it cannot run, say why.

Before ending any session, publish without asking one of: investigation result, implementation and test report, or blocker report, on the active PR (else the Issue). It states references (Issue, PR, commit), work done and not done, actual commands and results, known limits, and the owner decision needed. A draft PR body adds the Issue link and an evidence index; no auto-closing keywords.

Mark each check: executed, reported, code inspection, image-inspected or video-sampled. Never claim a check that did not run. If publishing fails, give the exact error, keep the report locally, and do not claim the handoff.

## Review
After the report, run Codex as in `REVIEW.md`. The verdict decides:
- **ACCEPTED:** close-out. Exception, for investigation or planning Issues and criteria that need owner approval: mark ready, ask the owner, merge only on their word. In a milestone run ACCEPTED is the approval.
- **NEED CHANGES:** authorizes the listed in-scope fixes. Fix, verify, push, report, re-review.
- **DECLINED:** stop and report to the owner.

When Sonnet implemented, also run one read-only Opus review of the diff (`Agent`, `model: opus`) after Codex's first verdict. The stricter verdict applies. It does not count toward the cap. A fix that changes scope, deploys or starts another task is never made from a verdict; report it.

**Hard cap: 15 Codex reviews per PR.** If the 15th is not ACCEPTED, stop, report the history and wait (in a milestone run, move on).

## Close-out
On ACCEPTED, without asking:
1. Update `.ai/STATE.md` (current and next), commit, push to the PR branch.
2. Mark the PR ready and merge into the integration branch.
3. Close the Issue, if any, and report the merge and the next task.

Then stop, unless a milestone run is active. A merge may deploy a dev or staging site; production releases come only after dev testing and on the owner's word. `scripts/sync-preset.sh` PRs change only `.claude/settings.json`: no STATE update, and the script deletes the branch on merge.

## Record locations
Milestones: GitHub Milestones. Tasks: Issues titled `[<PREFIX>-<NNN>] <outcome>` (prefix from `.ai/PROJECT.md` "Task prefix", e.g. `[RTS-001]`). Plans: the plan PR body. Reports, evidence, reviews: PRs. Current pointers: `.ai/STATE.md`. Lasting decisions: linked Issues or the decisions file in `.ai/PROJECT.md` "Documentation index". Project facts and commands: `.ai/PROJECT.md`.
