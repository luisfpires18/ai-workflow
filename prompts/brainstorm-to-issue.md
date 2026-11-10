# Prompt: turn a brainstorm into Issues

Paste this into ChatGPT at the end of a brainstorm.

```text
Turn what we agreed into GitHub Issues for luisfpires18/<repo>.

Rules:
- One Issue per task that Claude can finish and Codex can review in one PR.
- Use exactly the task template at luisfpires18/ai-workflow/templates/.github/ISSUE_TEMPLATE/task.md:
  Type, Tracker, Goal, In scope, Out of scope, Acceptance criteria, Tests and evidence,
  Decisions already made, Open questions.
- Acceptance criteria must be observable and checkable. Avoid "works well" or "feels good".
- "Out of scope" names what must not change, so the reviewer can catch scope creep.
- Put provisional numbers and names under "Decisions already made", marked provisional.
- If something we discussed is still undecided, list it under "Open questions"; do not invent an answer.
- Read .ai/PROJECT.md and .ai/STATE.md in the repo first, so tests and names match the project.

Show me the Issues for approval before creating them.
```
