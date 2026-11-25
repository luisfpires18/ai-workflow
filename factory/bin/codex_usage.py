"""Codex plan usage from the newest Codex session log (ported from scripts/review.sh --usage).

pause_reason() is the 97%-of-weekly-limit pause: at or above config.json
`codex.pause_week_percent`, the factory starts no new job until the reset.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path


def usage():
    """{'five_h': %, 'week': %, 'resets_at': epoch or None}, or None when no log has limits."""
    sessions = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "sessions"
    logs = sorted(sessions.rglob("rollout-*.jsonl"), key=lambda p: p.stat().st_mtime) if sessions.exists() else []
    if not logs:
        return None
    limits = None
    with logs[-1].open(encoding="utf-8") as f:
        for line in f:
            if '"rate_limits"' in line:
                limits = json.loads(line).get("payload", {}).get("rate_limits") or limits
    if not limits:
        return None
    p, s = limits.get("primary") or {}, limits.get("secondary") or {}
    return {"five_h": p.get("used_percent"), "week": s.get("used_percent"), "resets_at": s.get("resets_at")}


def resets(u):
    if not u or not u.get("resets_at"):
        return "unknown"
    return datetime.fromtimestamp(u["resets_at"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def describe(u):
    if not u:
        return "CODEX USAGE: unknown (no Codex session log yet)"
    pct = lambda v: "?" if v is None else f"{v:.0f}%"
    return f"CODEX USAGE: 5h {pct(u['five_h'])}, week {pct(u['week'])}\nCODEX WEEK RESETS: {resets(u)}"


def pause_reason(config, u=None):
    """Why new jobs must wait, or None. Usage refreshes only after a Codex run."""
    limit = (config.get("codex") or {}).get("pause_week_percent")
    u = usage() if u is None else u
    if limit is None or not u or u.get("week") is None or u["week"] < limit:
        return None
    return f"Codex is at {u['week']:.0f}% of its weekly limit (pause at {limit}%); it resets {resets(u)}"
