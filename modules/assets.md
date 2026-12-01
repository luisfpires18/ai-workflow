# Module: Assets

Mandatory for every game repository; optional elsewhere. It says where art, models and animations come from, and how each one is recorded. Commands are the ai-toolkits `asset/cli.py`; its `asset/README.md` has the details. 3D processing follows `modules/blender.md`.

## Source of truth: LorEvolve entities
LorEvolve holds the game entities and their art. An entity can have a field "2D Image" of type Image. Create the field if it is missing.

1. **The entity exists in LorEvolve** (2D image or 3D plan): build the generation prompt from it.
2. **The entity is new:**
   - Create the LorEvolve game entity.
   - Ask Codex for the sprite: `codex exec -s workspace-write`, built-in image generation, ChatGPT plan.
   - Upload the result into the entity's "2D Image" field and mark it waiting for owner approval.
   - Post a handoff on the task: "waiting LorEvolve approval: <entity>". The loop moves on to other tasks and resumes once the owner approves in LorEvolve.
   - If the LorEvolve MCP is unavailable, hand off the same way. Never invent the entity.

## Paid calls and budget
Before any paid generation call (Meshy, Tripo, ElevenLabs or another provider):
- Check the remaining balance with the provider's own free tool (Meshy `meshy_check_balance`, ElevenLabs `check_subscription`) and state the cost of the call.
- Allowances, spend and euro figures come from `python asset/cli.py usage`. This module sets no budget of its own.
- Never buy credits, start a trial or change a plan.
- If the balance is short, stop that step and tell the owner.

## Provider
The owner picks one 3D provider: `meshy`, `tripo` or `polyhaven` (free CC0). Set it as `asset_provider:` in `.ai/PROJECT.md`, a Milestone or an Issue. The most specific wins: Issue over Milestone over PROJECT.
- The agent never switches provider. There is no fallback and no provider order.
- If the provider is unset or fails (missing key, short balance, error), stop and ask the owner.

## Models
`python asset/cli.py source <name> --prompt "<from the entity>"` uses the owner's provider (`--provider` if the task names one) and writes the `assets.md` row.
- It asks before spending credits. Rerun with `--yes` only after the owner says yes.
- Assets that are not CC0 are never downloaded. The owner gets the link, then `source <name> --record "<source>" --licence <licence>` writes the row.
- Never use an asset with an unknown licence.
- Blender only when the asset needs adjusting (scale, origin, triangle budget, UVs, LODs, rig); then add `--blender`.

## Produce one asset
Per asset, with the owner's provider:
1. **Reference record.** Save the entity's LorEvolve image and record it: `python asset/cli.py reference record <image> --entry <id> --image-id <id> --pose tpose|stance|none`. It writes `reference.json`.
2. **T-pose rule.** A class that needs a rig must have a `tpose` reference, unless the provider has a native pose mode. Otherwise the run fails: get a T-pose reference first.
3. **Job.** Write `job.json` (name, class, reference, optional provider and overrides) and run `bash scripts/blender.sh asset/cli.py produce <job.json>`. Without an `input` model it stops after the plan (`WAIT:`, exit 0) and `plan.json` holds the provider call and its cost.
4. **Generate.** After the owner's yes, make the call from `plan.json`, download the model, add it as `input` in `job.json` and run `produce` again.
5. **Pipeline.** `produce` then corrects, normalizes, unwraps, grades the palette, builds LODs, rigs, checks animation, exports and writes evidence (`report.json`, `metrics.json`, `provenance.json`, renders). The stages are the toolkit's; this module does not repeat them.

Other toolkit commands: `profile <provider> <class>`, `correct`, `palette`, `usage`. `asset/README.md` and `asset/API.md` have the options.

## Animations
- **3D:** `produce` covers rig and animation checks. For clips, follow the animation recipe in the toolkit README with the owner's provider. Mixamo only if the owner downloads it (it needs a login). Retarget in the engine (Unity Humanoid).
- **2D:** `bash scripts/blender.sh asset/cli.py sprite <model> --angles 8 --anims idle walk` renders the sheets from the 3D model. `sprite-check` validates any other sheet.
  - With no model, use cut-out or skeletal 2D (Unity 2D Animation) built from the parts of one sprite.
  - Do not generate every frame with Codex. The character drifts between frames.

## Validate
1. `asset/cli.py validate` for 3D, `provenance` for the registry (exit 1 on a missing row). Each prints PASS or FAIL.
2. Export, then check the asset in the engine.
3. Codex reviews the renders.
4. The owner judges the look at milestone end.

## Registry: `assets.md`
One row per asset at the game repo root, written by `source`. The full licence records stay in `licences/assets/`.

```
| Name | Source | Processing | Licence | Issue |
| Tree_Oak | MeshyAI | - | Meshy terms | #123 |
```
