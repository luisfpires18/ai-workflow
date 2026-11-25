# Kit: asset

Rules for the builder in this project, on top of `builder.md`.

- Make and check assets only through `ai-toolkits` commands:
  `ai-toolkits asset source|provenance|polish3d|sprite|validate` and `ai-toolkits engine smoke`.
- Read ai-toolkits `API.md` for their arguments (its path is in AGENTS.md or CLAUDE.md).
  Never read or change ai-toolkits source code; if API.md doesn't cover what you
  need, write `STATUS: BLOCKED` in build.md and name the missing command.
- Every new asset needs a licence record in `licences/assets/records/<asset-id>.md`
  (template: `licences/assets/ASSET_RECORD_TEMPLATE.md`) whose "Files and uses"
  table names the asset's repository path. Use `ai-toolkits asset provenance` to fill it.
  The gate fails the branch for any new asset without one.
- Run `ai-toolkits asset validate` on every new or changed asset and `ai-toolkits
  engine smoke` once per round; put their output in build.md as evidence.
- Automated runs are silent, and 3D work goes through Blender via `bash scripts/blender.sh`.
