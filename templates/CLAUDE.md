# Project entry point

Before acting, read the shared workflow from GitHub:

```bash
gh api repos/luisfpires18/ai-workflow/contents/WORKFLOW.md -H "Accept: application/vnd.github.raw"
gh api repos/luisfpires18/ai-workflow/contents/REVIEW.md -H "Accept: application/vnd.github.raw"
gh api repos/luisfpires18/ai-workflow/contents/OWNER.md -H "Accept: application/vnd.github.raw"
```

Then read `.ai/PROJECT.md`, each module it lists (`modules/<name>.md` in luisfpires18/ai-workflow, fetched the same way), and the state file it names (`.ai/STATE.md` by default), and retrieve the active Issue/PR.

Rules in this repository override the shared workflow where they differ. If the shared workflow cannot be fetched, say so and stop; do not guess its rules.

## Skills and plugins
Use only the skills, plugins and MCP servers listed under "Skills" in `.ai/PROJECT.md`, plus the built-in skills and tools the shared workflow itself names (`loop`, and the one-time wake-up for the Codex limit pause). Do not invoke others, even if they are installed and look related. If a task needs one that is not listed, name it and ask the owner. The full inventory, with safety notes, is `SKILLS.md` in luisfpires18/ai-workflow; read it only when choosing or reviewing skills.

## Working from an Issue
Read the acceptance criteria and verification commands first, and don't finish until every box passes. Report a box you could not check as unchecked, with the reason.

## Repository rules
<hard rules specific to this repository, or "None">
