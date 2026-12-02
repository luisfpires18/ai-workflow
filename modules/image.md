# Module: Image

For game repositories with 2D art (sprites, icons, UI, sheets, entity pictures). Commands are the ai-toolkits `image/cli.py`, checked against tag `image-v0.2.0`; its `image/README.md` and `image/API.md` have the options. Pin it in `Tools/.image-toolkit/` as `modules/blender.md` "Pinned toolkit copies" says, install Pillow from `Tools/.image-toolkit/image/requirements.txt`, and run every command from the game repository root. Entity art and LorEvolve follow `modules/assets.md`.

## Provider
The owner picks `image_provider`: `openai`, `gemini` or `import` (made elsewhere; the job's `route` names the licence route). Set it as `image_provider:` in `.ai/PROJECT.md`, a Milestone or an Issue. The most specific wins: Issue over Milestone over PROJECT. Copy the Issue's and Milestone's values into the job's `issue` and `milestone` blocks.
- The agent never picks or switches provider. There is no toolkit default, no fallback and no provider order.
- With none set, `handoff` FAILs. Stop and ask the owner.

## Commercial use and spend
The rules in `modules/audio.md` "Commercial use" apply: `commercial:` and `licence_routes:` in `.ai/PROJECT.md`, verdicts from `common/licences.json`, `owner_approved` set only by the owner. `handoff` and `import` run the check. Unknown commercial permission blocks production use only (importing into the game), not implementation or tests.
- Images are made in the owner's own authorized tool, with the subscription allowance preferred. The toolkit never calls an image API.
- The agent never makes an API-billed image call. An API route (`openai/api`, `gemini/api`) is used only when the owner authorizes it, and the owner makes that call.
- Never buy credits, start a trial or change a plan.
- `python Tools/.image-toolkit/image/cli.py licence <provider> [--route R]` shows the verdict for this repository.

## Handoff, import, export
1. **Handoff.** Write `job.json` (prompt, references, size, style notes, target, model, subscription, route, `issue` and `milestone` blocks) and run `python Tools/.image-toolkit/image/cli.py handoff <job.json>`. It writes `request.json`, prints `WAIT: make the image in <tool> from <request.json> ...` and exits 0. Post a handoff on the task.
2. **Make.** The owner makes the image from `request.json`. With `image_provider: openai` on a ChatGPT plan, Codex may make it instead (`codex exec -s workspace-write`, built-in image generation, see `modules/assets.md`).
3. **Import.** `python Tools/.image-toolkit/image/cli.py import <file> --request <request.json>` copies it to the target and writes `<target>.provenance.json` (prompt, references by hash, provider, tool, model, subscription, route, licence verdict). It refuses a file with no request.
4. **Fit and check.** `fit <file> --size WxH --out <dir>` (`--filter nearest` for pixel art; `--trim --pad --pivot bottom` for units), `check <file>` and `sheet-check <sheet> --frame WxH`.
5. **Consistency.** `consistency <dir> --reference <approved set>` checks size, pivot, alpha, palette and outline against approved sprites. Style fit, readability and appeal are listed under `owner_review` with no verdict: the owner judges them at milestone end.
6. **Export.** `export <file> --source <imported original> --entry <id> --out <dir>` (or `--proposal <id> --change <id>`) writes the picture, its provenance record and `<file>.lorevolve.json` for LorEvolve's `propose_entry_image`. The toolkit never uploads; upload follows `modules/assets.md` "Picture upload".
7. **Provenance.** `python Tools/.image-toolkit/image/cli.py provenance <dir>` FAILs on any image without a record. Run it before review.

Steps 4 to 7 are all `python Tools/.image-toolkit/image/cli.py <command>`.
