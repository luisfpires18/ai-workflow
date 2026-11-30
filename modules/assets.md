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
- Never buy credits, start a trial or change a plan.
- If the balance is short, stop that step and tell the owner.

## Models
`python asset/cli.py source <name> --prompt "<from the entity>"` tries Meshy, then Tripo, then free CC0 assets, and writes the `assets.md` row.
- It asks before spending credits. Rerun with `--yes` only after the owner says yes.
- Assets that are not CC0 are never downloaded. The owner gets the link, then `source <name> --record "<source>" --licence <licence>` writes the row.
- Never use an asset with an unknown licence.
- Blender only when the asset needs adjusting (scale, origin, triangle budget, UVs, LODs, rig); then add `--blender`.

## Animations
- **3D:** follow the Meshy rig + animate recipe in the toolkit README. Fallback: Mixamo (the owner downloads it, since it needs a login) or the toolkit's procedural clips. Retarget in the engine (Unity Humanoid).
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
