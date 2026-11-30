# Module: media evidence

For repositories whose tasks need screenshots or video. The repository's `.ai/PROJECT.md` names its capture tool and any media limits (`MEDIA.md`, `STORAGE.md`).

## Capture
- Before capture, inspect the actual target window and region. Covering, stale or ambiguous windows block capture.
- Each screenshot or video record identifies its scenario, capture commit, dirty state, engine version, display/region and retrieval link. Video records add duration, timestamps inspected and audio status.
- Keep the original recording. Extracted frames are supplementary. Capture commit and packaging commit are distinct.
- Inspect the standalone screenshot, the opening of the video and a timestamped timeline before publishing. A successful upload or sampled frames do not prove the whole clip is correct.

## Storage
- Screenshots and video go in a draft GitHub release of the task's repository: storage, not a deployment. Use one release per PR, tagged `evidence-<issue number>-<slug>` (e.g. `evidence-624-camp-contrast`). Create it with `gh release create <tag> --draft`, then add files with `gh release upload`.
- Link `https://github.com/<owner>/<repo>/releases/tag/<tag>` in the PR's Evidence table. `scripts/review.sh` downloads the media from that link for Codex.
- Do not commit media to Git. Do not paste media into PR or Issue comments: `review.sh` cannot download `github.com/user-attachments`. Small text records (manifests, logs, hashes) may go in the PR.
- Starting the task authorizes creating its draft release, uploading the evidence, downloading it independently and checking its SHA-256. Never overwrite an uploaded asset (use a new release instead) and never publish an evidence release.

## Review of media
- Gemini may give an optional second opinion on screenshots, recordings, animation, renders, visual consistency or audio. It is never required for acceptance, and the owner keeps authority over feel, fun and final visual acceptance. Unverified (checked 2026-11-30 against the Antigravity CLI docs, https://antigravity.google/docs/cli/headless.md and /reference.md): they document no image, video or audio file input for headless `agy`, so do not rely on Gemini for media.
- Before promising visual review, retrieve and actually render one relevant repository image. GitHub metadata or base64 text is not proof that images can be viewed. For base64 file responses, strip whitespace before decoding.
- Check original-video retrieval separately: download, verify manifest hashes, decode and inspect frames. Report sampled frames as sampled, never as continuous review.
- If no route works after checking the session's tools, report the exact missing capability once. Do not make manual screenshot attachment the default.
