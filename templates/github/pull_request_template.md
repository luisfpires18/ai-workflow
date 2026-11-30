<!-- Source: luisfpires18/ai-workflow templates/github/. Rules: WORKFLOW.md "Evidence and handoff" and "Review".
Fill every line; write None where nothing applies. No closing keywords (Fixes, Closes): the Issue closes at close-out. -->
Issue: #<n>, or None (owner request: "<quote>")
Tier: <Small | Standard | Large>
Risk: <Low | Medium | High> (<reason, e.g. touches save data>)
Tested commit: <sha>

## Done
- <what changed and why, one line each>

## Not done
- <in-scope work left, with the reason; or None>

## Acceptance criteria
<!-- Copy each box from the Issue. Tick only what a check below proves; leave the rest unticked with the reason. -->
- [ ] <criterion> (proof: <check or evidence row>)

## Checks
<!-- How: executed, reported, code inspection, image-inspected or video-sampled. Never list a check that did not run. -->
| Command or check | Result | How |
|---|---|---|
| `<exact command>` | <pass or fail, key output> | executed |

## Evidence
<!-- Screenshots and video: a draft release of this repository, linked here (ai-workflow modules/media.md). Never committed or pasted into comments. -->
| Scenario | File, link or release tag | Environment |
|---|---|---|
| <scenario> | https://github.com/<owner>/<repo>/releases/tag/evidence-<issue>-<slug> | <browser, device, build> |

## Deferred to milestone end
- <checks .ai/PROJECT.md defers; or None>

## Known limits
- <or None>

## Review
Codex: <not required (rule n) | plan and code | code>. Verdict: <pending | ACCEPTED | NEED CHANGES round n | DECLINED>

## Owner decision needed
- <or None>
