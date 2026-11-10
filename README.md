# ai-workflow

One workflow for all of luisfpires18's repositories: the owner plans and writes Issues, Claude Code implements, Codex reviews (read-only), and Claude merges on Codex's ACCEPTED, with a hard cap of 5 reviews per PR.

| File | Holds |
|---|---|
| `WORKFLOW.md` | Roles, authorization, implement, handoff, review, close-out |
| `REVIEW.md` | The exact Codex command, prompt and verdict format |
| `SKILLS.md` | Inventory of Claude plugins, skills and MCP servers, with status and safety notes |
| `modules/` | Optional rules a repository opts into from its `.ai/PROJECT.md` |
| `templates/` | Starting files for a repository |

## Adopt in a repository
1. Copy `templates/CLAUDE.md` and `templates/AGENTS.md` to the repository root. Fill in its hard rules.
2. Copy `templates/.ai/PROJECT.md` and `STATE.md` into `.ai/` and fill them in. List the modules it uses.
3. Add `.ai/tmp/` to `.gitignore`.
4. Delete any old `.ai/WORKFLOW.md`; project-specific rules from it move into `.ai/PROJECT.md`.

## Requirements
- `gh` signed in with access to this repository.
- Codex CLI installed and signed in with ChatGPT (`codex login`), with the GitHub connector enabled.

## Changing a rule
Edit it here, once. Every repository reads the current version at the start of each session.
