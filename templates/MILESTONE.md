<!-- Source: luisfpires18/ai-workflow templates/MILESTONE.md (keep no repo copy). Title: "M<n>: <outcome>".
scripts/milestone-loop.py reads "## Tasks" and writes "## Run log": keep both headings. Write None where empty. -->
## Outcome
<1-2 sentences: what is true when the milestone is done>

## Out of scope for this milestone
- <deferred items>

## Providers and budget
<optional `asset_provider`, `audio_provider`, `image_provider`, and approved budget e.g. `budget: {"approved": "2026-12-01", "credits": 50000}`; or "None">

## Tasks
Run in order; a task starts only after its dependencies merge.
1. #<issue> [<PREFIX>-001] <short outcome> (depends on: None)
2. #<issue> [<PREFIX>-002] <short outcome> (depends on: #<issue>)

<!-- No final verification task: milestone close-out verifies and opens fix tasks automatically. -->

## Owner checks at milestone end
- [ ] <manual check, or "None">

## Open questions
- <or "None">

## Run log
<!-- Master appends: - <timestamp> #<issue> <done|handoff|stuck|paused> <note>. Leave empty. -->
