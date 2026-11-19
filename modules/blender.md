# Module: Blender

Mandatory route for 3D work in every game repository; optional elsewhere. Each game repository lists the `blender` MCP and `scripts/blender.sh` under "Skills" in `.ai/PROJECT.md`. Use the MCP when its server is running; otherwise use `scripts/blender.sh` only and say so in the report. Never stop to ask the owner to start Blender. Both routes are installed per machine (`SETUP.md`).

## MCP or script
| | Blender MCP (`blender` server) | Python script (`scripts/blender.sh`) |
|---|---|---|
| What runs | Claude sends Python to a Blender that is already open, through the MCP add-on (TCP `localhost:9876`) | A new headless Blender runs one `.py` file and exits |
| Sees the scene | Yes: scene and object info, viewport screenshots | Only what the script prints or renders to disk |
| Reproducible | No: each call changes live state; nothing records it | Yes: the file is the record; rerun gives the same result |
| Needs | Blender open with the "MCP for Blender" add-on (ahujasid) and its server started | Nothing open; works in CI and batch jobs |
| Use for | Inspecting, debugging, quick looks, checking a render, asking "what is in this file" | Building assets, batch export, validation, anything that must be rerun |

Shared helpers for those scripts (mesh construction, materials, reference renders, FBX export, validation) live in `toolkit/blender/`; its `README.md` says how a repository pins and imports them.

Rule: the script builds, the MCP looks. Write modelling as numbered bpy scripts in `<asset>/build/NN_<phase>.py` (pattern from the `blender-image-to-3d` skill). Each script opens the master `.blend`, deletes what it owns, rebuilds it and saves, so a rerun is safe. In a live MCP session, run the same file with `exec(open(path).read())` instead of pasting new code, then inspect the result with the MCP tools.

## Better models
- **Look before you code.** Blender 5.x changed APIs. Check the Blender Python API reference before writing an unfamiliar call.
- **Scale and orientation first.** Metres, real-world sizes, transforms applied, origin at the base, -Y forward and +Z up (the glTF exporter converts to +Y up).
- **Silhouette before detail.** Block out primitives, render from the reference camera at gameplay pixel size, compare, fix proportions. Add detail only after the silhouette passes.
- **Evidence each step.** After every phase, render (the MCP's viewport screenshot, or `review_render.py`) and compare against the reference. Viewport impressions do not pass a gate. Small steps beat one big generation.
- **Modifiers over destructive edits.** Mirror, Bevel, Solidify, Subdivision, Weighted Normal; keep them live while building, apply at export.
- **Clean topology.** Quads on anything that deforms; no non-manifold edges, loose verts or doubles (merge by distance); recalculate normals outside; shade auto smooth by angle.
- **Budgets.** State a triangle budget per asset class before modelling and check it in validation.
- **UVs and materials.** Unwrap every mesh, keep texel density consistent, use only Principled BSDF with image textures so glTF exports them. Bake high-poly detail to normal maps instead of exporting it.
- **Validate and round-trip.** Check tris, manifold, applied scale, names and materials; export GLB; reimport into an empty scene and compare.
- **Generated meshes.** A Meshy or other AI mesh is a starting point: remesh or decimate, fix scale and origin, redo UVs where needed, then run the same validation.

## Safety
- The MCP add-on runs any Python Claude sends, unsandboxed. Save the file before a session; keep personal data off the machine's open files.
- Blender asks for "Allow Online Access" before the add-on server can start. That is the owner's choice in Preferences > System. Pass `--online-mode` to a headless run only if the owner has allowed online access.
- The `blender` server is the community MCP for Blender (ahujasid), the owner's choice of 2026-11-19. Port 9876 is also the default of the official Blender Lab MCP. Install only one.
