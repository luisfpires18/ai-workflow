# Reviews

Claude runs this after publishing its report, when `WORKFLOW.md` "Review" requires Codex (docs-only and low-risk work skips it). Cap: 12 Codex reviews per phase, rounds 1–3 `gpt-6-luna` low, 4–9 `gpt-6.1-terra` low, 10–12 `gpt-6.2-sol` medium. The plan review and the code review are separate phases: the count, and the model ladder, restart when the first code commit is pushed. Codex is the reviewer; Claude never writes or edits the verdict. Gemini gives an advisory plan review (below); Codex stays the only acceptance authority.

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
2. Saves PR body and comments, diff, Issue, `WORKFLOW.md`, `REVIEW.md`, `OWNER.md` and `modules/` to `.ai/tmp/review/`. Codex reads only these local files; Gemini gets a filtered copy (see "Gemini plan review").
3. Counts earlier reviews of the current phase (comments starting `<!-- codex-review -->` that carry `<!-- phase: plan -->` or `<!-- phase: code -->`; an empty diff is the plan phase). Stops at the cap (12): exit 20. Older comments without a phase tag count toward neither phase. Round sets model and effort as in the header.
4. **Evidence:** collects images and videos from release tags linked in the PR and files the PR adds or changes into `.ai/tmp/media/` (videos become frames, one per 5 s, max 24). Images pasted into PR comments cannot be collected: evidence goes in a draft release (`modules/media.md`).
5. Runs `codex exec -m <round model> -s read-only` (15 minutes max, no input; see the cap above). On plan reviews (round 1, or `GEMINI_RERUN=1`) it starts one Gemini run in parallel (below). Every review checks file size; diffs touching web source outside `mods/` and `skills/` also get the frontend component and code checks.
6. Posts Codex's text unchanged as a PR comment, then the Gemini comment if there is one. The exit code is Codex's alone. Prints `GEMINI: <status>`, `CODEX USAGE: 5h <n>%, week <n>%` and `CODEX WEEK RESETS: <time>` (see `WORKFLOW.md` "Codex limit pause").

## Plan-only PRs
A draft PR with no file changes is a plan; the PR body is the plan. Judge it against the Issue: covers every acceptance criterion, stays in scope, names the files to touch and the components and helpers to reuse, plans splits for files near or past 300 lines, and gives a verification command a cheaper model can run. A `<command: find in repo>` or `<command: ask owner>` placeholder in the Issue is not an owner question: the plan settles it with a repository command and cites the file (`WORKFLOW.md` "Plan"). Do not ask for code or tests. ACCEPTED approves it for implementation.

## Gemini plan review (advisory)
- **When:** plan phase, round 1, or a rerun with `GEMINI_RERUN=1` when the plan's approach changes (a different design or file set). Fixes for single findings do not trigger a rerun. Never on code reviews. `GEMINI_REVIEW=0` turns it off.
- **How:** `agy` (Antigravity CLI, Google AI Pro subscription; never API billing) in a disposable detached worktree under `.ai/tmp/`, removed after every run. This isolates and detects changes; it does not enforce read-only. Input excludes every earlier reviewer comment and consolidation comment. Timeout `GEMINI_TIMEOUT` (900 s). The helper is `scripts/review-gemini.sh`, which `review.sh` sources (adopting repos: fetched next to `review.sh`).
- **Never blocks:** a missing agy, no sign-in, a timeout, quota, `useG1Credits` true, a command permission denial, a modified worktree or no verdict all mean Codex alone, with no owner message. Never turn on `useG1Credits`, edit agy's `settings.json` permissions or run agy with `--dangerously-skip-permissions` to make it run. Gemini is told to read files only (file-reading tool, listed paths), which needs no permission.
- **Consolidation:** when a Gemini comment exists, a fresh planning subagent (Agent tool `model: "fable"`, else `"opus"`) posts one comment in this format:
  ```text
  <!-- review-consolidation -->
  ## Plan review consolidation, round <n>
  | # | Gemini finding | Same as Codex | Decision | Fix or technical reason |
  GEMINI-BENCHMARK-ENTRY <N>: model <m>; <s> s; usage <u>; findings Codex <a>, Gemini <b>; duplicates <d>; unique verified <v>; rejected <r>; extra Codex rounds from Gemini <x>; prevented defects <evidence or none>
  ```
  Accepted means fixed in the next plan revision. Rejected needs a technical reason; no approval is required. The subagent checks each finding against the repository before deciding.
- **Material change:** an accepted Gemini finding that changes files, behaviour, design, tests or acceptance coverage of a plan Codex already ACCEPTED sends the revised plan back to Codex (`review.sh`, next round). Wording-only fixes do not. Implementation starts only after Codex ACCEPTED on the current revision and, when Gemini ran, after the consolidation comment is posted.
- **Benchmark:** the entry line above is the data point. `<N>` comes from `gh search issues --owner luisfpires18 --include-prs "GEMINI-BENCHMARK-ENTRY in:comments" --json url --limit 100` (PR count plus one). The AIW-062 PR is ignored because its text quotes the token. When `<N>` is 20 or more and luisfpires18/ai-workflow#62 has no comment headed "Gemini plan review benchmark: assessment", the same subagent writes that comment. It holds totals, the unique-verified and duplicate rates, rejected findings, extra rounds, prevented defects, and the quota and time cost, plus a keep, limit or drop recommendation. The owner decides. Gemini is never promoted to acceptance authority.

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
Exit `20` means Codex reached the cap for this phase without ACCEPTED. Claude then runs one final read-only review in a subagent: Agent tool `model: "fable"` at low effort, or `opus` when Fable is unavailable, told to think hard before its verdict. It reads the same `.ai/tmp/review/` files with the same review items and ends with the verdict block, `ROUND: final`. Claude posts that text unchanged as a PR comment headed `## Final Claude review (<model>)`.

The final verdict stands in for Codex's in this phase. ACCEPTED continues as a Codex ACCEPTED would. NEED CHANGES or DECLINED stops the task: report the full review history to the owner (in a milestone run, mark it stuck and move on). The final review runs once per phase and never counts as a Codex round.

Act on the result as `WORKFLOW.md` "Review" and "Close-out" say.
