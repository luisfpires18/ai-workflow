# Module: Audio

For game repositories that ship sound. Commands are the ai-toolkits `audio/cli.py`, checked against tag `audio-v0.2.0`; its `audio/README.md` and `audio/API.md` have the options. Pin it in `Tools/.audio-toolkit/` as `modules/blender.md` "Pinned toolkit copies" says, and run every command from the game repository root. It needs `ffmpeg` and `ffprobe` on PATH. Images follow `modules/image.md`; 3D follows `modules/assets.md`.

## Provider
The owner picks the provider per category: `music`, `sfx`, `voice`, `ambience`. Set it as `audio_provider:` in `.ai/PROJECT.md`, a Milestone or an Issue, either one name for every category (`audio_provider: elevenlabs`) or a map (`audio_provider: {music: lyria, sfx: elevenlabs, voice: elevenlabs, ambience: elevenlabs}`). Each category resolves on its own, and the most specific wins: Issue over Milestone over PROJECT.
- The agent never picks or switches provider. There is no toolkit default, no fallback and no provider order.
- An unset category prints `FAIL: no audio_provider for <category>`. Stop that job and ask the owner.
- Copy the Issue's and Milestone's values into the job as `"issue": {...}` and `"milestone": {...}`; `plan` reads them from there.

## Commercial use
Every Weapons of Order game is a commercial project, also during development: its `.ai/PROJECT.md` says `commercial: true` (a missing line counts as `true`). `licence_routes:` names the owner's account route per provider, for example `licence_routes: elevenlabs/api/creator, meshy/pro`. The toolkit's `common/licences.json` says, per route, whether commercial use is `allowed`, `refused` or `unknown`.
- Only the owner adds `owner_approved: YYYY-MM-DD` to a route. The agent never edits `common/licences.json`.
- In a commercial project a route that is not both `allowed` and `owner_approved` prints `FAIL: licence: ...` before any provider call, copy or registry row.
- `unknown` blocks production use only: generating for the game or importing into it. Implementation, tests and examples run outside a project and are not blocked.
- `python Tools/.audio-toolkit/audio/cli.py licence <provider> [--route R]` shows the verdict for this repository.

## Budget and spend
- **Approved budget, not per-asset approval.** The owner approves a budget on the Issue or the Milestone: `{"approved": "YYYY-MM-DD", "credits": N}` (or `"eur": N`). Put it in the job's `issue` or `milestone` block. Inside it no per-asset approval is asked; without it `plan` prints `WAIT: no approved task or milestone budget ...` and nothing is called.
- **Subscription first.** Subscription allowances are the preferred route. The owner writes them to `allowances.json` (for example `{"elevenlabs": 121000}`); a call that would pass the allowance, or no allowance at all, FAILs. A consumer plan never counts as API usage.
- **API billing only on the owner's word.** API-billed routes (both Lyria API routes) stay off until the owner writes the route and a date to `${AI_TOOLKITS_STATE:-~/.ai-toolkits}/billing.json`. Until then `FAIL: api billing not authorized: ...`. The agent never writes that file.
- Never buy credits, enable overage, start a trial or change a plan. A FAIL `over budget`, `unpriced` or allowance stops that job: tell the owner.
- Spend, allowances and euro figures come from `python Tools/.audio-toolkit/audio/cli.py usage`. This module sets no budget amounts.

## Produce one sound
1. **Job.** Write `job.json`: `name`, `category`, `prompt`, `model`, the `issue` and `milestone` blocks, and `"loop": true` for a looping track. The toolkit README has an example.
2. **Run.** `python Tools/.audio-toolkit/audio/cli.py produce <job.json> --dest <dir> --registry assets.md` runs plan, generate, import, process, validate and provenance, and writes `report.json`. Without an approved budget it stops after `plan` with `WAIT: <reason>`, exit 0 and no call.
3. **Step by step**, when needed: `plan <job.json>` writes `plan.json` and never calls a provider; `generate <plan.json> --dest <dir>` runs a READY plan only (one call, one ledger line, import with provenance).

## Handoff and import
- **Handoff.** A consumer-app route (`lyria/gemini-app`) is never automated: `plan` and `produce` print `WAIT: handoff: ...`. Post a handoff on the task. The owner makes the file in the app and downloads it.
- **Import.** `python Tools/.audio-toolkit/audio/cli.py import <file> --source <provider> --licence "<terms>" [--route R] --dest <dir> --registry assets.md` copies a file made elsewhere (an app, a recording) and writes `<name>.provenance.json` and an `assets.md` row. An empty or `unknown` licence stops it.
- **Back into produce.** Add the file to the job as `"input": {"file": ..., "source": ..., "licence": ..., "route": ...}` and run `produce` again: plan and generate are skipped, nothing is spent, and the file is processed and checked the same way.

## Make a file game-ready
- `python Tools/.audio-toolkit/audio/cli.py process <file> --profile <sfx|ui|voice|music|music_loop|ambience> --out <dir>` trims, fades and normalises loudness into a new file. It never changes the original and refuses to overwrite. `music_loop` takes `--bpm` and `--bars`.
- `python Tools/.audio-toolkit/audio/cli.py validate <file or dir> --profile <profile>` checks loudness, peak, duration, rate, channels, format and silence.
- `python Tools/.audio-toolkit/audio/cli.py provenance <dir>` fails on any audio file without a record, or one whose route is no longer allowed. Run it before review.
