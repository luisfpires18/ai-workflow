# Roadmap

How a roadmap goes from a brainstorm to GitHub Milestones and task Issues that a milestone run can implement unattended.

## Flow
1. **Brainstorm** in ChatGPT. Start the chat by pasting the prompt below.
2. **Draft.** When the roadmap is settled, say `draft`. ChatGPT shows every milestone and task in the format below. Ask for changes until it is right.
3. **Approve.** Say `approve <owner>/<repo>`. ChatGPT creates the Issues on GitHub through its GitHub connector, in this order:
   1. the GitHub Milestone `M<n>: <title>` for each milestone (reused if it already exists);
   2. every task Issue, titled `[<PREFIX>-<NNN>] <outcome>`, labelled `agent-ready`, assigned to its Milestone, with task ids (`T3`) replaced by the real Issue numbers of tasks already created;
   3. the Milestone's description: the milestone block plus a "Tasks" list of the real Issue numbers in run order, and an empty `## Run log` section (the master's memory, see `WORKFLOW.md` "Milestone run"). No milestone Issue.
   It then posts the list of what it created.
4. **Check** the Milestone on GitHub. Answer anything under "Open questions" (edit its description) before the milestone starts. If ChatGPT could not set a Milestone or label, ask Claude to fix it.
5. **Run** it in Claude: `Run milestone M<n>.`

The Milestone gives filtering and a progress bar; its description's Tasks list is the run order. Issues are only for tasks.

**Fallback** when ChatGPT cannot reach GitHub: copy the approved draft into a Claude session in the project and say "create these issues". Claude saves it to a file and runs `python D:/Workspace/ai-workflow/scripts/roadmap.py <file>` (a dry run that checks it), then the same command with `--create`, after you confirm.

## Rules
- ChatGPT or Claude may create Issues, template only. Every new task Issue comes from an approved roadmap draft or the "Task" Issue form. No free-form task Issues.
- Templates have one source: `templates/github/` in this repository. GitHub serves them to every repository from `luisfpires18/.github`, a generated mirror (see `templates/README.md`). No repository keeps its own copy.
- A task belongs to exactly one Milestone. Ideas without a milestone go in one `Backlog` Milestone and are not run.
- Changing a planned milestone: edit its Issues and the Milestone description on GitHub. Approving the same draft twice (or re-running `--create`) duplicates the Issues.

## Prompt
Paste everything below the line at the start of the brainstorm.

---

You are helping me plan a roadmap for a software project. Claude Code will implement each task unattended, from the GitHub Issue alone, and Codex will review it. So every task must be clear enough that a developer who has never seen this chat can implement and verify it.

While we brainstorm, ask me about anything you would otherwise guess: names, values, libraries, file locations, what must not change. When I say "draft", output ONE markdown code block containing every milestone and task in order, using exactly these header lines. Create nothing until I say "approve <owner>/<repo>". Then, with your GitHub connector: create each milestone as a GitHub Milestone named "M<n>: <title>" (reuse one with that name); create every task Issue in file order, titled with the text after "TASK T<n>: ", labelled agent-ready, in its Milestone, with the header line removed and each T id under "### Dependency" replaced by that task's real Issue number; then set each Milestone's description to its milestone block plus a "## Tasks" list of "1. #<issue> <title> (depends on: #<issue> or None)" in run order and an empty "## Run log" heading. Never create an Issue for a milestone. Finally list every Issue you created with its number. If you cannot set a label or Milestone, say which ones.

```markdown
=== MILESTONE M1: <milestone outcome>
## Outcome
<one or two sentences: what is true when the whole milestone is done>

## Out of scope for this milestone
- <what waits for a later milestone>

## Providers and budget
<optional overrides of `asset_provider`, `audio_provider`, `image_provider`, and the owner's approved budget for the milestone, e.g. `budget: {"approved": "2026-12-01", "credits": 50000}`; or "None">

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
<T ids it needs first, e.g. "T1, T2", or "None">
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
- Every task title starts with `[<PREFIX>-<NNN>]`: the project's prefix (ask me if unknown, e.g. RTS) and a number counting up across the file, e.g. `[RTS-001]`.
- Each task block follows its milestone block. Task ids (T1, T2...) are unique across the whole file; milestone ids are M1, M2...
- A dependency must be a task listed earlier in the file. No circular dependencies.
- One task, one outcome, one PR. If it needs more than about a day of focused work or touches unrelated areas, split it.
- Size: Standard (plan first, then implement) or Large (split into child Issues first), as `WORKFLOW.md` "Task size" defines them. A Small change (one or two files, obvious) needs no Issue: leave it out of the roadmap.
- Acceptance criteria are observable and checkable, one box per result. Never "it works".
- Current and expected behavior are stated so the gap can be checked.
- Out of scope names what must not change.
- Decisions already made lists every name, value and choice we agreed here, so the implementer does not re-decide them.
- Use exactly these `###` headings, in this order: they are the field labels of the Task Issue form (`templates/github/ISSUE_TEMPLATE/task.yml`), and `scripts/issue-lint.py` reads them. Every heading except Hints gets content; write "None" where nothing applies.
- Risk is High when the task touches save data, networking, security, auth, payments or migrations; Medium for shared or hard-to-revert code; else Low.
- Test command gives real commands, one per line, with no code fence; Expected result says what each must show. If you do not know the project's commands, write `<command: find in repo>`; the agent takes them from the repository (`.ai/checks.sh`, package scripts, CI config) and cites the file. Never invent one. For the repository's checks, name `python .ai/tmp/gate.py`, not `bash .ai/checks.sh`: the gate runs the integration branch's copy, so a branch cut before a checks change still runs.
- Anything still undecided goes under Open questions with your recommendation. Never fill a gap by guessing.
