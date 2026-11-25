# Kit: backend

Rules for the builder in this project, on top of `builder.md`.

- Tests and manual checks use local or in-memory services only. Never call
  production APIs, databases or queues, and never write real data.
- Schema migrations, new dependencies and config for deploys are allowed only when
  the spec asks for them; list each one in build.md so the approver sees it.
- Record evidence as commands and their output (requests with `curl`, test runs).
