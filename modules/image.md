# Module: Image

For game repos with 2D art (sprites, icons, UI, sheets, entity pictures). Run commands from repo root via pinned `Tools/.image-toolkit/image/cli.py` (`image-v0.2.0`; pinning: `modules/blender.md`, Pillow via `image/requirements.txt`, options: `image/README.md`, `image/API.md`). Entity art & LorEvolve: `modules/assets.md`.

## Provider, licence & spend
- **Provider (`image_provider:`):** `openai`, `gemini`, or `import` (made elsewhere; job `route` names licence route). Precedence: Issue > Milestone > `.ai/PROJECT.md` (copy into job `issue`/`milestone` blocks). No default/fallback; unset fails `handoff` -> ask owner.
- **Commercial use:** same rules as `modules/audio.md` (`commercial:`, `licence_routes:`, `common/licences.json`, owner-only `owner_approved`; check via `image/cli.py licence <provider> [--route R]`). Checked by `handoff` and `import`.
- **Spend:** toolkit never calls image APIs. Owner generates in their authorized tool (subscription preferred; API routes `openai/api`, `gemini/api` only by owner). Never buy credits, start trials, or change plans.

## Flow (`python Tools/.image-toolkit/image/cli.py <cmd>`)
1. **Handoff:** write `job.json` (prompt, references, size, style notes, target, model, subscription, route, `issue`, `milestone`) -> `handoff <job.json>` writes `request.json`, prints `WAIT:` (exit 0). Post handoff.
2. **Generate:** owner creates image from `request.json` (with `openai` on ChatGPT plan, Codex may run `codex exec -s workspace-write`).
3. **Import:** `import <file> --request <request.json>` copies to target and writes `<target>.provenance.json` (refuses without request).
4. **Fit & check:** `fit <file> --size WxH --out <dir>` (`--filter nearest` for pixel art; `--trim --pad --pivot bottom` for units), `check <file>`, `sheet-check <sheet> --frame WxH`.
5. **Consistency:** `consistency <dir> --reference <approved set>` checks technical metrics; `owner_review` items (style, readability, appeal) go to milestone end.
6. **Export (LorEvolve):** `export <file> --source <imported> --entry <id> --out <dir>` (or `--proposal <id> --change <id>`) writes picture, provenance, and `<file>.lorevolve.json` for `propose_entry_image`. Upload per `modules/assets.md`.
7. **Provenance:** `provenance <dir>` before review (fails on any unrecorded image).
