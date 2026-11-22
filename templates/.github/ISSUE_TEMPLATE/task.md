---
name: Task
about: One approved task for Claude to implement and Codex to review
title: "[<PREFIX>-<NNN>] <short outcome>"
labels: agent-ready
---

**Type:** Implementation | Investigation/plan only
**Size:** Standard (plan first, then implement) | Large (split it into child Issues first). A Small change (one or two files, obvious) needs no Issue at all: see "Task size" in `WORKFLOW.md`.
**Milestone:** <M<n>: title; also set it in the Issue's Milestone field; or "None">
**Dependency:** #<issue this one needs first, or "None">
**Expected PRs:** Exactly one PR for this issue, into the integration branch named in `.ai/PROJECT.md`. Split only when one diff would be too large to review, and say on this issue how and why. Never bundle another issue's work.

## Goal
<one or two sentences: what is true when this is done>

## Context
<why this task exists, the files and docs to follow, what a merge deploys, related issues>

## Current behavior
<what happens today, stated so the gap is checkable>

## Expected behavior
<what happens instead, stated so the gap is checkable>

## Scope
**In scope:**
- <file, folder or behavior this task may change>

**Out of scope (do NOT touch):**
- <what must not change>

## Acceptance criteria
- [ ] <observable, checkable result; one box per result, no box that only says "it works">
- [ ] Tests added or updated for the touched behavior, asserting observable output (or "No tests: docs only").

## Decisions already made
- <names, values, libraries, references fixed during planning; or "None">

## Constraints
- <existing behavior to preserve; no unsolicited refactor>
- Do not claim CI passed locally: run the targeted checks locally, full suites in CI.

## Hints (optional)
- <where to look first: files, existing helpers to reuse, similar past PRs>

## Verification
Every command actually runs in this repository from its root, with its expected result stated. A command nobody has run is not verification.

```bash
<command>
```

<what each command should show, and evidence to attach (screenshots, video scenarios), or "None">

## Open questions
- <or "None". A new architectural choice is recorded here with a recommendation, not guessed.>
