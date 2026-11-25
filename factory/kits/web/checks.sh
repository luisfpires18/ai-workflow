#!/usr/bin/env bash
# The repo's checks (web kit). Exit 0 only when the branch is fit to review.
#
# The gate runs this script from the main checkout with the job's worktree as
# the working directory. Keep it fast, deterministic and non-interactive: no
# watch modes, no prompts, nothing that rewrites files (no --fix, no -u).
# Adjust to the project's package manager and scripts (package.json).
set -euo pipefail

npm ci --prefer-offline --no-audit --no-fund
npm run lint --if-present
npm run typecheck --if-present
CI=1 npm run test --if-present
npm run build --if-present
