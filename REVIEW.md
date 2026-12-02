# Reviews

Run after publishing your report when `WORKFLOW.md` "Review" requires an independent review. Primary reviewer is Codex; if Codex is unavailable, unsubscribed, `>=97%` weekly, or fails all attempts, `scripts/review.sh` + `scripts/review-fallback.sh` automatically follow **`Codex -> Gemini -> Claude`** (below). Under normal Codex availability, Fable never substitutes for mandatory Codex code review when Codex implemented an overflow task. Gemini runs read-only advisory plan reviews, pre-plan investigation (`scripts/investigate-gemini.sh`), and Backup 1 fallback reviews; headless `agy` editing stays disabled (`#87` NO-GO).

- **Cap:** 12 reviews per phase (`plan` and `code` count separately; counter counts `<!-- codex-review -->`, `<!-- fallback-review: gemini -->`, and `<!-- fallback-review: claude -->`; counter and model ladder restart at first code push).
- **Ladder (preserved):** rounds 1-3 `gpt-6-luna` low; 4-9 `gpt-6.1-terra` low; 10-12 `gpt-6.2-sol` medium; after round 12 (`exit 20`), one final read-only Claude review (`fable`, else `opus`).

## Run
From repo root on the PR's pushed head branch (`.ai/tmp/` must be gitignored):
```bash
mkdir -p .ai/tmp
gh api repos/luisfpires18/ai-workflow/contents/scripts/review.sh -H "Accept: application/vnd.github.raw" > .ai/tmp/review.sh
AI_SESSION=<id> [MILESTONE_RUN="<title>"] bash .ai/tmp/review.sh <PR> [ISSUE|none] [effort]
bash .ai/tmp/review.sh --usage
```
Run in background (~1 min, longer with media). Effort defaults to the ladder (`.ai/PROJECT.md` "Review overrides" may raise it).

**Exit codes:** `0` ACCEPTED, `10` NEED CHANGES, `11` DECLINED, `20` cap reached, `30` 3 failed runs, `2` setup error.

## Script contract
- Verifies folder lock, `gh`/`codex`, and local branch == `origin/<head>`.
- Stages PR, diff, Issue, shared rules, and listed modules under `.ai/tmp/review/` (reviewers read local files only).
- Collects media from linked draft releases (`modules/media.md`) and PR-added files into `.ai/tmp/media/` (videos sampled at 1 frame/5 s, max 24). Pasted PR-comment images are not collected.
- Runs `codex exec -s read-only` (15 min timeout); on plan round 1 (or `GEMINI_RERUN=1`) runs Gemini in parallel. Checks file size on all code diffs, plus UI component/reuse checks on web source diffs outside `mods/` and `skills/`.
- Posts Codex verdict unchanged (with `<!-- codex-review -->` and `<!-- phase: plan|code -->`), then advisory Gemini comment if any. Prints `GEMINI: <status>`, `CODEX USAGE`, and `CODEX WEEK RESETS`.

## Plan-only PRs
Empty diff = plan phase; PR body is the plan. Judge against the Issue: acceptance criteria coverage, scope, files to touch, reused components/helpers, splits for files >=300 lines, and runnable verification commands (`<command: ...>` resolved from repo with source cited). Do not ask for code or tests. ACCEPTED approves implementation.

