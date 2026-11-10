# Project entry point

Before acting, read the shared workflow from GitHub:

```bash
gh api repos/luisfpires18/ai-workflow/contents/WORKFLOW.md -H "Accept: application/vnd.github.raw"
gh api repos/luisfpires18/ai-workflow/contents/REVIEW.md -H "Accept: application/vnd.github.raw"
```

Also read each module listed in `.ai/PROJECT.md` (`modules/<name>.md` in luisfpires18/ai-workflow, fetched the same way). Then read `.ai/PROJECT.md` and `.ai/STATE.md`, and retrieve the active Issue/PR.

Rules in this repository override the shared workflow where they differ. If the shared workflow cannot be fetched, say so and stop; do not guess its rules.

## Repository rules
<hard rules specific to this repository, or "None">
