#!/usr/bin/env bash
# One Claude session per repository folder. Run from the repository root.
#   session.sh claim <id>    take the folder (exit 3 if another live session holds it)
#   session.sh check <id>    exit 0 if <id> holds it, 3 otherwise
#   session.sh release <id>  give it back
# A lock older than STALE seconds is treated as abandoned. Claims and checks refresh it.
set -euo pipefail

cmd=${1:?usage: session.sh claim|check|release <id>}
id=${2:?usage: session.sh claim|check|release <id>}
lock=.ai/tmp/session.lock
STALE=7200

mkdir -p .ai/tmp
holder="" age=0
if [ -f "$lock" ]; then
  holder=$(cut -d' ' -f1 "$lock")
  age=$(( $(date +%s) - $(cut -d' ' -f2 "$lock") ))
fi
live() { [ -n "$holder" ] && [ "$holder" != "$id" ] && [ "$age" -lt "$STALE" ]; }
stamp() { echo "$id $(date +%s) $(git branch --show-current 2>/dev/null)" > "$lock"; }

case "$cmd" in
  claim)
    if live; then echo "BUSY: session $holder holds this folder (active ${age}s ago). Do not switch branches or run reviews here."; exit 3; fi
    stamp; echo "CLAIMED by $id" ;;
  check)
    if [ "$holder" = "$id" ]; then stamp; echo "OK"; exit 0; fi
    if live; then echo "BUSY: session $holder holds this folder."; exit 3; fi
    stamp; echo "CLAIMED by $id (previous lock was free or stale)" ;;
  release)
    [ "$holder" = "$id" ] && rm -f "$lock"; echo "RELEASED" ;;
  *) echo "unknown command $cmd" >&2; exit 2 ;;
esac
