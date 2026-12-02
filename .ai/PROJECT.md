# Project

Name: ai-workflow (shared workflow rules, scripts, hooks, presets, and templates for all `luisfpires18` repos)
Repository: https://github.com/luisfpires18/ai-workflow (private)
Integration branch: `master`
Stack: Markdown rules, Bash scripts (`scripts/*.sh`), Python scripts (`scripts/*.py`), Claude presets (`presets/`), GitHub templates (`templates/`)
Roadmap: GitHub Milestones for multi-task work; small owner-directed changes in chat
Task prefix: `AIW` (titles: `[AIW-NNN] <outcome>`)

## Shared workflow modules
- `blender`: for `scripts/blender.sh` (toolkit lives in `luisfpires18/ai-toolkits`, package `asset`).

## Skills
- Core: `ponytail` (mandatory), `caveman`, `context-mode`, `humanizer`, `code-audit`, built-in `loop`. Optional: `tech-debt-audit`.
- `lp-humanizer` (`.claude/skills/lp-humanizer/SKILL.md`): all user prose and in-app text (`CLAUDE.md`).
- `blender` MCP and `scripts/blender.sh`: Blender script work (`modules/blender.md`).

## Commands
- Required CI (`.github/workflows/check.yml`): Python self-tests, YAML check, `adopt.sh` check, `bash -n`, ShellCheck, preset JSON, required files, review prompt check.
- Pre-push gate: `.ai/checks.sh` (run by `scripts/gate.py`).
- Tests for a task: run affected `scripts/*_test.py` / `--test` checks, plus `bash -n` and `shellcheck -S error` for `scripts/*.sh`. Docs-only changes need no tests (`WORKFLOW.md`).

## Review overrides
- Codex effort `medium` for PRs changing `scripts/`; `low` otherwise.

## Local rules
- Merges here reach every repo at its next session: keep `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, and `modules/` short, token-lean, and consistent.

## Documentation index
- `README.md`: repo map and owner prompts
- `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `modules/`: shared rules
- `SETUP.md`, `SKILLS.md`, `presets/README.md`: machine setup, tool inventory, presets
- `ROADMAP.md`, `CHATGPT-PROJECT.md`, `templates/README.md`: ChatGPT prompts and templates
- `luisfpires18/ai-toolkits` (`asset/README.md`): external asset/audio/image toolkits
