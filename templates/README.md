# Templates

Two kinds of file live here.

## Shared templates: one copy, here
Repositories never keep a copy of these. Edit them here only.

| File | Used for | Served by |
|---|---|---|
| `github/ISSUE_TEMPLATE/task.yml` | Task Issue form. Its field labels are the `###` headings of the TASK block in `ROADMAP.md` and what `scripts/issue-lint.py` reads. | GitHub, from `luisfpires18/.github` |
| `github/ISSUE_TEMPLATE/config.yml` | Turns off blank Issues, so every Issue comes from the form. | GitHub, from `luisfpires18/.github` |
| `github/pull_request_template.md` | PR body: the report in `WORKFLOW.md` "Evidence and handoff" and "Review". | GitHub, from `luisfpires18/.github` |
| `MILESTONE.md` | A GitHub Milestone's description. | Pasted by hand or written by `scripts/roadmap.py` |
| `licences/assets/ASSET_RECORD_TEMPLATE.md` | One asset licence record. | Read from here when adding a record |

How the GitHub templates reach every repository: the `publish-templates` workflow copies `github/` into the `.github` folder of the public repository `luisfpires18/.github` on every push to main. GitHub uses those files as the default Issue and PR templates for every repository of the account, private ones included, unless a repository has its own `.github/ISSUE_TEMPLATE/` folder or PR template. So a repository with its own copy silently stops getting updates: delete it.

Change a field label in `task.yml` only together with `ROADMAP.md` and `scripts/issue-lint.py`. Its self-test fails when they drift apart. A label the form sets (`agent-ready`) must exist in each repository; `scripts/roadmap.py --create` makes it.

## Starter files: copied once by `scripts/adopt.sh`
Each repository fills these in and owns its copy: `CLAUDE.md`, `.ai/PROJECT.md`, `.ai/STATE.md`, `.ai/checks.sh`, `assets.md`, `licences/assets/README.md`.
