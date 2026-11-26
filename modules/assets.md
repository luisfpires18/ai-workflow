# Module: Assets

Mandatory for every game repository; optional elsewhere. It says where art, models and animations come from, and how each one is recorded. 3D processing follows `modules/blender.md`.

## Source of truth: LorEvolve entities
LorEvolve holds the game entities and their art. An entity can have a field "2D Image" of type Image. Create the field if it is missing.

1. **The entity exists in LorEvolve** (2D image or 3D plan): build the generation prompt from it.
2. **The entity is new:**
   - Create the LorEvolve game entity.
   - Ask Codex for the sprite: `codex exec -s workspace-write`, built-in image generation, ChatGPT plan.
   - Upload the result into the entity's "2D Image" field and mark it waiting for owner approval.
   - Post a handoff on the task: "waiting LorEvolve approval: <entity>". The loop moves on to other tasks and resumes once the owner approves in LorEvolve.
   - If the LorEvolve MCP is unavailable, hand off the same way. Never invent the entity.

## Models, in order
1. **Meshy.** Check credits first with the free `meshy_check_balance`.
2. **Tripo**, when Meshy credits run out. Not installed yet.
3. **Free asset search.**
   - CC0 sources (Poly Haven, Poly Pizza) download automatically.
   - Any other licence, or a login-gated source (Sketchfab, itch), asks the owner before downloading.
   - Never use an asset with an unknown licence.

## Blender, only when the asset needs adjusting
Scale or origin, triangle budget, UVs, LODs, rig. Follow `modules/blender.md` (the script builds, the MCP looks).

## Animations
- **3D:** `meshy_rig`, then `meshy_animate` (library) or `meshy_text_to_motion` (custom). Fallback: Mixamo (the owner downloads it, since it needs a login) or the toolkit's procedural clips. Retarget in the engine (Unity Humanoid).
- **2D:**
  - Render the animated 3D model from fixed cameras into a sprite sheet.
  - With no model, use cut-out or skeletal 2D (Unity 2D Animation) built from the parts of one sprite.
  - Do not generate every frame with Codex. The character drifts between frames.

## Validate
1. Run the ai-toolkits CLI: `asset/cli.py validate`. It prints one line, PASS or FAIL.
2. Export, then check the asset in the engine.
3. Codex reviews the renders.
4. The owner judges the look at milestone end.

## Registry: `assets.md`
`assets.md` at the game repo root has one row per asset:

```
| Name | Source | Processing | Licence | Issue |
| Tree_Oak | MeshyAI | - | Meshy terms | #123 |
| Akron Wright | Free asset (Sketchfab, CC-BY: <author>) | Blender: retopo, rig | CC-BY | #124 |
```

Every new asset needs a row. A missing row fails the review. The full licence records stay in `licences/assets/`; `assets.md` is the summary index.
