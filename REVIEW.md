# Codex review

Claude runs this after publishing its report, when `WORKFLOW.md` "Review" requires Codex (docs-only and low-risk work skips it). Cap: 12 Codex reviews per phase, rounds 1–3 `gpt-6-luna` low, 4–9 `gpt-6.1-terra` low, 10–12 `gpt-6.2-sol` medium. The plan review and the code review are separate phases: the count, and the model ladder, restart when the first code commit is pushed. Codex is the reviewer; Claude never writes or edits the verdict.

## Run
From the repository root, on the PR's pushed head branch:

```bash
mkdir -p .ai/tmp
gh api repos/luisfpires18/ai-workflow/contents/scripts/review.sh -H "Accept: application/vnd.github.raw" > .ai/tmp/review.sh
AI_SESSION=<your session id> [MILESTONE_RUN="<milestone title>"] bash .ai/tmp/review.sh <PR> [ISSUE|none] [effort]   # no Issue: omit it or pass none; the PR body is the scope
bash .ai/tmp/review.sh --usage        # Codex plan usage and the weekly reset time
```

Run it in the background (about a minute, longer with media). Effort defaults to `low`; `.ai/PROJECT.md` "Review overrides" may change it. `.ai/tmp/` must be in `.gitignore`.

Exit codes: `0` ACCEPTED, `10` NEED CHANGES, `11` DECLINED, `20` cap reached for this phase (12 reviews; see "At the cap"), `30` three failed runs, `2` setup error (the message says what to fix).

## What the script does
1. Refuses if another live session holds the folder, if `gh` or `codex` is missing, or if the local branch differs from the PR head on origin.
2. Saves PR body and comments, diff, Issue, `WORKFLOW.md`, `REVIEW.md`, `OWNER.md` and `modules/` to `.ai/tmp/review/`. Codex reads only these local files.
3. Counts earlier reviews of the current phase (comments starting `<!-- codex-review -->` that carry `<!-- phase: plan -->` or `<!-- phase: code -->`; an empty diff is the plan phase). Stops at the cap (12): exit 20. Older comments without a phase tag count toward neither phase. Round sets model and effort as in the header.
4. **Evidence:** collects images and videos from release tags linked in the PR and files the PR adds or changes into `.ai/tmp/media/` (videos become frames, one per 5 s, max 24). Images pasted into PR comments cannot be collected: evidence goes in a draft release (`modules/media.md`).
5. Runs `codex exec -m <round model> -s read-only` (see the cap above), 15 minutes max, no input. Every review checks file size; diffs touching web source outside `mods/` and `skills/` also get the frontend component and code checks.
6. Posts Codex's text unchanged as a PR comment and prints `CODEX USAGE: 5h <n>%, week <n>%` and `CODEX WEEK RESETS: <time>` (see `WORKFLOW.md` "Codex limit pause").

## Plan-only PRs
A draft PR with no file changes is a plan; the PR body is the plan. Judge it against the Issue: covers every acceptance criterion, stays in scope, names the files to touch and the components and helpers to reuse, plans splits for files near or past 300 lines, and gives a verification command a cheaper model can run. A `<command: find in repo>` or `<command: ask owner>` placeholder in the Issue is not an owner question: the plan settles it with a repository command and cites the file (`WORKFLOW.md` "Plan"). Do not ask for code or tests. ACCEPTED approves it for implementation.

## Verdict block
```text
REVIEW STATUS: ACCEPTED | NEED CHANGES | DECLINED
ROUND: <n> of <cap>
SCOPE: <Issue/PR and approved scope reviewed>
FINDINGS: <specific evidence; what was and was not verified>
REQUIRED CHANGES: <numbered, actionable, in-scope corrections, or "None">
```

## Counting and failures
- Only a run ending in a valid `REVIEW STATUS` block counts toward the cap.
- A run without one (crash, timeout, unreadable input) does not count and is not posted. The script retries up to 3 times, then exits `30`. Fix the cause if it is on Claude's side and rerun; otherwise report the logs in `.ai/tmp/review/` to the owner.
- The same finding (same issue at the same location) still unresolved after 2 consecutive rounds: stop and escalate to the owner.
- Codex unavailable (limit, outage, failed runs): retry, then pause per `WORKFLOW.md` "Codex limit pause". Never skip a required review.
- Never review in Codex's place, except the final review at the cap, and never edit Codex's verdict.

## At the cap
Exit `20` means Codex reached the cap for this phase without ACCEPTED. Claude then runs one final read-only review in a subagent: model `fable` at low effort, or `opus` when Fable is unavailable, told to think hard before its verdict. It reads the same `.ai/tmp/review/` files with the same review items and ends with the verdict block, `ROUND: final`. Claude posts that text unchanged as a PR comment headed `## Final Claude review (<model>)`.

The final verdict stands in for Codex's in this phase. ACCEPTED continues as a Codex ACCEPTED would. NEED CHANGES or DECLINED stops the task: report the full review history to the owner (in a milestone run, mark it stuck and move on). The final review runs once per phase and never counts as a Codex round.

Act on the result as `WORKFLOW.md` "Review" and "Close-out" say.
