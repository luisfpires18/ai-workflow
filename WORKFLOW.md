# Shared AI workflow

## Roles
| Role | Who | Does |
|---|---|---|
| Owner | you | Brainstorms (ChatGPT optional) and writes Issues. Approves plans. Decides what "Issue scope and authorization" reserves for the owner. |
| Implementer | Claude Code | Investigates, implements, tests, publishes reports, runs the Codex review, merges on ACCEPTED. |
| Reviewer | Codex CLI, read-only | Reviews the PR against its Issue (or PR body) and returns one verdict. Never edits files. |

Claude creates Issues only when the owner asks.

## Start of session
1. Read `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, then `.ai/PROJECT.md`, the modules it lists, and the state file it names (`.ai/STATE.md` by default).
2. Read the active Issue and PR on GitHub. GitHub is current; `STATE.md` can lag.
3. Summarize the state and next step. A queued task is not permission to start it.

### One session per folder
Two sessions in one folder share its branch and `.ai/tmp/`.
1. Pick a session ID once, e.g. `claude-<yyyymmdd-hhmm>`.
2. Fetch `scripts/session.sh` to `.ai/tmp/session.sh`, then `bash .ai/tmp/session.sh claim <id>`. Exit 3 (`BUSY`): do not touch the folder; tell the owner; work read-only.
3. Before each branch switch or review: `bash .ai/tmp/session.sh check <id>`; pass `AI_SESSION=<id>` to `review.sh`.
4. At the end: `bash .ai/tmp/session.sh release <id>`.
A lock untouched for 2 hours counts as abandoned.

## Task size
Every task has one tier. Claude sets it; the owner can change it. The PR body's first line states it.

| Tier | Use when | Issue | Plan | Runs as |
|---|---|---|---|---|
| **Small** | One area, one or two files, obvious change, no open decision | None: the owner's chat request is the scope | None | Current session |
| **Standard** | Several files in one area, or a choice the owner must see first | Required, owner-created | Plan PR, Codex-reviewed, before code | Current session, with plan and implement subagents |
| **Large** | Too big for one context (about 300k tokens), or parts that can each be verified alone | Required: child task Issues grouped in a GitHub Milestone | Each child plans as Standard or Small | Current session as master; one child task at a time, as subagents |

- Standard or Large without an Issue: Claude asks the owner to create one or to confirm Small. It does not start.
- A Small task that needs a plan, a decision or a second area: stop, ask for an Issue, then run it as Standard.
- A Large task without child tasks: Claude proposes the split (order, scope, tier) in its report and waits for the owner.

## Issue scope and authorization
The active Issue is the source of truth. A Small task's PR body quotes the owner's request as its scope.
- **Investigation or planning Issue:** authorizes the inspection and the written plan it asks for, delivered as a design doc in a draft PR for Codex. Open choices go under "TBD" or "Owner decision". No implementation, saves, commits or pushes unless it says so.
- **Implementation Issue:** starts only when the owner directs it. That start covers the whole in-scope delivery: commits, feature branch, draft PR, evidence, Codex review, in-scope corrections, merge on ACCEPTED. No re-asking for these routine steps unless the Issue withholds them.
- **Small task:** the owner's request is the authorization. Same flow: claim folder, branch, implement, test, push, draft PR quoting the request, `AI_SESSION=<id> bash .ai/tmp/review.sh <PR> none`, merge on ACCEPTED.
- **Unclear scope or a real blocker:** finish the authorized independent work, publish findings and the exact decision needed, then ask only that decision.

The start authorization carries across sessions. A review verdict neither revokes nor creates it.

**Always needs explicit owner direction:** scope changes, starting a milestone run, production deploys and releases, repository settings, and deleting branches, releases or evidence. This is the only list; other sections refer to it.

## Plan
Standard and Large child tasks plan before they implement. The plan is the body of a draft PR made from one empty commit (`git commit --allow-empty`): files to touch, components and helpers to reuse, verification command, deferred owner checks. Codex reviews it (see "Plan-only PRs" in `REVIEW.md`). ACCEPTED approves the plan; in a milestone run ACCEPTED is the owner's approval. A Small task has no plan step.

An accepted plan PR is not closed out. Push the implementation commits to the same PR and run the review again. Plan rounds count toward the PR's 15-review cap.

## Implement
- Check `git status` first. Never stash, reset, delete or commit unrelated work.
- Feature branch into the integration branch named in `.ai/PROJECT.md`. Never change the branch strategy.
- **Pre-push gate:** before every push, run the checks `.ai/PROJECT.md` "Pre-push gate" lists (typecheck, lint, format, incremental build or compile, spec load). It is never the full build. Never push on an unrun gate.
- **Tests:** per task, run only the filtered tests for the area touched (`.ai/PROJECT.md` "Tests for a task"). No full suite or full build per task. Check the PR's GitHub Actions result, not a full local run. When the full suite runs: see "Milestone run".
- A push that changes only docs, workflow files or editor/agent settings skips the gate and needs no tests; its report says so in one line.
- Report each verification level separately (compile, tests, runtime, visual, packaged build). Passing one never proves another.

## Reuse before you build (mandatory)
Steps 1-5 apply to every repository with a UI codebase; step 6 applies to all code. The frontend is where it matters most: no screen, layout or component gets rebuilt from scratch.

1. **Search first.** Before writing any UI, search the shared component locations named in `.ai/PROJECT.md` "Shared code" (if that section is missing, every `components/` folder; for example `components/`, `components/ui/`, `packages/ui/`) and the screens of the same kind in `pages/` or `app/`. Use what already does the job.
2. **Extend, don't fork.** If a component almost fits, add a prop or variant to it. Never copy it, rename it, or build a near-duplicate.
3. **New component only as a last resort.** Create one only when no existing component can reasonably be reused or extended. Say why in one line in the PR report.
4. **One source of truth.** Shared components live only in the shared locations, one component per file, named for what it is. Feature-specific ones go in that feature's folder. Move a component to the shared location as soon as a second screen needs it, if that file is in scope; otherwise note it in the report.
5. **Same kind, same parts.** Every screen of the same kind (list, detail, form, settings, dashboard) uses the same shared layout and components, so a change to one component updates every screen.
6. **Backend too.** Reuse existing services, helpers, queries and DTOs in the layer where they already live. Extend them instead of writing a parallel version.

Before the first UI edit, read the UI rules doc named in `.ai/PROJECT.md` (a hook, `scripts/ui-rules-hook.py`, blocks UI edits until it is read). The plan names the components and helpers it reuses or extends; a Small task names them in the PR report. Duplicating an existing component or helper is a NEED CHANGES finding in review.

## Keep files small (mandatory)
Applies to every file you create or edit.

1. **Split at 300 lines.** Once a file approaches 300 lines, split it before adding more.
2. **500 lines is the hard maximum.** No file you create or grow may exceed it.
3. **Split by responsibility.** Use partials, child components, hooks, helpers and separate modules. Each new file has one clear job, and the reuse rules above still apply.
4. **Files already over the limit.** Do not grow them. Split one in this change only if the Issue (or a Small task's request) covers it; otherwise name it in the PR report and propose a split Issue.

Applies to code and markup. Exempt: Markdown docs, generated, vendored and lock files, including `skills/`, `mods/` and other third-party copies (for example `package-lock.json`, migrations, build output). A file this PR creates or grows past 500 lines is a NEED CHANGES finding in review. A Claude Code hook (`scripts/file-size-hook.py`, installed per PC by `SETUP.md`) blocks such an edit as it is made.

## Subagents and separate chats
For each delegation, pick the approach that fits and tell the owner which one and why, in one line, before starting:
- **Subagent:** a small or sequential step whose result the main session needs right away (a lookup, one task's plan or implement step).
- **Separate chat:** several independent tasks that could run in parallel. Do not queue many subagents: the owner waits on the whole queue. Give the owner one self-contained prompt per chat to paste: repository and folder, Issue or PR, tier, scope and out of scope, files, verification command, and what done looks like. Each chat claims its own folder or worktree (see "One session per folder") and works on its own branch.

**Milestone runs** (owner, 2026-11-20): the master may start one session per task without asking, so its own context stays small. One task session at a time: they share the folder and the master's claim. The task session runs the plan and implement subagents itself and stops at Codex ACCEPTED; the master checks GitHub, merges, updates `STATE.md` and starts the next. The master must be in `bypassPermissions`, or each start waits on an approval card. No parallel task sessions unless each has its own worktree and the project allows it.

The rules below apply to subagents.

- **Small:** current session does all. Cheap steps may go to subagents.
- **Standard:** current session starts a plan subagent (Opus), then an implement subagent (Sonnet).
- **Large:** current session is the master. It runs one child task at a time, each as Standard or Small. A child still too big is split into child Issues first; the owner creates them.

Rules:
- Agent tool, `subagent_type` general-purpose. `model`: `opus` for planning, design-heavy or novel work, or after a failed attempt; `sonnet` for implementing an approved plan (default); `haiku` for mechanical or read-only work; `fable` only when the owner asks.
- The main session claims the folder once and releases it at close-out. Subagents do not.
- Brief each one with the Issue or PR number, tier, Milestone (if any) and what done looks like. Never fork the conversation.
- One at a time: they share the folder. Parallel work goes to separate chats, each with its own worktree and an independent task.
- Return a short report. The main session checks GitHub (PR merged or stop note), not the transcript or logs.
- Near 300k tokens: commit, push, comment on the PR with what is left, and return. The main session starts a new subagent on the same PR.
- Status line in the main chat for every subagent, on its own line:
  - Start: `Running #<issue> - <task title> (<step>, <model>)`, e.g. `Running #32 - Polish UI (implement, SONNET)`.
  - End: `Done #<issue> - <step>: <one-line result>` or `Stopped #<issue> - <step>: <reason>`.
