# Module: Assets

Mandatory for every game repository; optional elsewhere. It says where art, models and animations come from, and how each one is recorded. Commands run from the game repository root against the pinned ai-toolkits copies (`modules/blender.md` "Pinned toolkit copies"), checked against tags `asset-v0.10.0` and `image-v0.2.0`. `asset/README.md` and `image/README.md` there have the details. 3D processing follows `modules/blender.md`; audio follows `modules/audio.md`; 2D images follow `modules/image.md`.

## Source of truth: LorEvolve entities
LorEvolve holds the game entities and their art. An entity can have a field "2D Image" of type Image. Create the field if it is missing.

1. **The entity exists in LorEvolve** (2D image or 3D plan): build the generation prompt from it.
2. **The entity is new:**
   - Create the LorEvolve game entity.
   - Make the sprite through `modules/image.md` (`handoff`, then `import`) with the owner's `image_provider`. With `openai` on a ChatGPT plan, Codex can make it: `codex exec -s workspace-write`, built-in image generation.
   - Upload the result into the entity's "2D Image" field (see "Picture upload" below) and mark it waiting for owner approval.
   - Post a handoff on the task: "waiting LorEvolve approval: <entity>". The loop moves on to other tasks and resumes once the owner approves in LorEvolve.
   - If the LorEvolve MCP is unavailable, hand off the same way. Never invent the entity.

### Picture upload
Routes measured by the LorEvolve audit (luisfpires18/lorevolve#611, report merged in lorevolve#633). Its fix, lorevolve#635, is still open; this part changes when it lands.
- Optional before upload: `python Tools/.image-toolkit/image/cli.py fit <png> --size WxH --out <dir>` and `check <png>`.
- Hosted ChatGPT: send the picture as `image_file`. The call stays small whatever the picture size.
- Claude Code and other local clients: a remote MCP server cannot read a local path, so `image_base64` is the only verified route. Above about 6 MB it fails with HTTP 413 until lorevolve#635 lands.
- Put the bytes in the tool call only, never in the conversation. The answer is a short acknowledgement with no picture in it. To check an upload, read back the default preview, never the original.
- No Drive, Adobe or other hop in between. Owner approval and the handoff stay as above.

## Paid calls and budget
Before any paid 3D generation call (Meshy, Tripo or another provider). Audio spend follows `modules/audio.md` "Budget and spend":
- Run `python Tools/.blender-toolkit/asset/cli.py usage` first.
- Check the remaining balance with the provider's own free tool (Meshy `meshy_check_balance`) and state the cost of the call.
- Allowances, spend and euro figures come from that `usage` run. This module sets no budget of its own.
- Never buy credits, start a trial or change a plan.
- If the balance is short, stop that step and tell the owner.

## Provider
The owner picks one 3D provider: `meshy`, `tripo` or `polyhaven` (free CC0). Set it as `asset_provider:` in `.ai/PROJECT.md`, a Milestone or an Issue. The most specific wins: Issue over Milestone over PROJECT.
- The agent never switches provider. There is no fallback and no provider order.
- If the provider is unset or fails (missing key, short balance, error), stop and ask the owner.

## Models
`python Tools/.blender-toolkit/asset/cli.py source <name> --prompt "<from the entity>"` uses the owner's provider (`--provider` if the task names one) and writes the `assets.md` row.
- It asks before spending credits. Rerun with `--yes` only after the owner says yes.
- Assets that are not CC0 are never downloaded. The owner gets the link, then `python Tools/.blender-toolkit/asset/cli.py source <name> --record "<source>" --licence <licence>` writes the row.
- Never use an asset with an unknown licence.
- Blender only when the asset needs adjusting (scale, origin, triangle budget, UVs, LODs, rig); then add `--blender`.

## Produce one asset
Per asset, with the owner's provider:
1. **Reference record.** Save the entity's LorEvolve image and record it: `python Tools/.blender-toolkit/asset/cli.py reference record <image> --entry <id> --image-id <id> --pose tpose|stance|none`. It writes `reference.json`.
2. **T-pose rule.** A class that needs a rig must have a `tpose` reference, unless the provider has a native pose mode. Otherwise the run fails: get a T-pose reference first.
3. **Job.** Write `job.json` (name, class, reference, optional provider and overrides) and run `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py produce <job.json>`. Without an `input` model it stops after the plan (`WAIT:`, exit 0) and `plan.json` holds the provider call and its cost.
4. **Generate.** After the owner's yes, make the call from `plan.json`, download the model, add it as `input` in `job.json` and run `produce` again.
5. **Pipeline.** `produce` then corrects, normalizes, unwraps, grades the palette, builds LODs, rigs, checks animation, exports and writes evidence (`report.json`, `metrics.json`, `provenance.json`, renders). The stages are the toolkit's; this module does not repeat them.

Other toolkit commands, all `Tools/.blender-toolkit/asset/cli.py <command>`: `profile <provider> <class>`, `correct`, `palette`, `usage`. `asset/README.md` and `asset/API.md` have the options.

## Animations
- **3D:** `produce` covers rig and animation checks. For clips, follow the animation recipe in the toolkit README with the owner's provider. Mixamo only if the owner downloads it (it needs a login). Retarget in the engine (Unity Humanoid).
- **2D:** `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py sprite <model> --angles 8 --anims idle walk` renders the sheets from the 3D model. `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py sprite-check <png> --frame WxH` checks any other sheet; `python Tools/.image-toolkit/image/cli.py sheet-check <png> --frame WxH` does the same without Blender.
  - With no model, use cut-out or skeletal 2D (Unity 2D Animation) built from the parts of one sprite.
  - Do not generate every frame with Codex. The character drifts between frames.

## Validate
1. `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py validate <manifest.json>` for 3D, `python Tools/.blender-toolkit/asset/cli.py provenance` for the registry (exit 1 on a missing row). Each prints PASS or FAIL.
2. Export, then check the asset in the engine.
3. Codex reviews the renders.
4. The owner judges the look at milestone end.

## Rigs, animation sources, atlases and images
- Clips come only from sources marked "yes" in the toolkit's `asset/docs/animation-sources.md`. A source marked "unclear" or "no" waits for the owner's decision.
- Rigs and clips follow the contracts in `asset/contracts/rigs/` and `asset/contracts/animations/` (humanoid, quadruped). `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py animation-check <model> --type humanoid|quadruped` checks a rigged model.
- `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py atlas <sheets...> --engine godot|rpgmaker|unity --out <dir>` packs sprite sheets into one atlas plus the engine's files.
- 2D images: `python Tools/.image-toolkit/image/cli.py check`, `fit` and `sheet-check`, no Blender needed.

## Registry: `assets.md`
One row per asset at the game repo root, written by `source`. The full licence records stay in `licences/assets/`.

```
| Name | Source | Processing | Licence | Issue |
| Tree_Oak | MeshyAI | - | Meshy terms | #123 |
```
