# Project

Name: ai-workflow, the shared infrastructure every luisfpires18 repository reads (not a game)
Repository: https://github.com/luisfpires18/ai-workflow (private)
Integration branch: `main`
Stack: Markdown rules, Bash scripts (`scripts/`), Claude presets (`presets/`), Blender Python toolkit (`toolkit/blender/`, tested with Blender 5.2.3 LTS)
Roadmap: owner-directed changes in chat; no tracker Issue

## Shared workflow modules
- `blender`: for `toolkit/blender/` and `scripts/blender.sh`.

## Skills
- Core, always on: `ponytail` (mandatory), `caveman`, `context-mode`, `humanizer`, `code-audit`, and the built-in `loop` skill. Optional: `tech-debt-audit`.
- `lp-humanizer` (this repository's `.claude/skills/`): every piece of prose, as `CLAUDE.md` requires.
- `blender` MCP and `scripts/blender.sh`: toolkit work (`modules/blender.md`).

## Commands
- Required CI (`.github/workflows/`), all green before review: `check` (every push and PR: shell syntax, ShellCheck, preset JSON, required files, Blender rules) and `blender-toolkit` (toolkit tests on Blender 5.2.3 for Linux, when `toolkit/blender/`, `scripts/blender.sh` or that workflow changes).
- Tests for a task: toolkit changes run `bash scripts/blender.sh toolkit/blender/tests/run.py` (`BLENDER_BIN` as in `SETUP.md`); script changes run `bash -n` and `shellcheck -S error` on `scripts/*.sh`. Documentation-only changes need no tests (`WORKFLOW.md`, "Implement").
- Proof asset: `bash scripts/blender.sh toolkit/blender/examples/hammer.py`.

## Review overrides
- Codex effort `medium` for PRs that change `toolkit/blender/` or `scripts/`; `low` otherwise.
- Toolkit PRs are also reviewed for export behaviour (FBX axes, units, transforms), reproducibility, documentation and test coverage.

## Local rules
- Checkout: `D:\Workspace\ai-workflow`. A merge here reaches every repository at its next session, so keep `WORKFLOW.md`, `REVIEW.md`, `OWNER.md` and `modules/` short and consistent with each other.
- Blender outputs go to `toolkit/blender/out/` (gitignored). Only the example renders in `toolkit/blender/examples/renders/` are committed.

## Documentation index
- `README.md`: map of this repository and the owner's prompts
- `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `modules/`: the shared rules
- `SETUP.md`, `SKILLS.md`: machine setup and tool inventory
- `toolkit/blender/README.md`: the Blender toolkit
