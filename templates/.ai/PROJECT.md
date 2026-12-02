# Project

Name: <name>
Repository: https://github.com/luisfpires18/<repo> (<private|public>)
Integration branch: `<master|dev>`
Stack: <engine/framework and version>
Roadmap: GitHub Milestones (tasks are Issues in them)
Task prefix: `<e.g. RTS>` (task Issue titles: `[RTS-001] <outcome>`, numbered in order)
State file: `.ai/STATE.md`
asset_provider: <meshy|tripo|polyhaven; or delete the line if the repository has no 3D assets> (a Milestone or an Issue may override it)
audio_provider: <elevenlabs|lyria for every category, or a map {music: <p>, sfx: <p>, voice: <p>, ambience: <p>}; or delete the line if the repository has no audio> (a Milestone or an Issue may override it, per category; `modules/audio.md`)
image_provider: <openai|gemini|import; or delete the line if the repository has no 2D art> (a Milestone or an Issue may override it; `modules/image.md`)
commercial: <true for every Weapons of Order game, also during development; false only for a project never sold> (a missing line counts as true)
licence_routes: <the owner's account route per provider from ai-toolkits `common/licences.json`, e.g. elevenlabs/api/creator, meshy/pro; set by the owner>

## Shared workflow modules
<list from luisfpires18/ai-workflow/modules, e.g. media, lorevolve-canon; or "None">

## Skills
Only these, chosen from `SKILLS.md` in luisfpires18/ai-workflow:
- Core, always on: `ponytail` (mandatory), `caveman`, `context-mode`, `humanizer`, `code-audit`, and the built-in `loop` skill. Optional: `tech-debt-audit`.
- Frontend apps: `playwright-cli` (mandatory): drive the app in a real browser, check UI changes, take screenshots.
- Game repositories: `blender` MCP and `scripts/blender.sh`: 3D work (`modules/blender.md`).
- <skill, plugin or MCP server>: <what it is used for here>

Plugins not listed are disabled for this repository in `.claude/settings.json` (`"enabledPlugins": { "<plugin>@<marketplace>": false }`), so their skills do not load.

## Commands
- Build: `<command>`
- Pre-push gate: `.ai/checks.sh` (run by `scripts/gate.py`)
- Tests for a task: `<filtered test command>`
- Full check: `<command>`, run at milestone close-out
- Milestone checks: <close-out checks beyond the full check, e.g. save/load regression, Windows dev export; or "None">

## Tool preconditions
<e.g. Unity editor closed before batch tests; or "None">

## Shared code
Read before every task (`WORKFLOW.md`, "Reuse before you build").
- UI rules doc: `<path, e.g. docs/design/ui-components.md>` (a hook blocks UI edits until it is read; delete the line if there is none)
- Shared UI components: <path, e.g. `src/components/ui/`, `packages/ui/src/components/`>
- Feature components: <path pattern, e.g. `src/components/<feature>/`>
- Screens: <path, e.g. `src/pages/`>
- Backend shared code: <path, e.g. `src/<App>.Application/`; or "None">

## Review overrides
<e.g. Codex effort medium for changes touching saves; or "None">

## Local rules
<checkout location, folders not to touch, platform quirks>

## Documentation index
- <path>: <what it holds>
