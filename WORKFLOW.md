# Shared AI workflow

Applies to every repository that links here from its `CLAUDE.md`. The repository's own `.ai/PROJECT.md` and `CLAUDE.md` override this file where they differ.

## Roles
| Role | Who | Does |
|---|---|---|
| Owner | the user | Brainstorms (often with ChatGPT) and creates the GitHub Issues. Approves plans and scope changes. Decides deployments, starting a tracker run, and any scope change. |
| Implementer | Claude Code | Investigates, implements and tests within the active task. Publishes reports. Runs the Codex review and acts on its verdict. Merges on ACCEPTED (see "Close-out"). |
| Reviewer | Codex CLI, read-only | Independently reviews the PR against its Issue (or its PR body, when there is no Issue) and returns one verdict. Never edits files. |

Claude does not create Issues unless the owner asks. ChatGPT is optional: the owner may use it for brainstorming, planning and Issue writing.

## Start of session
1. Read this file, `REVIEW.md`, `OWNER.md`, any modules listed in `.ai/PROJECT.md`, then `.ai/PROJECT.md` and `.ai/STATE.md`. Game repositories read `modules/blender.md` when a task touches 3D assets or Blender.
2. Retrieve the active Issue and PR from GitHub, including the full scope and approval boundaries. `STATE.md` can lag; GitHub is current.
3. Summarize the state and the next step. A queued task is not permission to start it.

### One session per folder
Two sessions in one repository folder share its checked-out branch and `.ai/tmp/`, so one silently breaks the other's work. This applies to every tier, Small included. Before changing anything in the folder (switching branches, committing, running `review.sh`):
1. Pick a session ID once, for example `claude-<yyyymmdd-hhmm>`, and keep using it.
2. Fetch `scripts/session.sh` from this repository to `.ai/tmp/session.sh` and run `bash .ai/tmp/session.sh claim <id>`. Exit 3 (`BUSY`) means another session holds the folder: do not touch it; tell the owner, and work only read-only.
3. Before each branch switch or review, run `bash .ai/tmp/session.sh check <id>`, and pass `AI_SESSION=<id>` to `review.sh`.
4. At the end of the session (for a child session, at its close-out), run `bash .ai/tmp/session.sh release <id>`.
A lock untouched for 2 hours counts as abandoned.

## Task size
Every task has one tier. Claude sets it from the request and the code it touches; the owner can change it. The PR body's first line states the tier.

| Tier | Use when | Issue | Plan | Sessions |
|---|---|---|---|---|
| **Small** | One area, one or two files, an obvious change, no open decision | None: the owner's chat request is the scope | None | The current session only |
| **Standard** | Several files in one area, or a choice the owner must see before code is written | Required, created by the owner | A plan PR, reviewed by Codex, before implementation | A plan child (Opus), then an implement child (Sonnet) |
| **Large** | Too big for one context (about 300k tokens), or several parts that can each be finished and verified alone | Required: a parent Issue, or a tracker whose checklist lists child tasks | Each child task plans as Standard (or Small) | A master session, then one child session per child task, run one at a time |

- Standard or Large work without an Issue: Claude says so and asks the owner to create the Issue, or to confirm the task is Small. It does not start the work.
- A Small task that turns out to need a plan, a decision or a second area: stop, ask the owner for an Issue, then run it as Standard.
- A Large task with no child tasks yet: Claude proposes the split (order, scope and tier of each part) in its report and waits for the owner to create the child Issues.

## Issue scope and authorization
The active Issue is the source of truth for what work is authorized. A Small task has no Issue, so the PR body quotes the owner's request as its scope.
- **Investigation or planning Issue:** authorizes the inspection, analysis and written plan it requests. Deliver the plan as a design document in a draft PR, so Codex can review it; put open numbers and choices under "TBD" or "Owner decision" instead of inventing them. It does not authorize implementation, project or save changes, commits or pushes unless it says so.
- **Implementation Issue (Standard or Large):** start only when the owner directs it. That start authorizes the complete in-scope delivery: scoped commits, pushing the feature branch, opening and updating a draft PR, publishing required evidence, running the Codex review, making its in-scope corrections, and merging on ACCEPTED. Do not ask again for these routine steps unless the Issue withholds them.
- **Small task (no Issue):** the owner's chat request is the authorization and the scope. Run the same flow without asking again: claim the folder ("One session per folder" applies to every tier), branch, implement, test, push, open a draft PR whose body quotes the owner's request as its scope, run `AI_SESSION=<id> review.sh <PR> none`, and merge on ACCEPTED. Production releases still follow the repository's rules.
- **Unclear scope or a real blocker:** do the authorized independent work first, publish the findings and the exact decision needed, then ask only that decision.

