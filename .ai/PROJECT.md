# Project

Name: ai-workflow, the shared infrastructure every luisfpires18 repository reads (not a game)
Repository: https://github.com/luisfpires18/ai-workflow (private)
Integration branch: `main`
Stack: Markdown rules, Bash scripts (`scripts/`), Claude presets (`presets/`)
Roadmap: owner-directed changes in chat; no tracker Issue

## Shared workflow modules
- `blender`: for `scripts/blender.sh`. The Blender asset toolkit lives in luisfpires18/ai-toolkits (package `asset`).

## Skills
- Core, always on: `ponytail` (mandatory), `caveman`, `context-mode`, `humanizer`, `code-audit`, and the built-in `loop` skill. Optional: `tech-debt-audit`.
- `lp-humanizer` (this repository's `.claude/skills/`): every piece of prose, as `CLAUDE.md` requires.
- `blender` MCP and `scripts/blender.sh`: Blender script work (`modules/blender.md`).

## Commands
- Required CI (`.github/workflows/`), all green before review: `check` (every push and PR: shell syntax, ShellCheck, preset JSON, required files, Blender rules).
- Pre-push gate: `.ai/checks.sh` (run by `scripts/gate.py`)
- Tests for a task: script changes run `bash -n` and `shellcheck -S error` on `scripts/*.sh`. Documentation-only changes need no tests (`WORKFLOW.md`, "Implement").

## Review overrides
- Codex effort `medium` for PRs that change `scripts/`; `low` otherwise.

## Local rules
- Checkout: `D:\Workspace\ai-workflow`. A merge here reaches every repository at its next session, so keep `WORKFLOW.md`, `REVIEW.md`, `OWNER.md` and `modules/` short and consistent with each other.

## Documentation index
- `README.md`: map of this repository and the owner's prompts
- `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `modules/`: the shared rules
- `SETUP.md`, `SKILLS.md`: machine setup and tool inventory
- luisfpires18/ai-toolkits `asset/README.md`: the Blender asset toolkit (moved out of this repository)
