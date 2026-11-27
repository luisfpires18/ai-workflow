# Codex review

Claude runs this after publishing its report on the PR. Codex is the reviewer; Claude never writes or edits the verdict.

## Run
From the repository root, on the PR's head branch, pushed:

```bash
mkdir -p .ai/tmp
gh api repos/luisfpires18/ai-workflow/contents/scripts/review.sh -H "Accept: application/vnd.github.raw" > .ai/tmp/review.sh
AI_SESSION=<your session id> [MILESTONE_RUN=<tracker>] bash .ai/tmp/review.sh <PR> [ISSUE|none] [effort]   # no Issue: omit it or pass none; the PR body is the scope
bash .ai/tmp/review.sh --usage        # Codex plan usage and the weekly reset time
```

Run it in the background; a review takes about a minute, longer with media. Effort defaults to `low`; a repository may set another in `.ai/PROJECT.md` under "Review overrides".

Exit codes: `0` ACCEPTED, `10` NEED CHANGES, `11` DECLINED, `20` cap reached, `30` three failed runs, `2` setup error (the message says what to fix).

## What the script does
1. Refuses to run if another session holds the folder (`AI_SESSION`, see "One session per folder" in `WORKFLOW.md`). Checks that `gh` and `codex` exist and that the local branch is the PR head, matching origin.
2. Counts earlier Codex reviews on the PR (comments starting with `<!-- codex-review -->`). At 15, it stops: cap reached.
3. Saves the review inputs to `.ai/tmp/review/`: PR body and comments, diff, Issue, and the shared `WORKFLOW.md`, `REVIEW.md`, `OWNER.md` and `modules/`. Codex's GitHub access is unreliable (proxy refusals, connector 404s), so it reads only local files.
4. Collects evidence media into `.ai/tmp/media/`: images and videos from release tags linked in the PR, and those the PR adds or changes in the repository. Each video becomes sampled frames (one every 5 s, at most 24) with ffmpeg. Codex cannot fetch media itself, but it can view local images (tested 2026-11-10). Images pasted into PR comments cannot be collected: put evidence in the repository or a release.
5. Runs `codex exec -m gpt-6.1-sol -s read-only` (Sol Light, effort `low` unless the run says otherwise) with the review prompt, which ends in the block below. Each run is limited to 15 minutes and gets no input, so a hung run becomes a failed run.
6. Posts Codex's text unchanged as a PR comment, marked so later rounds can count it.
7. Prints `CODEX USAGE: 5h <n>%, week <n>%` and `CODEX WEEK RESETS: <time>` from Codex's newest session log; milestone runs pause at 97% of the weekly limit until the reset.

`.ai/tmp/` must be in `.gitignore`.

## Plan-only PRs
A draft PR with no file changes is a plan for review: the plan is the PR body. Judge it against the Issue: does it cover every acceptance criterion and stay in scope, name the files to touch and the existing helpers to reuse, and give a verification command a cheaper model can run? Do not ask for code or tests. ACCEPTED means the plan is approved for implementation.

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
