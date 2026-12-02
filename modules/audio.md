# Module: Audio

For game repos with sound. Run commands from repo root via pinned `Tools/.audio-toolkit/audio/cli.py` (`audio-v0.2.0`; pinning: `modules/blender.md`, options: `audio/README.md`, `audio/API.md`). Requires `ffmpeg` and `ffprobe` on PATH.

## Provider
`audio_provider:` per category (`music`, `sfx`, `voice`, `ambience`) — single name (`elevenlabs`) or map (`{music: lyria, sfx: elevenlabs, ...}`). Precedence per category: Issue > Milestone > `.ai/PROJECT.md`. Copy Issue/Milestone values into job's `issue` and `milestone` blocks.
- Agent never picks or switches provider (no default or fallback). Unset category prints `FAIL: no audio_provider for <category>` -> stop and ask owner.

## Commercial use
`commercial: true` (default if omitted; true for all Weapons of Order games even in dev) and `licence_routes:` (e.g. `elevenlabs/api/creator, meshy/pro`) live in `.ai/PROJECT.md`. Verdicts (`allowed`, `refused`, `unknown`) come from `common/licences.json`.
- Only the owner sets `owner_approved: YYYY-MM-DD`; agent never edits `common/licences.json`.
- Commercial projects block production generation/import unless the route is both `allowed` and `owner_approved` (`FAIL: licence: ...`). `unknown` does not block tests/examples outside a project.
- Check: `python Tools/.audio-toolkit/audio/cli.py licence <provider> [--route R]`.

## Budget & spend
- **Approved budget:** owner sets `{"approved": "YYYY-MM-DD", "credits": N}` (or `"eur": N`) on the Issue or Milestone (copied into job's `issue`/`milestone` block). No per-asset prompts inside budget; missing budget prints `WAIT:` with no call.
- **Subscription first:** owner records allowances in `allowances.json` (e.g. `{"elevenlabs": 121000}`); exceeding or missing allowance FAILs. Consumer plans do not count as API usage.
- **API billing:** Lyria API routes stay off until owner authorizes them in `${AI_TOOLKITS_STATE:-~/.ai-toolkits}/billing.json` (agent never writes it).
- Never buy credits, enable overage, start trials, or change plans. On `FAIL` (`over budget`, `unpriced`, allowance), stop and tell owner. Check spend via `audio/cli.py usage`.

## Produce, handoff & process
All commands: `python Tools/.audio-toolkit/audio/cli.py <cmd>`.
1. **Produce:** write `job.json` (`name`, `category`, `prompt`, `model`, `issue`, `milestone`, optional `"loop": true`), run `produce <job.json> --dest <dir> --registry assets.md` (plan -> generate -> import -> process -> validate -> provenance -> `report.json`; stops with `WAIT:` exit 0 if unbudgeted). Stepwise: `plan <job.json>`, then `generate <plan.json> --dest <dir>`.
2. **Handoff & import:** consumer routes (e.g. `lyria/gemini-app`) print `WAIT: handoff: ...` -> post handoff; owner downloads file -> `import <file> --source <provider> --licence "<terms>" [--route R] --dest <dir> --registry assets.md` (writes `<name>.provenance.json` + `assets.md`; refuses empty/`unknown` licence). Feed imported file back into `job.json` as `"input": {"file": "...", "source": "...", "licence": "...", "route": "..."}` and rerun `produce` (skips generate, zero spend).
3. **Process & verify:**
   - `process <file> --profile <sfx|ui|voice|music|music_loop|ambience> --out <dir>` (never modifies original or overwrites; `music_loop` takes `--bpm`, `--bars`).
   - `validate <file|dir> --profile <profile>` (loudness, peak, duration, rate, channels, format, silence).
   - `provenance <dir>` before review (fails on unrecorded files or disallowed routes).
