# Owner preferences

Apply in every repository unless its `.ai/PROJECT.md` says otherwise. Project-specific rules (names, test policy) stay in that project.

- **Do the authorized steps; don't ask again.** If the Issue, a start instruction or a Codex ACCEPTED already covers a step, do it. Ask only for decisions the workflow reserves to the owner.
- **Codex ACCEPTED means merge** into the integration branch, even when that deploys a dev site: the owner tests on dev and approves each production release.
- **Keep checks proportionate.** During a task, run only the tests for the area you touched. Full suites and builds run at the end of a milestone unless the project says otherwise.
- **No performance measurement until asked.** No profiling, frame-time tables or memory budgets in early milestones.
- **Never risk the machine.** Avoid heavy operations (clean reimports, full rebuilds) unless the owner asks; they have crashed this PC before.
- **No clutter in the workspace.** Work in branches. Temporary clones outside the workspace (for example in the session scratch folder) are fine; delete them when done. Do not leave extra copies of a repository in `D:\Workspace`.
- **Ponytail is mandatory.** The `ponytail` plugin stays enabled in every repository; presets force it on and no project may turn it off.
- **Taste and Impeccable are mandatory for frontend projects.** The `web` preset forces `taste-skill` and `impeccable` on; any repository with a web or app UI uses both for UI work.
- **Record every install here.** Any plugin, skill, MCP server or tool installed or removed for this workflow is added in the same turn to `SKILLS.md`, `SETUP.md` and, if it affects loading, `presets/`. A new plugin ID then goes to every repository with `scripts/sync-preset.sh` (repositories: runeforge, woo-rts `unity`; woo-arsenal `godot`; woo-3d `unreal`; rpg_woo `rpgmaker`; nextvision, lorevolve, rtub `web`).
- **Plain, short reports.** Lead with the result, then what was and was not verified.
- **Names and lore:** never introduce names that copy another game. Never change existing lore without the owner.
