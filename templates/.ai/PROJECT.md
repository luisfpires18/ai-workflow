# Project

Name: <name>
Repository: https://github.com/luisfpires18/<repo> (<private|public>)
Integration branch: `<master|dev>`
Stack: <engine/framework and version>
Roadmap: GitHub Milestones (tasks are Issues in them)
Task prefix: `<e.g. RTS>` (titles: `[RTS-001] <outcome>`)
State file: `.ai/STATE.md`
asset_provider: <meshy|tripo|polyhaven; delete if no 3D assets>
audio_provider: <elevenlabs|lyria or {music, sfx, voice, ambience}; delete if no audio>
image_provider: <openai|gemini|import; delete if no 2D art>
commercial: <true for commercial/Weapons of Order games; false otherwise; default true>
licence_routes: <provider routes from ai-toolkits common/licences.json, e.g. elevenlabs/api/creator, meshy/pro>

## Shared workflow modules
<from luisfpires18/ai-workflow/modules, e.g. media, lorevolve-canon; or "None">

## Skills
Only these (from `SKILLS.md`; unlisted plugins are off in `.claude/settings.json`):
- Core: `ponytail` (mandatory), `caveman`, `context-mode`, `humanizer`, `code-audit`, built-in `loop`. Optional: `tech-debt-audit`.
- Frontend apps: `playwright-cli` (mandatory).
- Games: `blender` MCP and `scripts/blender.sh` (`modules/blender.md`).
- <skill, plugin, or MCP>: <purpose>

## Commands
- Build: `<command>`
- Pre-push gate: `.ai/checks.sh` (run by `scripts/gate.py`)
- Tests for a task: `<filtered test command>`
- Full check: `<command>` (milestone close-out)
- Milestone checks: <extra close-out checks, e.g. save/load regression, dev export; or "None">

## Tool preconditions
<e.g. Unity editor closed before batch tests; or "None">

## Shared code
Read before every task (`WORKFLOW.md` "Reuse before you build").
- UI rules doc: `<path, e.g. docs/design/ui-components.md>` (blocks UI edits until read; delete if none)
- Shared UI components: <e.g. `src/components/ui/`, `packages/ui/src/components/`>
- Feature components: <e.g. `src/components/<feature>/`>
- Screens: <e.g. `src/pages/`>
- Backend shared code: <e.g. `src/<App>.Application/`; or "None">

## Review overrides
<e.g. Codex effort medium for saves; or "None">

## Local rules
<checkout path, do-not-touch folders, platform quirks>

## Documentation index
- <path>: <purpose>
