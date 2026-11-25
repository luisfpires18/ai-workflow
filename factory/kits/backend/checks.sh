#!/usr/bin/env bash
# The repo's checks (backend kit). Exit 0 only when the branch is fit to review.
#
# The gate runs this script from the main checkout with the job's worktree as
# the working directory. Keep it fast, deterministic and non-interactive: no
# watch modes, no prompts, nothing that rewrites files. Never touch real
# services or production data: tests use local or in-memory stores only.
#
# Replace the two lines at the bottom with this project's commands, e.g.:
#
#   python -m pip install -q -r requirements.txt && python -m pytest -q
#   dotnet build --nologo -warnaserror && dotnet test --nologo
#   go vet ./... && go test ./...
set -euo pipefail

echo "factory/checks.sh has no checks yet. Add this repo's test, lint, typecheck and build commands." >&2
exit 1
