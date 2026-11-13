# Plan: toolkit/blender v0.3, advanced geometry and engraving

Phase 3 of the roadmap in [issue #11](https://github.com/luisfpires18/ai-workflow/issues/11). Status: **proposed, not implemented.** Owner-directed planning task, no Issue of its own. A Codex ACCEPTED on this document means the plan is complete and in scope, not that work may start; implementation waits for the owner's approval, as Phase 2's did.

Scope: the shared toolkit only. No game repository is touched, no game-specific design or lore enters the toolkit, and adoption stays Phase 7. The proof asset is a neutral carved bracket.

## 1. What Phase 3 is for

v0.2 can build a shape, bake its materials and check the result. It cannot take material away. Everything the toolkit makes today is additive: lofts, lathes, boxes and bevels. A hole, a slot, a recessed border or an engraved groove needs geometry subtracted, and a crisp engraving usually belongs on a high poly that is baked down rather than in the shipped mesh. Phase 3 adds that, and the geometry checks that make carved output trustworthy, because a boolean is the single easiest way to produce a mesh that looks right and is quietly broken.

### Feasibility, measured before writing this

Two headless probes on Blender 5.2.3, against the merged v0.2.0 toolkit. Scripts are in the session scratch folder, not committed.

| Question | Measured |
|---|---|
| Which boolean solvers exist | `FLOAT`, `EXACT`, `MANIFOLD` |
| Cutting three bores and a slot from a plate | `FLOAT` 0.02 s, `MANIFOLD` 0.03 s, `EXACT` 0.36 s; all three left a closed mesh with no issues `mesh_issues` can see |
| Determinism | `EXACT` gave the same geometry fingerprint twice |
| What a boolean does to topology | 11 to 13 n-gons on a 89-polygon result, so carved meshes need triangulating and checking |
| A bevel on boolean-made edges | works: 342 triangles became 1,130, still closed and clean |
| **A non-manifold target** | **`MANIFOLD` silently destroyed it**: a plate with one face deleted came back as 5 polygons instead of 31, with no error. `FLOAT` and `EXACT` both returned 31 |
| Existing UVs through a boolean | the UV map survives but the new faces land on the island edge, so padding is gone: `islands reach within 0.0 px of the edge`. Unwrapping after the boolean is clean |
| Engraving by inset and push | 0.001 s, closed and clean, no second object needed |
| Array plus mirror, merge options on | **8 non-manifold edges and 48 duplicate vertices**: welding touching copies leaves the shared faces inside the mesh |
| An engraved groove baked from a high poly | reaches the normal map: 4.1 per cent of written pixels tilted, `normal_map_issues` clean |
| Self-intersection | two boxes sharing the same space still report nothing, as v0.2's README admits |

Three of those are the reason this plan looks the way it does: the `MANIFOLD` trap, the UV ordering, and the fact that welding modular copies is not the way to join them.

## 2. Scope

**In scope**

1. Boolean carving: difference, union and intersection, with the solver chosen safely and the preconditions checked.
2. Recessed engraving: grooves and sunken panels, both as geometry and as high-poly detail meant for baking.
3. High-poly detail that is built to be baked, tying into v0.2's `bake_maps` rather than duplicating it.
4. Reusable modular geometry: repeating and mirroring parts, joining them without leaving interior faces.
5. Geometry validation for carved meshes: shells, interior faces, self-intersection, n-gons, and feature size against the texture resolution that has to carry it.
6. A neutral proof asset, deterministic fixtures and reference renders.

**Out of scope, named so it is not argued later**

- Any game repository, any faction or lore design, any Runeforge rune or RTS palette convention. The toolkit stays game-agnostic.
- Text engraving from system fonts: a font is a third-party asset with its own licence, and the toolkit does not ship or depend on one. Engraving takes geometry and 2D paths the caller supplies. (Open decision 3.)
- Rigging, LODs, engine integration and adoption: Phases 4, 5, 6 and 7.
- Sculpting, remeshing for detail, and texture-space displacement.

## 3. Proposed modules

### `carve.py` (new)

Booleans and engraving are one subject, taking material away, and they do not belong in `geometry.py`, which is about putting it there.

```python
SOLVERS = ("MANIFOLD", "EXACT", "FLOAT")

def difference(target, cutters, solver="auto", keep_cutters=False)
def union(target, others, solver="auto", keep_others=False)
def intersect(target, other, solver="auto")
def engrave(obj, faces, width, depth, border=0.0)        # inset and push: a groove in the surface
def engrave_profile(obj, path, width, depth, plane="XY")  # a groove following 2D points the caller gives
def emboss(obj, faces, width, height, border=0.0)         # the same, raised instead of sunken
```

- **`solver="auto"` is the point of this module.** It checks the target first: a closed, manifold mesh gets `MANIFOLD`, which the probe measured at 0.03 s against `EXACT`'s 0.36 s; anything else gets `EXACT`, because `MANIFOLD` silently threw most of a non-manifold plate away. An explicit solver is honoured, and `MANIFOLD` asked for by name on an open mesh raises rather than quietly mangling it.
- Cutters are consumed by default, since a cutter left in the scene is the commonest way to poison a later bake (v0.2 learned that the hard way with AO).
- Every operation applies the modifier and leaves one editable mesh, so a build stays a readable script rather than a pile of live modifiers.
- `engrave` uses the inset-and-push route the probe measured at a thousandth of a second, not a boolean: it needs no second object, keeps quads, and cannot fail the way a boolean can.
- `engrave_profile` takes points from the caller. No fonts, no bundled shapes, nothing with a licence attached.

### `geometry.py` (added to)

```python
def repeat(obj, count, offset, merge=False)      # Array, optionally welded
def mirror(obj, axis="X", merge=True)            # Mirror, welded at the seam by default
def shells(obj) -> int                           # how many separate closed pieces the mesh is in
```

The probe showed why these need care: an array and a mirror with their merge options on left 8 non-manifold edges and 48 duplicate vertices, because welding two touching copies leaves the faces they share inside the mesh. So the helpers state plainly which of the two things the caller wants: **separate shells**, which is right for a row of rivets and which `shells()` then counts, or **one joined solid**, which goes through `carve.union` and gets the interior faces removed properly. `repeat` and `mirror` default to the first; a comment in each says so.

### `validate.py` (added to)

```python
def shell_issues(obj, expected=None)            # how many pieces, against what the build expects
def interior_face_issues(obj)                   # faces sealed inside the mesh, the classic boolean leftover
def self_intersection_issues(obj, limit=None)   # triangles that pass through each other
def ngon_issues(obj, max_sides=4)               # what a boolean leaves behind
def feature_size_issues(obj, size, density, minimum_texels=4)  # a groove too fine for its texture
```

`self_intersection_issues` is the gap v0.2's README admits. It is a triangle-pair test like `_overlapping`, in three dimensions, over a bounding-volume grid; the cost is the risk, so it takes a `limit` and the proof asset measures it.

`feature_size_issues` is the one that catches an engraving nobody will ever see: a 0.4 mm groove on an asset unwrapped at 1024 texels per metre is less than half a texel wide, so the bake cannot carry it whatever the geometry says. It uses the texel density `uv.texel_density` already measures.

### `render.py` (added to)

```python
def detail_views(objects, out_dir, name, region, views=("three_quarter",))
```

A close view framed on a named box, for looking at an engraving at the size it will actually be seen. v0.2's `reference_views` already takes a detail box; this names the region in the manifest so the same crop comes back every run.

## 4. Proof asset

`examples/bracket.py`, a neutral carved bracket. No lore, no faction, nothing recognisable: a mounting plate with bored holes, a slot, a recessed border groove and a repeating rib.

- A low poly: the plate, its bores and slot cut with `carve.difference`, the ribs repeated with `geometry.repeat`, unwrapped **after** carving, with a stated texel density.
- A high poly: the same plate with the border groove and a finer engraved line, built with `carve.engrave`, bevelled, and baked down to the low poly's normal map with v0.2's `bake_maps`.
- Outputs: `.blend`, FBX, the baked maps, the manifest, reference views, comparison renders and a detail view of the engraving.
- Everything in the ignored `toolkit/blender/out/bracket/`; three small renders committed as evidence, as the hammer's and the panel's are.
- The hammer and the panel stay exactly as they are. Their fingerprints, `f415c0b3ce590e9b3ed13db7c58ac310fd8a2406e0b2f9da6dd8e5d085451632` for the hammer, are the v0.1.0 and v0.2.0 regressions.

## 5. Tests

Added to the 100 that exist, which must keep passing unchanged.

**Carving**
- `test_difference_cuts_a_hole_and_leaves_a_closed_mesh`: the bore is there, the mesh is still closed, the cutter is gone.
- `test_auto_solver_picks_manifold_for_a_closed_mesh_and_exact_otherwise`: asserted on the solver actually used, not on the result.
- `test_manifold_solver_refuses_an_open_mesh`: the probe's finding, as a test. Asked for by name on a plate with a face deleted, it raises; `auto` quietly uses `EXACT` and keeps all 31 polygons.
- `test_carving_is_reproducible`: two identical carves give one fingerprint.
- `test_union_removes_the_faces_between_joined_parts`: no interior faces left, which welding does not manage.
- `test_cutters_are_consumed`: and `keep_cutters=True` keeps them.

**Engraving**
- `test_engrave_sinks_the_surface_by_the_depth_asked_for`: measured from the mesh, not assumed.
- `test_engrave_keeps_quads_and_a_closed_mesh`.
- `test_engrave_profile_follows_the_points_it_is_given`.
- `test_an_engraving_reaches_the_normal_map`: the high poly engraved, the low poly flat, the map carrying it, as the probe measured.
- `test_emboss_raises_instead_of_sinking`.

**Modular geometry**
- `test_repeat_makes_separate_shells`, `test_mirror_welds_its_seam`, `test_shells_counts_the_pieces`.
- `test_touching_copies_are_joined_by_union_not_welding`: the probe's 8 non-manifold edges, as a test.

**Validation**
- `test_interior_faces_are_found`: a face sealed inside a box.
- `test_self_intersection_is_found`: two boxes sharing space, which v0.2 reports as clean.
- `test_self_intersection_passes_a_clean_asset`, including the hammer, so the check cannot be a blanket complaint.
- `test_ngons_after_a_boolean_are_reported`.
- `test_a_groove_too_fine_for_its_texture_is_reported`: a 0.4 mm groove at 1024 texels per metre.

**End to end and compatibility**
- `test_bracket_pipeline_passes_and_records_itself`.
- `test_hammer_and_panel_are_unchanged`: both fingerprints held as constants.
- `test_v02_entry_points_keep_their_signatures`.

CI runs them in the existing `blender-toolkit` job. Its runtime is a release criterion: the job is about 20 s today and must stay under about three minutes, which is why the self-intersection test uses small meshes and the bracket bakes at 256 px in CI.

## 6. Acceptance criteria

1. `bash scripts/blender.sh toolkit/blender/tests/run.py` passes, the 100 existing tests among them, with the hammer's and the panel's fingerprints unchanged.
2. `bash scripts/blender.sh toolkit/blender/examples/bracket.py` runs offline under `--factory-startup --offline-mode` and writes mesh, maps, manifest and renders with a passing report.
3. Two runs give the same mesh fingerprint, byte-identical texture files and byte-identical renders.
4. A hole cut in a closed mesh leaves a closed mesh, measured by `mesh_issues`, with no interior faces and no self-intersection.
5. `MANIFOLD` is never used on a mesh it would damage: asked for by name it raises, and `auto` chooses `EXACT` instead, both covered by tests.
6. An engraving cut only into the high poly is visible in the low poly's baked normal map and in a committed detail render.
7. The engraved feature is wide enough for the asset's texel density, reported by `feature_size_issues`.
8. The README documents the new modules, which solver is used when and why, and the limits.
9. CI green and Codex ACCEPTED, as for every step of v0.2.
10. Nothing in `toolkit/blender/` names or implies a game, a faction or a piece of lore.

## 7. Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| The `MANIFOLD` solver destroying a mesh | Measured: 31 polygons became 5, with no error at all. The result looks like a mesh and is not | `solver="auto"` checks the target is closed first; asked for by name on an open mesh it raises; a test holds both |
| A boolean that silently breaks topology | Booleans are the usual source of interior faces, non-manifold edges and self-intersection, none of which an eye catches in a render | `interior_face_issues` and `self_intersection_issues`, run on the proof asset, and `mesh_issues` already in `asset_report` |
| Unwrapping before carving | Measured: the new faces land on the island edge and the padding is gone, so the bake bleeds | `carve` documents the order, the proof asset unwraps after carving, and `uv_island_issues` catches it |
| Welding modular copies | Measured: 8 non-manifold edges and 48 duplicate vertices. The mesh renders fine and exports wrong | `repeat` and `mirror` make separate shells by default; joining touching parts goes through `carve.union` |
| Self-intersection detection being too slow | It is a pair test, and the toolkit already had to put the 2D version on a grid | A spatial grid, a `limit` argument, small meshes in the tests, and the CI runtime as an acceptance criterion |
| An engraving too fine to survive | A groove under about half a texel does not exist after baking, whatever the mesh says | `feature_size_issues`, reported against the asset's own texel density |
| `EXACT` being slow on heavy assets | Measured at twelve times `MANIFOLD` on a trivial cut; a real asset with many cutters will feel it | Cutters are applied in one pass where possible, the solver is reported in the manifest, and the proof asset records its own carve time |
| Scope creep into sculpting and remeshing | Both sit next to "high-poly detail" | Named out of scope above |

## 8. Open decisions for the owner

Each has a proposal; "all proposals" is enough.

1. **Default solver.** Proposal: `auto`, meaning `MANIFOLD` for a closed mesh and `EXACT` otherwise, with the choice recorded in the manifest.
2. **Engraving route.** Proposal: the default is high-poly geometry baked to a normal map, with the shipped mesh left clean; geometry engraving stays available for a recess deep enough to show in silhouette.
3. **Text.** Proposal: no fonts in the shared toolkit, since a typeface is a licensed third-party asset. Engraving takes geometry and 2D paths the caller supplies. A game that wants lettering supplies its own font under its own licence, in its own repository, in Phase 7.
4. **Joining touching modules.** Proposal: `carve.union`, not welding, for the reason the probe measured.
5. **Minimum feature size.** Proposal: four texels across, so a groove still reads after mip-mapping, as an advisory default per asset, in keeping with Phase 2's rule that targets are advisory and reported rather than enforced by degrading the asset.
6. **Self-intersection now or later.** Proposal: now, with a `limit`. It is the one gap v0.2 documents, and carving is exactly what creates it.

## 9. How the work splits

Each step is a branch, a draft PR, CI, a Codex review at effort `medium`, and a merge on ACCEPTED.

1. **Carving** (`carve.py` with the solver rules, `union`, `difference`, `intersect`, tests). The step everything else leans on.
2. **Engraving and modular geometry** (`engrave`, `engrave_profile`, `emboss`, `geometry.repeat`, `mirror`, `shells`, tests).
3. **Geometry validation, the bracket and the docs** (the five new checks, `render.detail_views`, `examples/bracket.py`, README, committed renders). The version becomes `0.3.0` here.

An estimate, for planning only: step 1 medium, step 2 medium, step 3 large, since the validation checks and the proof asset both land in it.

## 10. What this plan does not promise

- That a carved asset looks good. Every check here is technical, and visual approval stays the owner's, as issue #11's quality rule says.
- That Unity, Unreal or Godot will take these meshes correctly. That is Phase 6, and no engine has been run yet.
- That booleans will always succeed. They fail on bad input, and the honest goal is that they fail loudly rather than quietly.
