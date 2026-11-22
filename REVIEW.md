# Codex review

Claude runs this after publishing its report. Codex is the reviewer; Claude never writes or edits the verdict.

## Run
From the repository root, on the PR's head branch, pushed:

```bash
mkdir -p .ai/tmp
gh api repos/luisfpires18/ai-workflow/contents/scripts/review.sh -H "Accept: application/vnd.github.raw" > .ai/tmp/review.sh
AI_SESSION=<your session id> [MILESTONE_RUN="<milestone title>"] bash .ai/tmp/review.sh <PR> [ISSUE|none] [effort]   # no Issue: omit it or pass none; the PR body is the scope
bash .ai/tmp/review.sh --usage        # Codex plan usage and the weekly reset time
```

Run in the background (about a minute, longer with media). Effort defaults to `low`; `.ai/PROJECT.md` "Review overrides" may change it.

Exit codes: `0` ACCEPTED, `10` NEED CHANGES, `11` DECLINED, `20` cap reached, `30` three failed runs, `2` setup error (the message says what to fix).

## What the script does
1. Refuses if another live session holds the folder (`AI_SESSION`, see `WORKFLOW.md`; a lock untouched for 2 hours is ignored). Checks `gh` and `codex` exist and the local branch matches the PR head on origin.
2. Counts earlier Codex reviews on the PR (comments starting with `<!-- codex-review -->`). At 15, it stops: cap reached.
3. Saves review inputs to `.ai/tmp/review/`: PR body and comments, diff, Issue, and the shared `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `modules/`. Codex reads only local files; its GitHub access is unreliable.
4. Collects evidence into `.ai/tmp/media/`: images and videos from release tags linked in the PR, and those the PR adds or changes. Videos become frames (one per 5 s, max 24, via ffmpeg). Pasted PR-comment images cannot be collected: put evidence in the repository or a release.
5. Runs `codex exec -m gpt-6-luna -s read-only` with the review prompt, which ends in the block below. Every code review checks file size. If the diff touches web source files outside `mods/` and `skills/` (the extension list is in `review.sh`), the prompt adds two frontend checks: components (reuse, shared layout, props and state, loading/empty/error states, accessibility) and frontend code outside components (duplicate helpers or hooks, hook rules, async races and cleanup, import-time side effects, types). Each run is limited to 15 minutes and gets no input, so a hung run becomes a failed run.
6. Posts Codex's text unchanged as a PR comment, marked so later rounds can count it.
7. Prints `CODEX USAGE: 5h <n>%, week <n>%` and `CODEX WEEK RESETS: <time>` from Codex's newest session log. `WORKFLOW.md` "Codex limit pause" says what to do with them.

`.ai/tmp/` must be in `.gitignore`.

## Plan-only PRs
A draft PR with no file changes is a plan for review: the plan is the PR body. Judge it against the Issue: does it cover every acceptance criterion and stay in scope, name the files to touch and the existing components and helpers to reuse, plan splits for any file it will grow near or past 300 lines, and give a verification command a cheaper model can run? Do not ask for code or tests. ACCEPTED means the plan is approved for implementation.

## Verdict block
```text
REVIEW STATUS: ACCEPTED | NEED CHANGES | DECLINED
ROUND: <n> of 15
SCOPE: <Issue/PR and approved scope reviewed>
FINDINGS: <specific evidence; what was and was not verified>
REQUIRED CHANGES: <numbered, actionable, in-scope corrections, or "None">
```

## Counting and failures
- Only a run that ends in a valid `REVIEW STATUS` block counts toward the cap of 15.
- A run without one (crash, timeout, Codex unable to read an input) does not count and is not posted. The script retries up to 3 times, then exits `30`. Fix the cause if it is on Claude's side and run again; otherwise report the logs in `.ai/tmp/review/` to the owner.
- Never review the work yourself in Codex's place, and never edit its verdict.

Act on the result as `WORKFLOW.md` says under "Review" and "Close-out".
