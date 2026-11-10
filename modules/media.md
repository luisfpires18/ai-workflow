# Module: media evidence

For repositories whose tasks need screenshots or video. The repository's `.ai/PROJECT.md` names its capture tool, storage location and any media limits (`MEDIA.md`, `STORAGE.md`).

## Capture
- Before capture, inspect the actual target window and region. Covering, stale or ambiguous windows block capture.
- Each screenshot or video record identifies its scenario, capture commit, dirty state, engine version, display/region and retrieval link. Video records add duration, timestamps inspected and audio status.
- Keep the original recording. Extracted frames are supplementary. Capture commit and packaging commit are distinct.
- Inspect the standalone screenshot, the opening of the video and a timestamped timeline before publishing. A successful upload or sampled frames do not prove the whole clip is correct.

## Storage
- Evidence goes only where the Issue or `.ai/PROJECT.md` says: the PR, the repository, or a private draft GitHub release (storage, not a deployment).
- If the Issue requires a private draft release, starting the task authorizes uploading the evidence, downloading it independently and checking its SHA-256. Do not create optional releases outside the Issue's scope.

## Review of media
- Before promising visual review, retrieve and actually render one relevant repository image. GitHub metadata or base64 text is not proof that images can be viewed. For base64 file responses, strip whitespace before decoding.
- Check original-video retrieval separately: download, verify manifest hashes, decode and inspect frames. Report sampled frames as sampled, never as continuous review.
- If no route works after checking the session's tools, report the exact missing capability once. Do not make manual screenshot attachment the default.
