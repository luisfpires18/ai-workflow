# Roadmap

How a roadmap goes from a brainstorm to Issues that a milestone run can implement unattended.

## Flow
1. **Brainstorm** in ChatGPT (or any chat model). Start the chat by pasting the prompt below.
2. **Export.** When the roadmap is settled, say "the issues". Save the reply as `roadmap.md` anywhere outside the repository (it is input, not a project file).
3. **Dry run** from the project's repository root:
   ```bash
   python D:/Workspace/ai-workflow/scripts/roadmap.py roadmap.md
   ```
   It checks the file (every task under a milestone, unique ids, each dependency listed before the task that needs it) and prints what it would create. Fix the file and run again until it is clean.
4. **Create:**
   ```bash
   python D:/Workspace/ai-workflow/scripts/roadmap.py roadmap.md --create
   ```
   Per milestone it creates a GitHub Milestone `M<n>: <title>` (reused if it already exists), a tracker Issue labelled `milestone`, and one Issue per task labelled `agent-ready`, all assigned to that Milestone. Task ids (`T3`) become real Issue numbers in each Dependency line and in the tracker's task list.
5. **Review** the tracker on GitHub. Anything under "Open questions" gets answered on the Issue before the milestone starts.
6. **Run** it: `Run milestone #<tracker>.`

The native Milestone gives filtering and a progress bar. The tracker Issue is what a milestone run reads: its checklist is the task order.

## Rules
- Every new task Issue comes from a roadmap file or the "Task" Issue template. No free-form task Issues.
- A task belongs to exactly one Milestone. Ideas without a milestone go in one `Backlog` Milestone and are not run.
- Changing a planned milestone: edit its Issues and tracker on GitHub, not the old `roadmap.md`. Re-running `--create` on the same file duplicates the Issues.

## Prompt
Paste everything below the line at the start of the brainstorm.

---

You are helping me plan a roadmap for a software project. Claude Code will implement each task unattended, from the GitHub Issue alone, and Codex will review it. So every task must be clear enough that a developer who has never seen this chat can implement and verify it.

While we brainstorm, ask me about anything you would otherwise guess: names, values, libraries, file locations, what must not change. When I say "the issues", output ONE markdown code block containing every milestone and task in order, using exactly these header lines (they are parsed by a script):

```markdown
=== MILESTONE M1: <milestone outcome>
## Outcome
<one or two sentences: what is true when the whole milestone is done>

## Out of scope for this milestone
- <what waits for a later milestone>

## Owner checks at milestone end
- [ ] <manual check, or "None">

## Open questions
- <or "None">

=== TASK T1: [<PROJECT>-<NNN>] <short outcome>
**Type:** Implementation | Investigation/plan only
**Size:** Trivial | Normal | Large
**Tracker:** M1
**Dependency:** <T ids it needs first, e.g. "T1, T2", or "None">
**Expected PRs:** Exactly one PR for this issue.

## Goal
## Context
## Current behavior
## Expected behavior
## Scope
**In scope:**
**Out of scope (do NOT touch):**
## Acceptance criteria
- [ ] ...
## Decisions already made
## Constraints
## Hints (optional)
## Verification
## Open questions
```

Rules:
- Each task block follows its milestone block. Task ids (T1, T2...) are unique across the whole file; milestone ids are M1, M2...
- A dependency must be a task listed earlier in the file. No circular dependencies.
- One task, one outcome, one PR. If it needs more than about a day of focused work or touches unrelated areas, split it.
- Size: Trivial is one file with an obvious change. Large means it should be split; use it only when it cannot be.
- Acceptance criteria are observable and checkable, one box per result. Never "it works".
- Current and expected behavior are stated so the gap can be checked.
- Out of scope names what must not change.
- Decisions already made lists every name, value and choice we agreed here, so the implementer does not re-decide them.
- Verification gives real commands with their expected result. If you do not know the project's commands, write `<command: ask owner>` instead of inventing one.
- Anything still undecided goes under Open questions with your recommendation. Never fill a gap by guessing.
