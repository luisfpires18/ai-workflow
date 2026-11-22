# ai-workflow

One workflow for all of luisfpires18's repositories: the owner plans and writes Issues, Claude Code implements, Codex reviews (read-only), and Claude merges on Codex's ACCEPTED, with a hard cap of 15 reviews per PR.

| Path | Holds |
|---|---|
| `WORKFLOW.md` | Roles, authorization, implement, handoff, review, close-out |
| `REVIEW.md` | How the Codex review runs, the verdict block, counting and failures |
| `OWNER.md` | The owner's preferences for every project |
| `SETUP.md` | Everything installed on the main PC, where it lives, and the commands to reproduce it on another PC |
| `skills/` | Copies of installed skills that have no public source, for `SETUP.md` |
| `SKILLS.md` | Inventory of Claude plugins, skills and MCP servers, with status and safety notes |
| `scripts/session.sh` | Lets one Claude session hold a repository folder at a time |
| `scripts/file-size-hook.py` | Claude Code hook that blocks an edit taking a code file past 500 lines |
| `scripts/ui-rules-hook.py` | Claude Code hook that blocks UI edits until the session has read the repository's UI rules doc |
| `scripts/review.sh` | Runs one Codex review of a PR and posts it |
| `scripts/sync-preset.sh` | Merges the current preset into a repository's `.claude/settings.json` as a reviewed PR (run after any plugin install) |
| `scripts/adopt.sh` | Adds these files to a repository on a branch and opens a draft PR |
| `presets/` | Per-engine `.claude/settings.json` that turns off other engines' plugins |
| `modules/` | Rules a repository opts into from its `.ai/PROJECT.md`; `blender` is mandatory for games |
| `toolkit/blender/` | Shared Blender Python (geometry, materials, renders, FBX export, validation) that game repositories pin by commit; see its `README.md` |
| `templates/` | `CLAUDE.md`, `.ai/` files and GitHub task Issue and PR templates, and `MILESTONE.md` (a Milestone description) |
| `ROADMAP.md` | Prompt to paste into ChatGPT so a roadmap brainstorm ends in Issues in the template format |

## Adopt in a repository
```bash
bash scripts/adopt.sh luisfpires18/<repo> <unity|godot|unreal|rpgmaker|web|none>
```
It never overwrites existing files, except that it merges the preset into an existing `.claude/settings.json` (every plugin that is on in the preset is forced on; other entries only fill gaps); the draft PR lists what it skipped. Then fill in `.ai/PROJECT.md`, `.ai/STATE.md` and the repository rules in `CLAUDE.md`, and move project rules out of any old `.ai/WORKFLOW.md` before deleting it.

Game presets (Unity, Godot, Unreal and RPG Maker) also include the [asset licence and provenance registry](templates/licences/assets/README.md) under `licences/assets/`. The adoption PR reports any existing registry files it skipped. Existing game repositories can adopt the template through their own reviewed migration.

## Requirements
- `gh` signed in with access to this repository.
- Codex CLI installed and signed in with ChatGPT (`codex login`).
- `ffmpeg` on PATH for video evidence.

## Changing a rule
Edit it here, once. Every repository reads the current version at the start of each session.

## Prompts
| Say | What happens |
|---|---|
| `Set up this PC using luisfpires18/ai-workflow SETUP.md.` | Installs and checks everything on a new PC (`SETUP.md` steps) |
| `Run milestone M<n>.` | Claude works through every open task Issue in that GitHub Milestone unattended |
| `Codex usage?` | Runs `review.sh --usage`: plan usage and the weekly reset time |
| `Status of milestone M<n>.` | Tasks done, in review, blocked, and the next one |
| `Start #<issue>.` | One task through the full flow: branch, implement, test, report, Codex review, merge |
| `Review PR #<pr> with Codex.` | Runs `scripts/review.sh` on that PR and acts on the verdict |
| `Sync presets to all repos.` | Runs `scripts/sync-preset.sh` for every repository: one reviewed PR each |
| `Adopt ai-workflow in <repo> with the <preset> preset.` | Runs `scripts/adopt.sh`, then finishes the migration by hand (CLAUDE.md, PROJECT.md, old WORKFLOW.md) |
| `I installed <plugin/skill/MCP>; record it.` | Updates `SKILLS.md`, `SETUP.md` and the presets |
| `Change the shared rule: <rule>.` | Edits this repository; every project picks it up in its next session |
