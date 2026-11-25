# Codex review

Claude runs this after publishing its report. Codex is the reviewer; Claude never writes or edits the verdict.

## Run
From the repository root, on the PR's pushed head branch:

```bash
mkdir -p .ai/tmp
gh api repos/luisfpires18/ai-workflow/contents/scripts/review.sh -H "Accept: application/vnd.github.raw" > .ai/tmp/review.sh
AI_SESSION=<your session id> [MILESTONE_RUN="<milestone title>"] bash .ai/tmp/review.sh <PR> [ISSUE|none] [effort]   # no Issue: omit it or pass none; the PR body is the scope
bash .ai/tmp/review.sh --usage        # Codex plan usage and the weekly reset time
```

Run it in the background (about a minute, longer with media). Effort defaults to `low`; `.ai/PROJECT.md` "Review overrides" may change it. `.ai/tmp/` must be in `.gitignore`.

Exit codes: `0` ACCEPTED, `10` NEED CHANGES, `11` DECLINED, `20` cap reached, `30` three failed runs, `2` setup error (the message says what to fix).

## What the script does
1. Refuses if another live session holds the folder, if `gh` or `codex` is missing, or if the local branch differs from the PR head on origin.
2. Counts earlier reviews (comments starting `<!-- codex-review -->`); stops at 15.
3. Saves PR body and comments, diff, Issue, `WORKFLOW.md`, `REVIEW.md`, `OWNER.md` and `modules/` to `.ai/tmp/review/`. Codex reads only these local files.
4. **Evidence:** collects images and videos from release tags linked in the PR and files the PR adds or changes into `.ai/tmp/media/` (videos become frames, one per 5 s, max 24). Images pasted into PR comments cannot be collected: put evidence in the repository or a release.
5. Runs `codex exec -m gpt-6-luna -s read-only`, 15 minutes max, no input. Every review checks file size; diffs touching web source outside `mods/` and `skills/` also get the frontend component and code checks.
6. Posts Codex's text unchanged as a PR comment and prints `CODEX USAGE: 5h <n>%, week <n>%` and `CODEX WEEK RESETS: <time>` (see `WORKFLOW.md` "Codex limit pause").

## Plan-only PRs
A draft PR with no file changes is a plan; the PR body is the plan. Judge it against the Issue: covers every acceptance criterion, stays in scope, names the files to touch and the components and helpers to reuse, plans splits for files near or past 300 lines, and gives a verification command a cheaper model can run. Do not ask for code or tests. ACCEPTED approves it for implementation.

## Verdict block
```text
REVIEW STATUS: ACCEPTED | NEED CHANGES | DECLINED
ROUND: <n> of 15
SCOPE: <Issue/PR and approved scope reviewed>
FINDINGS: <specific evidence; what was and was not verified>
REQUIRED CHANGES: <numbered, actionable, in-scope corrections, or "None">
```

## Counting and failures
- Only a run ending in a valid `REVIEW STATUS` block counts toward the cap of 15.
- A run without one (crash, timeout, unreadable input) does not count and is not posted. The script retries up to 3 times, then exits `30`. Fix the cause if it is on Claude's side and rerun; otherwise report the logs in `.ai/tmp/review/` to the owner.
- Never review in Codex's place, and never edit its verdict.

Act on the result as `WORKFLOW.md` "Review" and "Close-out" say.
