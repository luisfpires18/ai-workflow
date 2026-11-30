# ai-workflow

One workflow for all luisfpires18 repositories: the owner writes Issues, Claude Code implements, Codex reviews read-only (with an advisory Gemini plan review), and Claude merges on ACCEPTED (review cap: 12 rounds per phase, plan then code, then one final Claude review). Change a rule here once; every repository reads the current version at its next session.

| Path | Holds |
|---|---|
| `WORKFLOW.md`, `REVIEW.md`, `OWNER.md`, `modules/` | The shared rules (modules are opt-in per `.ai/PROJECT.md`; `blender` and `assets` are mandatory for games) |
| `SETUP.md`, `SKILLS.md` | Machine setup and the tool inventory |
| `ROADMAP.md` | ChatGPT prompt that turns a brainstorm into Milestones and task Issues |
| `scripts/` (milestone loop) | `milestone-loop.py` (runs a Milestone's tasks, one `claude -p` session at a time, with a Run log in the Milestone description), `issue-lint.py` (task template check and intake model), `gate.py` (runs the integration branch's `.ai/checks.sh`, blocks protected-path edits) |
| `scripts/` | `review.sh` (Codex review; Gemini plan review), `session.sh` (folder lock), `adopt.sh`, `sync-preset.sh`, `roadmap.py`, `blender.sh`, and the file-size, UI-rules and context-cap hooks |
| `presets/` | Per-engine `.claude/settings.json` |
| `templates/` | Shared Issue form, PR template and `MILESTONE.md` (single source, served by GitHub from `luisfpires18/.github`; repositories keep no copy), plus starter files `adopt.sh` copies once. See [templates/README.md](templates/README.md). |
| `skills/` | Copies of skills with no public source (desktop app mods: luisfpires18/ai-toolkits) |

## Adopt in a repository
```bash
bash scripts/adopt.sh luisfpires18/<repo> <unity|godot|unreal|rpgmaker|web|none>
```
It never overwrites files. It merges the preset into an existing `.claude/settings.json` (plugins on in the preset are forced on) and lists what it skipped in the draft PR. Game presets also add the [asset licence registry](templates/licences/assets/README.md). Then fill in `.ai/PROJECT.md`, `.ai/STATE.md` and `CLAUDE.md`, and move rules out of any old `.ai/WORKFLOW.md` before deleting it.

Requires `gh` (signed in), Codex CLI (`codex login`) and `ffmpeg` on PATH.

## Prompts
| Say | What happens |
|---|---|
| `Set up this PC using luisfpires18/ai-workflow SETUP.md.` | Installs and checks everything |
| `Run milestone M<n>.` | Works through every open task Issue in that Milestone unattended |
| `Status of milestone M<n>.` | Done, in review, blocked, next |
| `Start #<issue>.` | One task through the full flow |
| `Review PR #<pr> with Codex.` | Runs `scripts/review.sh` and acts on the verdict |
| `Codex usage?` | `review.sh --usage`: plan usage and weekly reset |
| `Sync presets to all repos.` | `scripts/sync-preset.sh` per repository, one reviewed PR each |
| `Adopt ai-workflow in <repo> with the <preset> preset.` | `scripts/adopt.sh`, then the manual migration |
| `I installed <plugin/skill/MCP>; record it.` | Updates `SKILLS.md`, `SETUP.md` and the presets |
| `Change the shared rule: <rule>.` | Edits this repository |
