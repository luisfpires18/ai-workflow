# ai-workflow

Shared workflow for all `luisfpires18` repos: the owner writes Issues, Claude Code (`sonnet` master, `fable` > `opus` planning, `sonnet`/`opus` implementation, `haiku` mechanical & external CLI supervision) drives delivery, Gemini (`agy`, read-only `--mode plan`) runs optional pre-plan investigation and advisory round-1 plan review, Codex reviews read-only (sole acceptance authority) and handles eligible low-risk/docs overflow work at >=85% Claude weekly usage, and Claude merges on ACCEPTED. Production asset/audio/image/media pipelines live separately in `luisfpires18/ai-toolkit`. Change a rule here once; every repo reads it next session.

| Path | Purpose |
|---|---|
| `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `modules/` | Shared rules (`modules/` opt-in via `.ai/PROJECT.md`; `blender` + `assets` mandatory for games) |
| `SETUP.md`, `SKILLS.md` | Machine setup and tool inventory |
| `ROADMAP.md`, `CHATGPT-PROJECT.md` | ChatGPT prompts for project roadmaps and workflow brainstorming |
| `scripts/` (orchestration & gates) | `milestone-loop.py`, `issue-lint.py`, `gate.py`, `review.sh`, `review-gemini.sh`, `review-fallback.sh`, `investigate-gemini.sh`, `delegate-codex.sh`, `session.sh`, `roadmap.py` |
| `scripts/` (hooks, setup & voice) | `file-size-hook.py`, `ui-rules-hook.py`, `context-hook.py`, `agent-model-hook.py`, `adopt.sh`, `sync-preset.sh`, `blender.sh`, `jarvis-*.py` |
| `presets/` | Per-engine `.claude/settings.json` + `.mcp.json`, `base/`, and composable `overlays/` ([presets/README.md](presets/README.md)) |
| `templates/` | Shared Issue/PR/`MILESTONE.md` templates (mirrored to `luisfpires18/.github`) and `adopt.sh` starters ([templates/README.md](templates/README.md)) |
| `skills/` | Vendored skills, packed per preset by `scripts/build_skill_packs.py` (sources: `SKILLS.md`; desktop mods: `luisfpires18/ai-toolkit`) |

## Adopt in a repository
```bash
bash scripts/adopt.sh luisfpires18/<repo> <unity|godot|unreal|rpgmaker|web|none>
```
Never overwrites existing files; merges the preset into `.claude/settings.json` (preset `true` entries forced on) and lists skipped files in a draft PR. Game presets add `assets.md`, `licences/assets/README.md`, and `scripts/blender.sh`. Then fill in `.ai/PROJECT.md`, `.ai/STATE.md`, and `CLAUDE.md`.

Requires `gh` (signed in), Codex CLI (`codex login`), and `ffmpeg` on PATH.

## Prompts
| Say | Result |
|---|---|
| `Set up this PC using luisfpires18/ai-workflow SETUP.md.` | Installs and verifies machine setup |
| `Run milestone M<n>.` | Runs every open task Issue in that Milestone in order. Default: the interactive steps in `WORKFLOW.md`. Opt-in: `scripts/milestone-loop.py`, one fresh CLI session per Issue, only with the owner's `--accept-unverified-boundary` (the owner-only boundary is not verified) |
| `Status of milestone M<n>.` | Done, in review, blocked, next |
| `Start #<issue>.` | Runs one task end to end |
| `Review PR #<pr> with Codex.` | Runs `scripts/review.sh` and acts on verdict |
| `Codex usage?` | `review.sh --usage` (plan usage and weekly reset) |
| `Enable/disable Claude overflow delegation.` | Toggles `.ai/tmp/claude-overflow` or `AI_CLAUDE_OVERFLOW=1`/`0` for eligible low-risk Codex delegation (`WORKFLOW.md`) |
| `Sync presets to all repos.` | `scripts/sync-preset.sh` per repo, reviewed PR each |
| `Adopt ai-workflow in <repo> with the <preset> preset.` | Runs `scripts/adopt.sh`, then manual fill-in |
| `I installed <plugin/skill/MCP>; record it.` | Updates `SKILLS.md`, `SETUP.md`, and `presets/` |
| `Change the shared rule: <rule>.` | Edits this repo |
