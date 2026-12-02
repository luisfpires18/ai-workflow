# Module: Blender

Mandatory route for 3D work in every game repository; optional elsewhere. Each game lists the `blender` MCP and `scripts/blender.sh` under "Skills" in `.ai/PROJECT.md`. Both are installed per machine (`SETUP.md`). Use the MCP when its server is running; otherwise use `scripts/blender.sh` only and say so in the report. Never stop to ask the owner to start Blender.

## MCP unavailable
If the `blender` MCP does not answer, restart Blender from the command line instead of asking the owner: find the PID (`tasklist | findstr /i blender`), kill it (`taskkill /PID <pid> /F`), start Blender again with the same executable, then retry the MCP. The restart brings the MCP server back up. If it still fails, use `scripts/blender.sh` only and say so in the report.

## The script builds, the MCP looks
- **`scripts/blender.sh`:** a headless Blender runs one `.py` file and exits. Reproducible, works in CI. Use it to build, batch export, validate, and anything that must be rerun. Shared helpers (meshes, materials, renders, FBX export, validation) are the `asset` package in luisfpires18/ai-toolkits; `asset/README.md` there says how to import them. The script is a short wrapper around the pinned toolkit's `scripts/blender.sh` (below).
- **`blender` MCP** (ahujasid add-on, TCP `localhost:9876`): sends Python to an open Blender and sees the scene and viewport. Live state, not recorded. Use it to inspect, debug and check renders.

## Pinned toolkit copies
Pin each ai-toolkits package as its README's "Pin a tag" says: commit the tag in a `.ref` file, fetch into an ignored folder, never track `main`. Run every command from the game repository root.

| Package | Ref file | Folder | Extract | Checked tag |
|---|---|---|---|---|
| asset | `Tools/blender-toolkit.ref` | `Tools/.blender-toolkit/` | `'*/asset/*' '*/common/*' '*/scripts/blender.sh'` | `asset-v0.10.0` |
| audio | `Tools/audio-toolkit.ref` | `Tools/.audio-toolkit/` | `'*/audio/*' '*/common/*' '*/asset/*'` | `audio-v0.2.0` |
| image | `Tools/image-toolkit.ref` | `Tools/.image-toolkit/` | `'*/image/*' '*/common/*'` | `image-v0.2.0` |

```bash
ref=$(cat Tools/blender-toolkit.ref); dest=Tools/.blender-toolkit
rm -rf "$dest" && mkdir -p "$dest"
gh api "repos/luisfpires18/ai-toolkits/tarball/$ref" | tar -xz -C "$dest" --strip-components=1 --wildcards '*/asset/*' '*/common/*' '*/scripts/blender.sh'
echo "$ref" > "$dest/asset/REF"
```

`scripts/blender.sh` runs `Tools/.blender-toolkit/scripts/blender.sh` (`AI_TOOLKITS_DIR` points it elsewhere). That script finds Blender (`BLENDER_BIN`) and allows one run per machine: a second run waits up to `BLENDER_LOCK_WAIT` seconds (1800 by default), then exits 75. The audio row extracts all of `asset/`, as the audio README says: `import` writes the `assets.md` row with `asset/source.py`, which imports other `asset/` modules.

Write modelling as numbered bpy scripts in `<asset>/build/NN_<phase>.py` (the `blender-image-to-3d` pattern). Each opens the master `.blend`, deletes what it owns, rebuilds and saves, so reruns are safe. In an MCP session, run the same file with `exec(open(path).read())` instead of pasting new code, then inspect.

## Better models
- **Check the API.** Blender 5.x changed APIs; look up unfamiliar calls in the Python API reference.
- **Scale and orientation first:** metres, real sizes, transforms applied, origin at the base, -Y forward, +Z up (the glTF exporter converts to +Y up).
- **Silhouette before detail:** block out primitives, render from the reference camera at gameplay pixel size, fix proportions, then add detail.
- **Evidence each step:** after every phase, render (MCP screenshot or `review_render.py`) and compare to the reference. Viewport impressions pass no gate.
- **Modifiers over destructive edits** (Mirror, Bevel, Solidify, Subdivision, Weighted Normal): live while building, applied at export.
- **Clean topology:** quads where it deforms; no non-manifold edges, loose verts or doubles; normals outside; auto smooth by angle.
- **Budgets:** set a triangle budget per asset class first and check it in validation.
- **UVs and materials:** unwrap every mesh, consistent texel density, Principled BSDF with image textures only; bake high-poly detail to normal maps.
- **Validate and round-trip:** tris, manifold, applied scale, names, materials; export GLB, reimport into an empty scene, compare.
- **Generated meshes** from any provider (Meshy, Tripo or Poly Haven) get the same processing: `bash scripts/blender.sh Tools/.blender-toolkit/asset/cli.py produce <job.json>` runs correction, normalize, UVs, LODs and validation. Run `produce` or the single commands (`correct`, `validate`), not per-game scripts. The provider is the owner's choice (`modules/assets.md`).

## Safety
- The MCP add-on runs any Python Claude sends, unsandboxed. Save the file before a session; keep personal data off open files.
- "Allow Online Access" (Preferences > System) is the owner's choice. Pass `--online-mode` to a headless run only if the owner allowed it.
- Install only one MCP on port 9876: the community MCP for Blender (owner's choice, 2026-11-19), not the official Blender Lab one.
