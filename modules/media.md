# Module: Media evidence

For repos needing screenshots or video. `.ai/PROJECT.md` names the capture tool and media limits (`MEDIA.md`, `STORAGE.md`).

## Capture
- Inspect the target window and region first; occluded, stale, or ambiguous windows block capture.
- Every record states scenario, capture commit, dirty state, engine version, display/region, and retrieval link (video adds duration, inspected timestamps, audio status).
- Keep original recordings (extracted frames are supplementary); keep capture commit separate from packaging commit.
- Inspect the screenshot, video opening, and a timestamped timeline before publishing; upload success or sampled frames never prove a whole clip.

## Storage
- Store media in a draft GitHub release on the repo (one per PR, tag `evidence-<issue>-<slug>`): `gh release create <tag> --draft`, then `gh release upload`.
- Link `https://github.com/<owner>/<repo>/releases/tag/<tag>` in the PR Evidence table (`scripts/review.sh` downloads from it).
- Never commit media to Git or paste into comments (`review.sh` cannot fetch `user-attachments`). Small text manifests/logs/hashes may go in the PR.
- Task start authorizes creating the draft release, uploading, downloading back, and verifying SHA-256. Never overwrite an uploaded asset (make a new release) and never publish an evidence release.

## Media review
- Headless `agy` has no media input; do not rely on Gemini for media. Owner holds final visual, feel, and fun acceptance.
- Before claiming visual review, retrieve and render a relevant image (metadata or raw base64 is not visual inspection; strip whitespace before base64 decoding).
- Verify original videos separately (download, check manifest hashes, decode, inspect frames; report as `video-sampled`, never continuous).
- If no visual route works, report the missing capability once; do not default to asking the owner to attach screenshots.
