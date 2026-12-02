# Module: Assets

Mandatory for game repos; optional elsewhere. Run all commands from the game repo root using pinned `Tools/.blender-toolkit/asset/cli.py` (`asset-v0.10.0`; pinning: `modules/blender.md`, options: `asset/README.md`, `asset/API.md`). 3D: `modules/blender.md`; audio: `modules/audio.md`; 2D: `modules/image.md`.

## Source of truth: LorEvolve entities
Entities hold a `"2D Image"` field (type Image; create if missing).
1. **Existing entity:** build the generation prompt from its 2D image or 3D plan.
2. **New entity:** create it in LorEvolve -> generate sprite via `modules/image.md` (with `image_provider: openai` on a ChatGPT plan, Codex can run `codex exec -s workspace-write`) -> upload to `"2D Image"` -> mark waiting approval -> post handoff `"waiting LorEvolve approval: <entity>"` (loop continues other tasks). Same handoff if LorEvolve MCP is unavailable; never invent an entity.

### Picture upload (until `lorevolve#635` lands)
- Optional prep: `image/cli.py fit` / `check` (`modules/image.md`).
- Hosted ChatGPT: send as `image_file`.
- Local clients (Claude Code): send as `image_base64` (fails HTTP 413 above ~6 MB).
- Keep bytes inside the tool call only, never in chat. Verify using the default preview, never the original. No Drive/Adobe hops.

## Provider & budget
- **Provider (`asset_provider:`):** `meshy`, `tripo`, or `polyhaven` (CC0). Precedence: Issue > Milestone > `.ai/PROJECT.md`. Agent never switches or falls back; if unset or failing, stop and ask the owner.
- **Paid 3D calls:** run `python Tools/.blender-toolkit/asset/cli.py usage`, check remaining balance via the provider's free tool (e.g. `meshy_check_balance`), and state call cost first. Never buy credits, start trials, or change plans; stop and tell the owner if short. (Audio spend: `modules/audio.md`.)

## Sourcing models
`python Tools/.blender-toolkit/asset/cli.py source <name> --prompt "<from entity>"` uses the configured provider (`--provider` overrides if task specifies) and updates `assets.md`.
- Asks before spending credits; rerun with `--yes` only after owner approval.
- Non-CC0 assets: never download; give the owner the link, then record with `source <name> --record "<source>" --licence <licence>`. Never use unknown licences.
- Add `--blender` only when adjusting scale, origin, tris, UVs, LODs, or rig.

## Produce one 3D asset
1. **Reference:** `python Tools/.blender-toolkit/asset/cli.py reference record <image> --entry <id> --image-id <id> --pose tpose|stance|none` -> `reference.json`. Rigged classes require `tpose` unless the provider has a native pose mode.
2. **Plan job:** write `job.json` (name, class, reference, optional provider/overrides) and run `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py produce <job.json>`. Without `input`, it stops with `WAIT:` (exit 0) and writes `plan.json` with call and cost.
3. **Generate & process:** after owner approval, run the `plan.json` call, download the model, add `input` to `job.json`, and rerun `produce` (corrects, normalizes, unwraps, grades palette, builds LODs, rigs, checks animation, exports, writes evidence).

Other commands (`Tools/.blender-toolkit/asset/cli.py <cmd>`): `profile <provider> <class>`, `correct`, `palette`, `usage`.

## Animations, rigs & atlases
- **3D clips:** use only sources marked `"yes"` in `asset/docs/animation-sources.md` (`"unclear"`/`"no"` waits for owner; Mixamo only if owner downloads; retarget in engine). Follow `asset/contracts/rigs/` and `animations/`; verify via `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py animation-check <model> --type humanoid|quadruped`.
- **2D sprites:** render from 3D via `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py sprite <model> --angles 8 --anims idle walk`; verify sheets with `sprite-check <png> --frame WxH` (or `image/cli.py sheet-check` without Blender); pack with `atlas <sheets...> --engine godot|rpgmaker|unity --out <dir>`. Without a 3D model, use cut-out/skeletal 2D (never generate frame-by-frame with Codex).

## Validate & registry
1. `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py validate <manifest.json>` (3D) and `python Tools/.blender-toolkit/asset/cli.py provenance` (exit 1 on missing `assets.md` row).
2. Export and check in-engine -> Codex reviews renders -> owner judges look at milestone end.
3. Root `assets.md` (one row per asset, full records in `licences/assets/`):
```
| Name | Source | Processing | Licence | Issue |
| Tree_Oak | MeshyAI | - | Meshy terms | #123 |
```
