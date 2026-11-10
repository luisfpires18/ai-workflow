# Codex review

Claude runs this after publishing its report on the PR. Codex is the reviewer; Claude never writes or edits the verdict.

## Command
Run from the repository root, in the background (a review takes about a minute):

```bash
mkdir -p .ai/tmp
codex exec -m gpt-6-luna -c model_reasoning_effort="low" -s read-only \
  -o .ai/tmp/codex-review.md "$(cat <<'EOF'
<the prompt below, with <PR> and <ISSUE> filled in>
EOF
)"
gh pr comment <PR> -F .ai/tmp/codex-review.md
```

- `-s read-only`: Codex cannot change files. Its sandbox has no network for `gh`, so it reads GitHub through its own GitHub connector.
- `-o`: the final message is saved as written and posted unchanged, so the PR comment is Codex's own text.
- `.ai/tmp/` must be in `.gitignore`.
- Each repository may raise the effort in `.ai/PROJECT.md` (for example `medium` for risky changes).

## Media
Codex cannot download PR attachments or release assets: its read-only sandbox has no network, and its GitHub connector returns 404 for draft-release files (tested 2026-11-10). It can view local image files. So when the PR has screenshot or video evidence, Claude first:
1. Downloads each image into `.ai/tmp/media/` (for example `gh release download <tag> -p '*.png' -D .ai/tmp/media`).
2. For each video, extracts frames into `.ai/tmp/media/` with the project's ffmpeg (for example one frame per second, plus the first and last frame) and lists their timestamps in `.ai/tmp/media/index.md`.
3. Adds to the prompt: `Evidence media is in .ai/tmp/media/ (index.md lists it). View each image with your image tool and check it against the PR's claims.`

Codex's review then states which files it viewed. Video review is by sampled frames only; it never counts as continuous playback.

## Prompt
```text
You are the independent reviewer for this repository. Read, from GitHub, the shared workflow
luisfpires18/ai-workflow (WORKFLOW.md and REVIEW.md), then this repository's .ai/PROJECT.md and .ai/STATE.md.
Read PR #<PR> (body, all comments, full diff) and Issue #<ISSUE>, including its scope and approval boundaries.

Review the PR against the Issue:
- Correctness of the changed code, including edge cases and failure paths.
- Scope: nothing outside the Issue, nothing required missing.
- Tests: the checks the project requires for a task, and whether the reported results support the claims.
- Earlier review comments on this PR: are their required changes done?
State for each check whether you inspected code, relied on a reported result, or executed something.

End with exactly this block and nothing after it:

REVIEW STATUS: ACCEPTED | NEED CHANGES | DECLINED   (keep exactly one)
ROUND: <n> of 5
SCOPE: <Issue/PR and approved scope reviewed>
FINDINGS: <specific evidence; what was and was not verified>
REQUIRED CHANGES: <numbered, actionable, in-scope corrections, or "None">
```

## Acting on the verdict
Claude reads the `REVIEW STATUS` line from `.ai/tmp/codex-review.md` and follows "Review" and "Close-out" in `WORKFLOW.md`. Count rounds from the earlier `REVIEW STATUS` comments on the PR. Hard cap: 5.

If `codex` is missing, not signed in, or fails, report the exact error on the PR and to the owner. Do not review the work yourself in its place.
