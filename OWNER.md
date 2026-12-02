# Owner preferences

Apply everywhere unless `.ai/PROJECT.md` overrides.

- **Owner needed only for:** stuck tasks, a PR not ACCEPTED at the cap, explicit owner-only actions (`WORKFLOW.md`), and feel/fun checks at milestone end (games).
- **Act on existing authorization:** if the Issue, start instruction, or Codex ACCEPTED covers a step, do it without re-asking. Route open decisions to Codex Terra first (`WORKFLOW.md` "Ask Terra"); ask the owner only for production releases, deleting data/branches/releases/evidence, or when Terra cannot settle.
- **ACCEPTED means merge** into the integration branch, even if it deploys dev. Owner tests dev and approves production releases.
- **Proportionate checks:** filtered tests per task; full suite at milestone run (`WORKFLOW.md`).
- **No unsolicited perf work:** no profiling, frame-time tables, or memory budgets in early milestones unless asked.
- **Protect the machine:** no clean reimports or full rebuilds unless asked (they crash this PC).
- **Silent automated runs:** tests, batch runs, and recordings never play audio aloud. Unity: `AudioListener.volume = 0f` when `Application.isBatchMode` in the audio entry point; other engines: mute switch.
- **Close blocking engine editors yourself:** force-close only the editor holding *this* project; report process name, PID, and project. Unity (Windows):
  `Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" | Where-Object { $_.CommandLine -match [regex]::Escape('<project path>') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }`
  Godot/Unreal: same pattern matching editor process and project path.
- **No workspace clutter:** work in branches; put temporary clones outside the workspace (e.g. scratch folder) and delete them when done. No extra repo copies in the workspace root.
- **Mandatory plugins stay on** (`presets/README.md`).
- **Record every install/removal:** update `SKILLS.md`, `SETUP.md`, and `presets/` in the same turn; push new plugin IDs via `scripts/sync-preset.sh`.
- **Plain, short reports:** result first, then what was and was not verified.
- **Names and lore:** never copy another game's names; never change existing lore without the owner.