The start authorization carries across sessions. A review verdict neither revokes nor creates it. Changing scope, deploying and starting a tracker run always need the owner.

## Tracker run (optional)
A tracker is an Issue whose checklist lists its child tasks in order. The owner says "Run tracker #<N>" to start it. That authorizes every unticked child task, in checklist order, without further owner direction:
- Each child task follows its tier: Small or Standard, run through the Large-task sessions below when the tracker has a master.
- Planning inside the run: Codex ACCEPTED counts as the owner's approval; merge and continue. Open numbers stay marked TBD.
- Owner checks inside a task (acceptance criteria such as "owner reviews behaviour and evidence, then accepts", or an owner playtest) are deferred to the tracker end. They never block a task: Codex reviews everything else, and the task merges on ACCEPTED. Each PR lists its deferred owner checks (what to play or look at, and where); the tracker summary collects them for the owner.
- Run reviews with `MILESTONE_RUN=<tracker>` (the flag `review.sh` reads) so Codex applies this rule.
- After a close-out, start the next unticked task. Skip a task whose dependency is blocked; take it up again once the blocker clears.
- A stop (15-review cap, 3 failed Codex runs, DECLINED, a scope change, or a real blocker) halts only that task: report it on its PR or Issue and continue with the next independent task.
- When no startable task is left, post the summary on the tracker (done, blocked and why, decisions taken as TBD, and the deferred owner checks of every task as one checklist) and stop. Closing the tracker and starting another one need the owner.

## Sessions by tier
- **Small:** the current session does all of it. No child sessions and no plan step. Cheap steps may go to subagents (see "Model and effort").
- **Standard:** the current session becomes the **master** for this one task. It runs no task itself: it starts a plan child, then an implement child (see "Master and child sessions"). A tracker run works the same way, one task at a time.
- **Large:** the current session becomes the master. It starts one child session per child task, and each child runs its own Standard or Small flow. A child that is still too big for one context applies "Sub-nesting" below.

### Master and child sessions
The owner starts a master in a Claude Code desktop session in the repository. The master does not ask first. Before starting a child, it checks the preconditions below. Why: every turn re-reads the whole context. One session running several tasks pays for every earlier task on every later tool call; a child per task keeps each context near its own size (about 70k baseline plus its own work).

**Master** (keeps its context small; Sonnet or Haiku at low effort is enough):
1. Read the Issue, or the tracker. Find the first startable unticked task, and any open PR for it.
2. Check the preconditions below.
3. Start a child session with `start_session`: fresh context (never a fork), its own name, and this brief only:
   ```text
   Task #<issue> (tier <Standard|Small>), <of tracker #<tracker>, or none>. Follow the shared workflow from "Start of session" through close-out, with MILESTONE_RUN=<tracker> when there is a tracker. If a PR for it is open, continue it. End by reporting merged, or stopped and why, on the PR or Issue.
   ```
   Always pass `model` and `permission_mode: "auto"` to `start_session`. Omitted, the child inherits the master's model and mode; a child can never get a higher permission mode than the master, so the owner starts the master in Auto. Pick the model per step:
   - `claude-opus-5-5`: planning, design-heavy or novel work (new architecture, tricky math, debugging an unknown cause), or after a Sonnet child stopped twice on the same task.
   - `claude-sonnet-5-5` (default): implementing from an Opus-written plan that names the files to touch, the helpers to reuse, and the verification command.
   - `claude-haiku-5-5`: mechanical or read-only work (doc ticks, renames, STATE updates, lookups).
   - `claude-fable-5-2`: only where the owner asks for it, or a task Opus failed.

   **Plan, then implement.** A Standard task runs as two sequential children, started by the master in Auto mode (never Plan mode: its approval waits for the owner and stalls the run):
   1. **Plan child** (Opus), brief: `Plan task #<issue>. Change no code. Open a draft PR from one empty commit (`git commit --allow-empty`) with the plan as the PR body (files to touch, helpers to reuse, verification command, deferred owner checks), and run the Codex review until ACCEPTED; revise the PR body on NEED CHANGES. No plan file is committed. Report the PR and verdict.` Codex's ACCEPTED is the plan approval (see "Plan" and `REVIEW.md`); DECLINED stops the task. The master deletes the plan child (`delete_session`) when it reports.
   2. **Implement child** (Sonnet), brief: the task brief above, plus `Implement the approved plan in the body of draft PR #<PR>, on that PR.`
   If Codex is at its weekly limit, the plan child may use an Opus `Agent` subagent as the reviewer instead.
