#!/usr/bin/env bash
# The repo's checks (asset kit). Exit 0 only when the branch is fit to review.
#
# The gate runs this script from the main checkout with the job's worktree as
# the working directory, and separately fails any new asset without a licence
# record in licences/assets/records/ (config.json licence_records).
# Keep it non-interactive and silent.
#
# Replace the two lines at the bottom with the ai-toolkits checks this project
# uses (arguments are in ai-toolkits API.md), e.g.:
#
#   ai-toolkits asset validate <args from API.md>
#   ai-toolkits engine smoke <args from API.md>
set -euo pipefail

echo "factory/checks.sh has no checks yet. Add the ai-toolkits validate and smoke commands." >&2
exit 1
