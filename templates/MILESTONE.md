<!-- Source: luisfpires18/ai-workflow templates/MILESTONE.md; repositories keep no copy. Paste into a GitHub Milestone's description (Milestones page).
Title the Milestone "M<n>: <milestone outcome>". Milestones are never Issues. Fill every section; write None where nothing applies. -->
<!-- Same blocks as the MILESTONE block in ROADMAP.md. scripts/milestone-loop.py reads "## Tasks" and writes "## Run log": keep both headings. -->
## Outcome
<one or two sentences: what is true when the whole milestone is done>

## Out of scope for this milestone
- <what waits for a later milestone>

## Providers and budget
<optional overrides of `asset_provider`, `audio_provider`, `image_provider`, and the owner's approved budget for the milestone, e.g. `budget: {"approved": "2026-12-01", "credits": 50000}`; or "None">

## Tasks
Run in this order. A task starts only when its dependency is merged; closed Issues are done.
1. #<issue> [<PREFIX>-001] <short outcome> (depends on: None)
1. #<issue> [<PREFIX>-002] <short outcome> (depends on: #<issue>)

<!-- No "final verification" task: the close-out (WORKFLOW.md "Milestone run") verifies and adds fix tasks itself. -->

## Owner checks at milestone end
- [ ] <manual check the owner does once every task is merged, or "None">

## Open questions
- <or "None">

## Run log
<!-- The master adds one line per task result: #<issue> <merged|stuck|skipped> PR #<n>, <handoffs>. Leave empty. -->