4. Wait. The app wakes the master when the child ends a turn. Never poll, and never read the child's transcript, diffs or logs.
5. Check the result on GitHub only: PR merged, or the stop note. The child's close-out owns the `.ai/STATE.md` update; the master checks only that the merged PR's file list includes it (`gh pr view <PR> --json files`), without reading the diff. If it is missing, the next child adds it before starting its own task. Post one line on the tracker or parent Issue (task, PR, merged or stopped and why, the child's context use if known), tick the task if merged, delete the child (`delete_session`), and go to step 1.
6. Run children one at a time: they share the folder. Parallel children need their own worktrees and independent tasks.

As a fallback in case a child hangs, the master may invoke the `loop` skill with no interval and this prompt; it schedules long wake-ups (20 minutes or more), and each one first checks whether a child is still working. The `loop` skill is part of this workflow, so it is allowed even where `.ai/PROJECT.md` lists only certain skills.

```text
Run tracker #<tracker> following the shared workflow's "Tracker run".
```

The master's state lives on the tracker or Issue, so a restarted master resumes from GitHub alone.

**Child**:
- Claims the folder with its own session ID (see "One session per folder") and releases it at close-out. The master never claims the folder.
- Reads only what it needs. `review.sh` keeps Codex's full output in its log file; read the verdict and findings, not the whole log.
- Owns exactly one task, and reports only to the session that started it.
- **Sub-nesting:** if its task is too big for one context, or has independent parallel parts, the child becomes a master for that task: it starts its own nested sessions (same rules: one responsibility each, explicit `model` and `permission_mode`, reporting back to it). Parallel nested sessions need their own worktrees; sequential ones (plan, then implement) may share the folder.
- Deletes each nested session it started (`delete_session`) once that session's work is merged or done. The owner allows this without asking.
- Context ceiling: at about 300k tokens, commit, push, comment on the PR where the work stands and what is left, and stop. The master starts a fresh child for the same task, which continues the open PR. A Large Issue likely to exceed this should be split into child tasks before it starts.

Before the first task, and before each new task (Standard, Large or tracker child):
- Check the repository's tool preconditions in `.ai/PROJECT.md` (for Unity: the editor must be closed).
- Run `bash .ai/tmp/review.sh --usage`. It prints `CODEX USAGE: 5h <n>%, week <n>%` and `CODEX WEEK RESETS: <time>`.

**Pausing for the Codex limit.** At 97% or more of the weekly limit, start no new task (finish the current one only if its review already passed). Post a pause note on the tracker or Issue with the reset time, and keep the master's loop alive (start it if it is not running): at each wake-up, if the reset time has not passed, do nothing and wait again (up to an hour per wait). Once it has passed, continue the run. The usage figures only refresh after the next Codex run, so after the reset time trust the clock, not the old percentage.

The run ends (and stops the fallback loop) only when the tracker summary is posted, or the Large Issue is merged or stopped.

## Plan
Standard tasks and Large child tasks plan before they implement. Discuss scope, acceptance criteria, tests and evidence. The plan is the body of a draft PR made from one empty commit: files to touch, existing helpers to reuse, the verification command, and the deferred owner checks. Codex reviews it (see "Plan-only PRs" in `REVIEW.md`).
- The owner approves the plan, or, during a tracker run, Codex ACCEPTED does (see "Tracker run").
- A Small task has no plan step: the owner's request is the plan.

## Implement
- Check `git status` first. Preserve unrelated work: never stash, reset, delete or commit it.
- Use a feature branch targeting the integration branch named in `.ai/PROJECT.md`. Never change the branch strategy.
- Run the checks `.ai/PROJECT.md` prescribes for a task. A tracker run may continue unattended; nothing outside this workflow may.
- A PR that changes only documentation, workflow files or editor/agent settings (nothing the game or app builds or runs) needs no tests; its report says so in one line.
- Report each verification level separately (for example compile, automated tests, runtime check, visual inspection, packaged build). Passing one never proves another.

## Evidence and handoff
Before ending any session, publish one of these to GitHub: an investigation result, an implementation and test report, or a blocker report. Use the active PR, otherwise the Issue. Do not ask whether to post it.

A report states: exact references (Issue, PR, commit), work done and not done, the actual commands and results, known limits, and the exact owner decision needed, if any. A draft PR body also has the Issue link and an evidence index. Do not use automatic closing keywords.

Mark each check as personally executed, reported, code inspection, image-inspected or video-sampled. Never claim a check that did not run. If publishing fails, state the exact error, keep the report locally and never claim the handoff succeeded.

## Review
After publishing the report, Claude runs the Codex review as described in `REVIEW.md`. Codex's verdict is the review decision:
- **ACCEPTED:** go to close-out. Exception: for an investigation or planning Issue, or any Issue whose acceptance criteria require owner approval, ACCEPTED only means the plan is complete and in scope. Mark the PR ready, ask the owner to approve, and merge only after the owner says so. During a tracker run, ACCEPTED is the approval (see "Tracker run").
- **NEED CHANGES:** the verdict itself authorizes the listed in-scope corrections. Make them, verify them, push, report on the PR, and review again.
- **DECLINED:** stop and report to the owner.

When Sonnet implemented the change, Claude also runs one Opus review of the PR diff (an `Agent` subagent with `model: opus`, read-only, returning ACCEPTED, NEED CHANGES with a list, or DECLINED). Run it after Codex's first verdict, not on every re-review. The stricter of the two verdicts applies. Opus findings count toward the same 15-review cap.

A correction that would change scope, deploy, or start another task is never made from a verdict; report it to the owner instead.

**Hard cap: 15 reviews per PR.** If the 15th review is not ACCEPTED, stop: something is wrong with the task, the Issue or the review. Report the full history to the owner and wait (in a tracker run, move on to the next independent task).

## Close-out
On ACCEPTED, Claude does, without asking:
1. Mark the draft PR ready and merge it into the integration branch.
2. Close the Issue (if any) and tick it in its tracker or parent Issue, if any.
3. Update `.ai/STATE.md` (current and next pointers) in the same PR before merging, or in a small follow-up commit if the PR is already merged.
4. Report the merge and the next queued task to the owner.

Where merging into the integration branch deploys a dev or staging environment (for example a `dev` branch with its own site), that deploy is part of the merge and allowed. Releasing to production always needs the owner, after they have tested on dev.

Then stop, unless a tracker run is active: then start the next task. Deployments to production, scope changes, repository settings, and deleting branches, releases or evidence always need explicit owner direction.

## Record locations
Roadmap, trackers and milestones: GitHub Issues as named in `.ai/PROJECT.md`. Task plans: the body of the plan PR. Reports, evidence and reviews: PRs. Current pointers: `.ai/STATE.md`. Lasting decisions: `.ai/DECISIONS.md` or the linked Issues. Project facts and commands: `.ai/PROJECT.md`.

## Model and effort
Use the cheapest setting that does the task well. Do not ask the owner to switch models for routine work. The Codex review model and effort are fixed in `REVIEW.md`.

### Routing to cheaper models
- The main chat never changes model. Route work through subagents (the `Agent` tool with `model`), never through new sessions; a subagent runs inside the current turn and returns one report.
- `haiku`: searches, log and test-output digests, mechanical edits to one or two files. `sonnet`: routine code changes in one area. Keep design, combat or save logic, review fixes and changes across three or more files in the main chat. Use `opus` or `fable` only when a cheaper agent fails twice or the step is design-heavy.
- Do not delegate a step of fewer than about three tool calls; a subagent starts cold and rereads what the main chat already has.
- Announce each hand-off on its own line, with the model in capitals: `Sending it to SONNET: <step>` before the call, and `SONNET returned back with a report: <one-line result>` after it.
