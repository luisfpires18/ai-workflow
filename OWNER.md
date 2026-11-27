# Owner preferences

Apply everywhere unless `.ai/PROJECT.md` overrides.

- **Needed only for:** stuck tasks, a PR Codex has not ACCEPTED at the cap, the owner-only list in `WORKFLOW.md`, and feel or fun checks at milestone end (games).
- **Do authorized steps without asking again.** If the Issue, a start instruction or a Codex ACCEPTED covers a step, do it. Decisions the workflow reserves to the owner go to Codex (`gpt-6.1-terra`, effort `low`, `medium` only for large scope) first, per `WORKFLOW.md` "Codex questions go to Terra". Ask the owner only for production releases, deleting data, branches, releases or evidence, and when Terra cannot settle it.
- **Codex ACCEPTED means merge** into the integration branch, even when that deploys a dev site. The owner tests on dev and approves each production release.
- **Proportionate checks.** When tests run is in `WORKFLOW.md` ("Implement", "Milestone run"). A full suite per task makes five Issues take a day.
- **No performance measurement until asked:** no profiling, frame-time tables or memory budgets in early milestones.
- **Never risk the machine.** No heavy operations (clean reimports, full rebuilds) unless the owner asks; they have crashed this PC.
- **Automated runs are silent.** Tests, batch runs and recorded playthroughs never play sound aloud. Unity: `AudioListener.volume = 0f` when `Application.isBatchMode` (one guard in the audio entry point); other engines: their mute switch. Evidence that needs sound records it silently.
- **Close a blocking engine editor yourself.** Force-close only the editor process that has *this* project open; never other projects' editors. Report process name, PID and project. Unity on Windows:
  `Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -match [regex]::Escape('<project path>') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }`
  Godot and Unreal: same, matching their editor process and project path.
- **No workspace clutter.** Work in branches. Temporary clones go outside the workspace (e.g. the session scratch folder) and are deleted when done. No extra repository copies in `D:\Workspace`.
- **Mandatory plugins stay on** (`presets/README.md`).
- **Record every install.** Any plugin, skill, MCP server or tool installed or removed goes into `SKILLS.md`, `SETUP.md` and, if it affects loading, `presets/` in the same turn. New plugin IDs reach every repository through `scripts/sync-preset.sh`.
- **Plain, short reports.** Result first, then what was and was not verified.
- **Names and lore:** never copy another game's names. Never change existing lore without the owner.
