# Module: Blender

Mandatory for 3D work in game repos; optional elsewhere. Game `.ai/PROJECT.md` "Skills" lists `blender` MCP and `scripts/blender.sh`. Use MCP when running; otherwise use `scripts/blender.sh` only and note it in the report. Never ask the owner to start Blender.

## MCP unavailable
Restart Blender via CLI instead of asking the owner: `tasklist | findstr /i blender`, `taskkill /PID <pid> /F`, relaunch the same executable, retry MCP. If it still fails, use `scripts/blender.sh` only and report it.

## Script builds, MCP inspects
- **`scripts/blender.sh`:** headless, reproducible, CI-safe; wraps the pinned toolkit script (below). Use for building, batch export, validation, and reruns. Shared helpers live in `luisfpires18/ai-toolkits` (`asset/README.md`).
- **`blender` MCP** (ahujasid add-on, `localhost:9876`): live viewport inspection and debugging only (state is not recorded).

## Pinned toolkit copies
Commit each package tag in a `.ref` file, fetch into an ignored folder, never track `main`. Run all toolkit commands from the game repo root.

| Package | Ref file | Folder | Extract | Tag |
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

`scripts/blender.sh` invokes `Tools/.blender-toolkit/scripts/blender.sh` (`AI_TOOLKITS_DIR` overrides), locates `BLENDER_BIN`, and holds one lock per machine (waits `BLENDER_LOCK_WAIT`, default 1800 s, else exit 75). Audio extracts `asset/` because `import` calls `asset/source.py`.

Write modelling as numbered scripts `<asset>/build/NN_<phase>.py`: open master `.blend`, delete owned objects, rebuild, save (idempotent). In MCP, run `exec(open(path).read())` instead of pasting code.

## Model standards
- **Blender 5.x API:** verify unfamiliar calls against the Python API reference.
- **Scale & orientation:** metres, real sizes, transforms applied, origin at base, `-Y` forward, `+Z` up (glTF converts to `+Y` up).
- **Silhouette first:** block primitives, render from reference camera at gameplay pixel size, fix proportions before detail.
- **Phase renders:** render after each phase (`review_render.py` or MCP screenshot) and compare to reference.
- **Non-destructive modifiers:** keep Mirror/Bevel/Solidify/Subdivision/Weighted Normal live while building; apply at export.
- **Topology & budget:** quads on deforming meshes; no non-manifold edges, loose verts, or doubles; outward normals; auto smooth by angle; check per-class triangle budget in validation.
- **UVs & materials:** unwrap all meshes, consistent texel density, Principled BSDF with image textures only; bake high-poly detail to normal maps.
- **Validate & round-trip:** export GLB, reimport into an empty scene, compare.
- **Generated meshes:** process via `produce` or `correct`/`validate` (`modules/assets.md`), not per-game scripts.

## Safety
- MCP runs unsandboxed Python: save `.blend` first; keep personal data out of open files.
- Pass `--online-mode` only if the owner enabled "Allow Online Access".
- Keep only ahujasid's MCP on port 9876 (never the official Blender Lab add-on).