## Gemini plan review (advisory)
- **When:** plan round 1, or `GEMINI_RERUN=1` if plan approach changes (design or file set; single-finding fixes don't rerun). Never on code. `GEMINI_REVIEW=0` disables.
- **How:** `scripts/review-gemini.sh` runs `agy` (Google AI Pro subscription) in a detached worktree under `.ai/tmp/` (removed after run), excluding prior reviewer/consolidation comments. Timeout: `GEMINI_TIMEOUT` (900 s).
- **Never blocks:** missing `agy`, unauthenticated, timeout, quota, `useG1Credits: true`, permission denial, modified worktree, or no verdict all skip silently (Codex alone). Never enable `useG1Credits`, edit `agy` permissions, or pass `--dangerously-skip-permissions`.
- **Consolidation:** when a Gemini comment exists, a fresh planning subagent (`fable`, else `opus`) verifies each finding against the repo and posts one comment:
  ```text
  <!-- review-consolidation -->
  ## Plan review consolidation, round <n>
  | # | Gemini finding | Same as Codex | Decision | Fix or technical reason |
  GEMINI-BENCHMARK-ENTRY <N>: model <m>; <s> s; usage <u>; findings Codex <a>, Gemini <b>; duplicates <d>; unique verified <v>; rejected <r>; extra Codex rounds from Gemini <x>; prevented defects <evidence or none>
  ```
  Accepted = fixed in next revision; rejected = technical reason (no owner approval needed).
- **Material change:** an accepted Gemini finding changing files, behavior, design, tests, or acceptance coverage on an already-ACCEPTED plan requires another Codex round (wording-only fixes don't). Implementation waits for Codex ACCEPTED on the current revision and consolidation posted.
- **Benchmark:** `<N>` = 1 + PR count from `gh search issues --owner luisfpires18 --include-prs "GEMINI-BENCHMARK-ENTRY in:comments" --json url --limit 100` (exclude AIW-062 PR). At `<N> >= 20`, if `luisfpires18/ai-workflow#62` lacks `Gemini plan review benchmark: assessment`, the same subagent posts totals (unique-verified/duplicate rates, rejected, extra rounds, prevented defects, quota/time cost) and a keep/limit/drop recommendation for the owner.

## Verdict block
```text
REVIEW STATUS: ACCEPTED | NEED CHANGES | DECLINED
ROUND: <n> of <cap>
SCOPE: <Issue/PR and approved scope reviewed>
FINDINGS: <specific evidence; verified vs not verified>
REQUIRED CHANGES: <numbered, actionable, in-scope corrections, or "None">
```

## Counting and failures
- Only runs with a valid verdict block count toward the cap.
- Failed runs (crash, timeout, invalid output) do not count and are not posted. Script retries 3 times, then exits `30`; fix Claude-side causes and rerun, else report `.ai/tmp/review/` logs to owner.
- Same finding (same issue + location) unresolved after 2 consecutive rounds -> stop and escalate to owner.
- **Provider fallback chain (`scripts/review-fallback.sh`, `Codex -> Gemini -> Claude`):**
  1. **Primary — Codex:** runs whenever `codex` is installed and weekly usage is `<97%` (with future `resets_at`).
  2. **Backup 1 — Gemini (`agy --mode plan`):** takes over as acting reviewer for both plan and code phases (`<!-- fallback-review: gemini -->`) when Codex is missing, `>=97%` weekly, or fails all 3 attempts. Runs read-only in a detached worktree (`useG1Credits` false, `agy usage` `>=1%`), skips duplicate advisory Gemini comments, and exits `0`/`10`/`11`.
  3. **Backup 2 — Claude (`fable`, fallback `opus`):** runs read-only (`--permission-mode plan --tools Read,Glob,Grep`) over `.ai/tmp/review/` (`<!-- fallback-review: claude -->`) only when both Codex and Gemini are unavailable or fail. **Merge rule:** Low/Medium risk may merge on `ACCEPTED`; **High-risk tasks (auth, payments, saves, networking, security, migrations) must pause for owner approval.**
  - Exits `30` only if all three providers fail (or `REVIEW_FALLBACK=0` disables fallback). Never skip a required review.

## At the cap (exit 20)
Run one final read-only subagent review (`fable` low effort, else `opus` thinking hard) over `.ai/tmp/review/` using the same criteria, ending with the verdict block (`ROUND: final`). Post unchanged as `## Final Claude review (<model>)`.
- Stands in for Codex in this phase (once per phase; doesn't count as a Codex round).
- ACCEPTED continues normally; NEED CHANGES/DECLINED stops the task and reports history to owner (milestone run: mark stuck, move on).
