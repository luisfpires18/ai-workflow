# Asset licence and provenance registry

The root `assets.md` is the summary index; the records below hold the licence evidence.

Keep one canonical [record](https://github.com/luisfpires18/ai-workflow/blob/master/templates/licences/assets/ASSET_RECORD_TEMPLATE.md) (shared template; keep no copy here) per distinct asset in `records/<asset-id>.md`. Give independently usable or licensable derivatives separate IDs. List renditions of the same asset together. Link existing credit summaries and shared pack licence evidence to the individual records. Store restricted evidence in authorized storage and use stable pointers here.

## Intake and release checks

1. Inventory tracked, imported and build-reachable assets, including placeholders and inputs that affect lineage. Backfill from existing registers and engine references. Give unknowns a follow-up owner and evidence gap.
2. Add or update records with each asset-changing PR. Check for missing paths, duplicate IDs, unresolved dependencies, origin gaps and missing permissions or credits. Reconcile exact notices, credits and required disclosures against the release inventory. Unresolved permissions or unmet obligations block release for affected content.
3. Filter the inventory by direct and inherited AI involvement, current build reachability and lifecycle. Follow creation references, derivatives and bundled dependencies. Include unknowns in the review report. AI involvement inherited through a reference or dependency remains even after manual edits.
4. When an owner approves replacement, create independent Blender source with verified non-AI inputs and dependencies. For assets outside Blender's practical scope, use an owner-approved non-AI workflow. Record the new ID, source and export evidence, switch engine references and verify the targeted package. Mark the original superseded or retired and preserve its classification and history. A replacement link alone does not carry AI involvement.