- Keep the session's task list current (`update_plan` in the desktop app, `TodoWrite` in the CLI): one line per task Issue in the Milestone or run, with its state (pending, running, merged, stopped).
- Do not delegate steps under about three tool calls.
- Keep design, combat or save logic, review fixes and changes across three or more files in the main chat.

## Milestone run
Milestones are GitHub Milestones (the repository's Milestones page), never Issues. Issues are for tasks only. A Milestone's description holds its outcome, out of scope, owner checks, open questions and a "Tasks" list in run order (template: `templates/MILESTONE.md`); its open task Issues are what is left. "Run milestone <M<n> or title>" authorizes every open task Issue in that Milestone, in the listed order.
1. Find the first startable open task and any open PR for it. Skip a task whose dependency is blocked.
2. Check preconditions: `.ai/PROJECT.md` tool preconditions (e.g. Unity editor closed), and `bash .ai/tmp/review.sh --usage`.
3. Run the task's subagents (above) with `MILESTONE_RUN="<milestone title>"` on every review.
4. Check the result on GitHub: PR merged, or stop note. Confirm the merged PR's files include `.ai/STATE.md` (`gh pr view <PR> --json files`). Close the task Issue if merged.
5. Go to step 1.

- Owner checks inside a task (for example "owner reviews, then accepts") are deferred to the milestone end. They never block a task. Each PR lists them; the summary collects them.
- A stop (15-review cap, 3 failed Codex runs, DECLINED, scope change, real blocker) halts only that task. Report it on its PR or Issue and continue with the next independent task.
- Full test suite and build: once after the last task merges, before the summary. For about 8+ tasks, also at the midpoint. Post results, failures included.
- No startable task left: append the summary to the Milestone's description under "## Run summary" (done, blocked and why, TBD decisions, one checklist of deferred owner checks), say it in chat, and stop. Closing the Milestone or starting another needs the owner.

**Codex limit pause:** at 97% or more of the weekly limit, start no new task (finish the current one if its review passed). Post a pause note with the reset time. Schedule a one-time wake-up at the reset time (for example `CronCreate`), then resume. Usage figures refresh only after the next Codex run, so trust the clock after the reset.

## Evidence and handoff
**Frontend apps (mandatory):** check every UI change in a real browser with `playwright-cli` (or `npx playwright cli` where the repository has Playwright), and commit the screenshots it takes with the PR so Codex sees them (`REVIEW.md` step 4). If it cannot run, say why in the report.

Before ending any session, publish one of: investigation result, implementation and test report, or blocker report. Use the active PR, otherwise the Issue. Do not ask first.

A report states: references (Issue, PR, commit), work done and not done, actual commands and results, known limits, and the owner decision needed. A draft PR body adds the Issue link and an evidence index. No automatic closing keywords.

Mark each check: personally executed, reported, code inspection, image-inspected or video-sampled. Never claim a check that did not run. If publishing fails, give the exact error, keep the report locally, and never claim the handoff succeeded.

## Review
After the report, Claude runs Codex as in `REVIEW.md`. The verdict decides:
- **ACCEPTED:** close-out. Exception: investigation or planning Issues, or Issues whose criteria need owner approval. Then ACCEPTED means the plan is complete: mark ready, ask the owner, merge only on their word. In a milestone run ACCEPTED is the approval.
- **NEED CHANGES:** the verdict authorizes the listed in-scope corrections. Make them, verify, push, report, re-review.
- **DECLINED:** stop and report to the owner.

When Sonnet implemented, Claude also runs one read-only Opus review of the diff (`Agent`, `model: opus`) after Codex's first verdict, not on every re-review. The stricter verdict applies. Opus does not count toward the cap; the cap counts only Codex comments.

A correction that changes scope, deploys or starts another task is never made from a verdict; report it.

**Hard cap: 15 reviews per PR.** If the 15th is not ACCEPTED, stop, report the full history, and wait (in a milestone run, move on).

## Close-out
On ACCEPTED, without asking:
1. Update `.ai/STATE.md` (current and next pointers), commit, and push to the PR branch.
2. Mark the draft PR ready and merge into the integration branch.
3. Close the Issue, if any.
4. Report the merge and the next queued task.

A merge that deploys a dev or staging site is allowed as part of the merge. Production releases happen only after dev testing, and only as the owner list under "Issue scope and authorization" says.

Exception: `scripts/sync-preset.sh` PRs change only `.claude/settings.json`. They skip the STATE update, and the script deletes their head branch on merge.

Then stop, unless a milestone run is active; then start the next task.

## Record locations
Milestones: GitHub Milestones. Tasks: GitHub Issues, titled `[<PREFIX>-<NNN>] <outcome>` with the prefix and number style from `.ai/PROJECT.md` "Task prefix" (e.g. `[RTS-001]`). Plans: the plan PR body. Reports, evidence, reviews: PRs. Current pointers: `.ai/STATE.md`. Lasting decisions: linked Issues, or a decisions file listed in `.ai/PROJECT.md` "Documentation index". Project facts and commands: `.ai/PROJECT.md`.

## Model and effort
Use the cheapest setting that does the task well. Do not ask the owner to switch models. The Codex review model is set in `scripts/review.sh`; its effort defaults there and can change in `.ai/PROJECT.md` "Review overrides". The main chat never changes model; route work through subagents.
