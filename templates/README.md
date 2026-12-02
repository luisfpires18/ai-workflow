# Templates

## Shared templates (single source here; repos keep no copy)
| File | Purpose | Served by |
|---|---|---|
| `github/ISSUE_TEMPLATE/task.yml` | Task Issue form (labels must match `ROADMAP.md` and `scripts/issue-lint.py`) | GitHub (`luisfpires18/.github`) |
| `github/ISSUE_TEMPLATE/config.yml` | Disables blank Issues | GitHub (`luisfpires18/.github`) |
| `github/pull_request_template.md` | PR report body (`WORKFLOW.md`) | GitHub (`luisfpires18/.github`) |
| `MILESTONE.md` | GitHub Milestone description | Pasted or via `scripts/roadmap.py` |
| `licences/assets/ASSET_RECORD_TEMPLATE.md` | Asset licence record | Read from here |

`publish-templates` mirrors `github/` into `luisfpires18/.github/.github` on push. GitHub uses that mirror as the default for all account repos (including private ones) unless a repo keeps its own `.github/ISSUE_TEMPLATE/` or PR template — delete local copies so updates apply.

Change `task.yml` labels only together with `ROADMAP.md` and `scripts/issue-lint.py` (enforced by `issue-lint.py --test`). Each repo needs the `agent-ready` label (`scripts/roadmap.py --create` creates it).

## Starter files (copied once by `scripts/adopt.sh`)
Each repo owns its copy: `CLAUDE.md`, `.ai/PROJECT.md`, `.ai/STATE.md`, `.ai/checks.sh`, `assets.md`, `licences/assets/README.md`.
