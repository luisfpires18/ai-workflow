# Kit: web

Rules for the builder in this project, on top of `builder.md`.

- Check every UI change in a real browser with `playwright-cli` (or `npx playwright cli`).
  Pass `-s=<job-id>-builder` on every call so other jobs never drive your browser.
- Save screenshots as evidence in `<job folder>/round-<N>/evidence/`, at desktop
  (`playwright-cli -s=<job-id>-builder resize 1280 800`) and phone width (`resize 390 844`):
  `playwright-cli -s=<job-id>-builder screenshot --filename=<job folder>/round-<N>/evidence/<page>-desktop.png`.
  List each file next to the criterion it proves in build.md. Codex views them.
- Close the browser when done: `playwright-cli -s=<job-id>-builder close`.
- If the browser cannot run, say why in build.md under Validation.
