# ai-workflow

Shared workflow for all `luisfpires18` repos: the owner writes Issues, Claude Code implements, Codex reviews read-only (with advisory Gemini plan review), and Claude merges on ACCEPTED. Change a rule here once; every repo reads it next session.

| Path | Purpose |
|---|---|
| `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `modules/` | Shared rules (`modules/` opt-in via `.ai/PROJECT.md`; `blender` + `assets` mandatory for games) |
| `SETUP.md`, `SKILLS.md` | Machine setup and tool inventory |
| `ROADMAP.md`, `CHATGPT-PROJECT.md` | ChatGPT prompts for project roadmaps and workflow brainstorming |
| `scripts/` (orchestration & gates) | `milestone-loop.py`, `issue-lint.py`, `gate.py`, `review.sh`, `review-gemini.sh`, `session.sh`, `roadmap.py` |
| `scripts/` (hooks, setup & voice) | `file-size-hook.py`, `ui-rules-hook.py`, `context-hook.py`, `agent-model-hook.py`, `adopt.sh`, `sync-preset.sh`, `blender.sh`, `jarvis-*.py` |
| `presets/` | Per-engine `.claude/settings.json` |
| `templates/` | Shared Issue/PR/`MILESTONE.md` templates (mirrored to `luisfpires18/.github`) and `adopt.sh` starters ([templates/README.md](templates/README.md)) |
| `skills/` | Vendored skills with no public source (desktop mods: `luisfpires18/ai-toolkits`) |

## Adopt in a repository
```bash
bash scripts/adopt.sh luisfpires18/<repo> <unity|godot|unreal|rpgmaker|web|none>
```
Never overwrites existing files; merges the preset into `.claude/settings.json` (preset `true` entries forced on) and lists skipped files in a draft PR. Game presets add `assets.md`, `licences/assets/README.md`, and `scripts/blender.sh`. Then fill in `.ai/PROJECT.md`, `.ai/STATE.md`, and `CLAUDE.md`, and migrate/delete any legacy `.ai/WORKFLOW.md`.

Requires `gh` (signed in), Codex CLI (`codex login`), and `ffmpeg` on PATH.

## Prompts
| Say | Result |
|---|---|
| `Set up this PC using luisfpires18/ai-workflow SETUP.md.` | Installs and verifies machine setup |
| `Run milestone M<n>.` | Runs every open task Issue in that Milestone unattended |
| `Status of milestone M<n>.` | Done, in review, blocked, next |
| `Start #<issue>.` | Runs one task end to end |
| `Review PR #<pr> with Codex.` | Runs `scripts/review.sh` and acts on verdict |
| `Codex usage?` | `review.sh --usage` (plan usage and weekly reset) |
| `Sync presets to all repos.` | `scripts/sync-preset.sh` per repo, reviewed PR each |
| `Adopt ai-workflow in <repo> with the <preset> preset.` | Runs `scripts/adopt.sh`, then manual fill-in |
| `I installed <plugin/skill/MCP>; record it.` | Updates `SKILLS.md`, `SETUP.md`, and `presets/` |
| `Change the shared rule: <rule>.` | Edits this repo |
