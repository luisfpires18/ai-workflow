---
schema_version: 1
asset_id: "<stable-id>"
asset_type: "<model, texture, sprite, animation, UI, VFX, font, audio, or other>"
source_type: unknown # project-authored | third-party | mixed | unknown
direct_ai: unknown # none-verified | generated | assisted | unknown
effective_ai: [unknown] # none-verified or applicable generated, assisted, unknown flags
lifecycle: candidate # candidate | in-use | replace | superseded | retired
rights_status: pending # pending | cleared | restricted | blocked
shipment_status: unverified # unverified | excluded | included
build_targets: []
creation_reference_ids: []
derived_from_ids: []
dependency_ids: []
replaces_ids: []
superseded_by_ids: []
---

# <Asset name>

## Identity and acquisition

- Creator, rights holder or publisher, and acquiring party
- Original source URL, pack or SKU and version
- Acquisition or creation method and date, with entitlement evidence where applicable

## Files and uses

| Role | Path or authorized storage pointer | Engine identifier | Hash or revision | Uses / build targets |
| --- | --- | --- | --- | --- |
| Source, working, exported or imported | | | | |

## Production and lineage

- Record the tools, workflow steps, manual edits, procedural changes and export settings.
- For each generative step record the tool/service, model/version, plan or tier in effect, date, operator, job ID and settings/seed if available. Link the exact prompt and each input/reference, with its role, provenance and permission evidence. Use authorized evidence pointers as needed.
- Explain each creation reference, derivation and third-party or runtime dependency. Link derivatives and consumers where known. Document unknowns and the evidence needed to resolve them.
- For a replacement, record the independent source and export evidence, old and new IDs, and the change commit.

## Rights and obligations

- Record the exact licence or terms applicable at acquisition/generation, version/date, original link and dated snapshot or authorized evidence pointer.
- Record allowed, restricted or unknown for modifications, commercial use, each intended platform/store, packaged distribution, raw/editable redistribution and repository sharing. Cite the evidence and list conditions, notices, restrictions and disclosure obligations.
- Record game credit status (required, optional, none or pending), exact wording and placement.

## Review and follow-up

- Reviewer, decision date, approval scope and evidence
- Open questions, release blockers and follow-up owner
