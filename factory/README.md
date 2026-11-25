# Software factory

A kit that turns GitHub Issues labeled `factory` into merged pull requests. Run
`/factory run` in Claude Code: a script checks each Issue against the task
template, an intake agent decides whether to build it, then a spec writer,
a builder, the repo's own checks, routed Claude reviewers plus a Codex
reviewer, and an approver take it to a PR that closes the Issue.

## Credit and licence

Ported from ZazenCodes'
[software-factory-claude-code-v2](https://github.com/zazencodes/zazencodes-season-3/tree/main/src/software-factory-claude-code-v2)
in `zazencodes/zazencodes-season-3`. Its design notes (`DESIGN.md` there)
explain the pipeline, the guardrails and why each stage is a script or an
agent. The original is GPL-3.0, so this kit is too: see [`LICENSE`](LICENSE).
Changes from the original are listed below.

## Install in a repository

```bash
bash factory/install.sh luisfpires18/<repo> <web|game|backend|asset>
```

It clones the repo, copies the kit onto a `chore/adopt-factory` branch, writes
`factory/config.json` from the shared defaults plus the kind's `kit.json`,
creates the three `factory` labels and opens a draft PR. It never overwrites
an existing file; the PR lists what it skipped and what is left to do (real
checks in `factory/checks.sh`, the AGENTS.md or CLAUDE.md section, tailored
reviewer checklists).

## Layout

| Path | Holds |
|---|---|
| `skill/SKILL.md` | The `/factory` orchestrator skill (installed to `.claude/skills/factory/`) |
| `agents/` | intake, spec-writer, builder, reviewer-code, -security, -ux, -ui, approver (installed to `.claude/agents/`) |
| `bin/job` | The only writer of `job.json`; `factory_*.py` hold its state, transitions, queue and cost code |
| `bin/gate`, `bin/route` | The checks gate and the reviewer routing |
| `bin/issue-lint` | Template check and intake model choice |
| `bin/review-codex` | The Codex reviewer and the weekly-usage pause |
| `config.json` | Shared defaults; the installer merges the kind's `kit.json` over them |
| `kits/<kind>/` | `checks.sh` template, `kit.md` builder rules, `kit.json` (concurrency and reviewers) |
| `dashboard.*` | Read-only board: `cd factory && python -m http.server`, then open `/dashboard.html` |

## What changed from the original

- **Template lint before intake.** `bin/issue-lint` checks the title
  `[<PREFIX>-<NNN>] ...`, `**Type:**`, `**Size:**`, `**Dependency:**`, a GitHub
  Milestone, and the Goal, Scope (In and Out of scope), Acceptance criteria and
  Verification sections (the TASK block in `ROADMAP.md`). On a failure the job
  goes to `needs-info` with the missing parts listed on the Issue.
- **Intake model by rule.** Fable when the Issue is Size Large, Type
  Investigation/plan only, has 3 or more dependencies, or names a risk keyword
  in scope; otherwise Opus. The rule is `intake_routing` in `config.json`.
- **Codex reviews every round** next to the Claude reviewers (`bin/review-codex`,
  adapted from `scripts/review.sh`: read-only, model from `config.json`). Its
  ACCEPTED maps to `VERDICT: PASS`; NEED CHANGES and DECLINED map to
  `VERDICT: CHANGES`. At 97% of the weekly Codex limit no new job starts until the reset.
- **`max_rounds` is 5.**
- **Kits per project kind.** Concurrency 3 for web and backend, 1 for game and
  asset. Games run silent, close only their own editor and use
  `scripts/blender.sh`. Web saves `playwright-cli` screenshots as evidence.
  Assets go through `ai-toolkits` commands, and the gate fails any new asset
  without a licence record.
- **Queue order.** Issues in a Milestone run in the order of its
  `## Tasks` list (`templates/MILESTONE.md`), the rest by number. A new Issue
  waits while a dependency is still open.
- **Owner-only actions** (scope changes, production deploys and releases, repo
  settings, deleting branches, releases or evidence) are listed in the skill and
  the approver. Merges may deploy to dev or staging.
- **Issues from the template only**, created with
  `scripts/roadmap.py <file> --create --label factory`. The `factory` label is the trigger.
- `playwright-cli` replaces `agent-browser`; the scripts also run on Windows
  (file lock, UTF-8 mode, posix job-folder paths for cost).

## Self-tests

```bash
python factory/bin/issue-lint --test
python factory/bin/route --test
python factory/bin/gate --test
python factory/bin/job --test
```
