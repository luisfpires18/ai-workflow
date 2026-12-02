# Roadmap

Turns a brainstorm into GitHub Milestones and task Issues for unattended milestone runs.

## Flow
1. **Brainstorm** in ChatGPT using the prompt below.
2. **Draft:** say `draft`; iterate until accurate.
3. **Approve:** say `approve <owner>/<repo>`. ChatGPT creates via its GitHub connector:
   1. Each GitHub Milestone `M<n>: <title>` (reused if present);
   2. Each task Issue (`[<PREFIX>-<NNN>] <outcome>`, label `agent-ready`, assigned to Milestone, `T<n>` dependencies replaced with real Issue numbers);
   3. Each Milestone's description (milestone block + ordered `## Tasks` + empty `## Run log`). Never create a Milestone Issue.
4. **Check** on GitHub: resolve `Open questions` before starting; ask Claude to fix any missing label or Milestone.
5. **Run** in Claude: `Run milestone M<n>.`

**Fallback (no GitHub connector):** paste the approved draft into Claude in the repo. Claude saves it and runs `python <ai-workflow>/scripts/roadmap.py <file>` (dry run), then `--create` after confirmation.

## Rules
- Template-only Issues (roadmap draft or Task form). No free-form task Issues.
- Single template source: `templates/github/` mirrored to `luisfpires18/.github` (`templates/README.md`).
- One Milestone per task; unscheduled ideas go in `Backlog`.
- Edit planned milestones directly on GitHub; re-running `--create` duplicates Issues.

## Prompt
Paste below the line to start a brainstorm.

---

Help me plan a software roadmap. Claude Code implements each task unattended from the GitHub Issue alone, and Codex reviews it — every task must be self-contained and verifiable.

While brainstorming, ask about anything you would otherwise guess (names, values, libraries, paths, constraints). When I say "draft", output ONE markdown code block with every milestone and task in order using the exact headers below. Create nothing until I say "approve <owner>/<repo>". Then create: (1) each GitHub Milestone `M<n>: <title>` (reuse if existing); (2) each task Issue in order, titled after `TASK T<n>: `, labelled `agent-ready`, in its Milestone, header removed, `T<n>` under `### Dependency` replaced with real Issue numbers; (3) each Milestone description with its block, `## Tasks` (`1. #<issue> <title> (depends on: #<issue> or None)`), and empty `## Run log`. Never create an Issue for a milestone. List created Issues and any label/Milestone failures.

```markdown
=== MILESTONE M1: <milestone outcome>
## Outcome
<1-2 sentences: what is true when done>

## Out of scope for this milestone
- <deferred items>

## Providers and budget
<optional `asset_provider`, `audio_provider`, `image_provider`, and approved budget e.g. `budget: {"approved": "2026-12-01", "credits": 50000}`; or "None">

## Owner checks at milestone end
- [ ] <manual check, or "None">

## Open questions
- <or "None">

=== TASK T1: [<PREFIX>-<NNN>] <short outcome>
### Type
Implementation | Investigation/plan only
### Size
Standard | Large
### Risk
Low | Medium | High
### Dependency
<earlier T ids, e.g. "T1, T2", or "None">
### Goal
### Context
### Current behavior
### Expected behavior
### In scope
- ...
### Out of scope (do NOT touch)
- ...
### Acceptance criteria
- [ ] ...
### Test command
### Expected result
### Decisions already made
### Constraints
### Hints
### Asset provider
### Audio provider
### Image provider
### Budget
### Open questions
```

Rules:
- Title starts with `[<PREFIX>-<NNN>]` (ask project prefix if unknown), counting up across the file.
- Each task follows its milestone. Unique `T<n>` and `M<n>` IDs. Dependencies must appear earlier (no cycles).
- One task, one outcome, one PR (split if >1 day or unrelated areas). Omit Small (1-2 file) changes.
- Size: `Standard` (plan then implement) or `Large` (split into child Issues).
- Acceptance criteria: observable, checkable checkboxes; never "it works". State Current and Expected behavior clearly.
- Keep exact `###` headings in order (matched against `task.yml` by `issue-lint.py`). Fill every heading except Hints (`None` if empty).
- Risk: `High` (saves, networking, security, auth, payments, migrations), `Medium` (shared/hard-to-revert), else `Low`.
- Test command: real commands, one per line, no code fence; write `<command: find in repo>` if unknown (never invent). Use `python .ai/tmp/gate.py`, not `bash .ai/checks.sh`.
- Put undecided items under Open questions with a recommendation; never guess.
