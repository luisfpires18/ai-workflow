"""Close-out session for scripts/milestone-loop.py: prompt, verdict, and the hold that outlives a restart."""

import json
import re

from milestone_launch import LOCK, log_tail, pend, session, unregistered
from milestone_state import add_lines, api, now, parse_tasks, run_log

HOLD = "close-out unverified"
CLOSEOUT = ("All tasks in Milestone {t!r} are closed. Run close-out (WORKFLOW.md): full check and .ai/PROJECT.md Milestone checks. "
            "Open a template fix Issue in this Milestone and add it to ## Tasks for each defect (do not fix here); if clean, append ## Run summary. "
            + LOCK + " Finish with one line: `CLOSEOUT: CLEAN` or `CLOSEOUT: DEFECTS`.")


def verdict(result):
    """CLEAN or DEFECTS when the final line is that verdict and the other appears nowhere, else None."""
    text = str(result).strip()
    for word, other in (("CLEAN", "DEFECTS"), ("DEFECTS", "CLEAN")):
        if text.splitlines()[-1:] == [f"CLOSEOUT: {word}"] and f"CLOSEOUT: {other}" not in text:
            return word
    return None


def held(desc):
    """True while the Run log holds a close-out that never produced a valid result."""
    return any(re.match(rf"- \S+ {HOLD}:", ln) for ln in run_log(desc))


def close_out(run, repo, ms, title, tasks, env, n):
    """Run close-out n. Returns (verdict, why the run must stop or None, tokens, cost in USD)."""
    # logged before the session: whatever it adds to ## Tasks cannot run, even after a restart, unless the result is valid
    hold = f"- {now()} {HOLD}: close-out {n} has no valid result; check ## Tasks, then delete this line"
    add_lines(run, repo, ms, "Run log", [hold])
    sid, pending = pend(run, repo, ms, f"close-out {n}")
    data, tokens, cost, sid, ok = session(run, CLOSEOUT.format(t=title), f"{title} close-out {n}", env, sid)
    found = verdict(data.get("result")) if ok else None
    tail = log_tail(run, sid, data, env)
    word = "" if ok else " failed"
    add_lines(run, repo, ms, "Run log", [f"- {now()} close-out {n}{word} ({tokens} tok)" + tail], drop=pending)
    print(f"milestone-loop: close-out {n}{word}")
    after = parse_tasks(json.loads(api(run, f"repos/{repo}/milestones/{ms}")).get("description") or "")
    kept = all(t in after for t in tasks)  # every earlier task stays, unchanged
    added = {t[0] for t in after} - {t[0] for t in tasks}  # parsed task lines only
    # DEFECTS must come with fix tasks, CLEAN without any; anything else is not a result
    good = kept and ((found == "DEFECTS" and added) or (found == "CLEAN" and not added))
    if good:
        add_lines(run, repo, ms, "Run log", [], drop=hold)
    return found, (None if good else "close-out failed") or unregistered(tail), tokens, cost
