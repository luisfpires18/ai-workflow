"""Jarvis summary: one spoken sentence per Claude Code project active in the last few hours.

Reads transcripts in ~/.claude/projects and condenses them with a bare `claude -p` call
(~1k input tokens). Falls back to session titles if that fails. Used by jarvis-listen.py.

  python scripts/jarvis-summary.py          print the summary
  python scripts/jarvis-summary.py --test   self-check, no network
"""
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path

_spec = importlib.util.spec_from_file_location("jarvis_hook", Path(__file__).with_name("jarvis-hook.py"))
hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hook)

PROJECTS = Path.home() / ".claude" / "projects"


def config():
    return json.loads(hook.CONFIG.read_text(encoding="utf-8"))


def log(msg):
    """Append to jarvis.log in the audio cache folder (pythonw has no console)."""
    hook.CACHE.mkdir(parents=True, exist_ok=True)
    with open(hook.CACHE / "jarvis.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")



def text_of(message):
    """Plain text of a transcript message (string or content blocks)."""
    content = (message or {}).get("content")
    if isinstance(content, str):
        return content
    return " ".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def read_session(path):
    """Project folder, title, branch, last prompt and last reply of one transcript."""
    s = {"cwd": None, "title": None, "branch": None, "prompt": "", "reply": ""}
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            try:
                d = json.loads(raw)
            except ValueError:
                continue
            t = d.get("type")
            if d.get("cwd"):
                s["cwd"], s["branch"] = d["cwd"], d.get("gitBranch") or s["branch"]
            if t == "custom-title":
                s["title"] = d.get("customTitle") or s["title"]
            elif t == "user" and not d.get("isSidechain"):
                txt = text_of(d.get("message")).strip()
                if txt and not txt.startswith("<"):  # skip tool results and system wrappers
                    s["prompt"] = txt
            elif t == "assistant" and not d.get("isSidechain"):
                txt = text_of(d.get("message")).strip()
                if txt:
                    s["reply"] = txt
    return s


def active_sessions(hours, now=None):
    """Latest session per project folder, among transcripts touched in the last `hours`."""
    cutoff = (now or time.time()) - hours * 3600
    latest = {}
    for path in PROJECTS.glob("*/*.jsonl"):
        mtime = path.stat().st_mtime
        if mtime < cutoff:
            continue
        s = read_session(path)
        if not s["cwd"] or "scratch-workspaces" in s["cwd"] or Path(s["cwd"]) == hook.CACHE:
            continue
        folder = hook.folder_name(s["cwd"])
        if folder not in latest or mtime > latest[folder][0]:
            latest[folder] = (mtime, s)
    return [s for _, s in sorted(latest.values(), key=lambda x: -x[0])]


def summary_prompt(sessions, cfg):
    names = cfg.get("projects", {})
    blocks = []
    for s in sessions:
        folder = hook.folder_name(s["cwd"])
        blocks.append(
            f"Project: {names.get(folder, {}).get('name', folder)}\n"
            f"Session title: {s['title'] or '-'}\nBranch: {s['branch'] or '-'}\n"
            f"Owner's last request: {s['prompt'][:1000]}\nAssistant's last reply: {s['reply'][-1500:]}"
        )
    return (
        "You are Jarvis, a British butler AI. Report only work that is still in progress. Skip any project whose "
        "task is finished, merged, answered or has nothing pending; if none is in progress, say exactly "
        f"'{cfg['listen']['nothing_line']}'. For each project in progress, give two or three spoken sentences: "
        "what is being built or fixed, where it stands now, and what happens next or what is blocking it "
        "(say so if it waits on the owner). Start with 'At <project>,'. Plain words, no markdown, no lists, "
        "no file or branch names unless they are the point, under 150 words total. Never say issue, pull "
        "request, milestone, task or round numbers or codes (like 508, #81, M10, WA03, AIW-066): name the work "
        "itself in words, e.g. 'reviewing the plan for the hall models'.\n\n" + "\n\n".join(blocks)
    )


PROFILE = Path(__file__).with_name("jarvis-profile.md")  # personal, gitignored


def system_prompt():
    """Jarvis persona plus whatever the owner wrote about themselves, re-read on every call."""
    base = "You are Jarvis, a concise British butler AI."
    try:
        facts = [l.strip() for l in PROFILE.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    except OSError:
        facts = []
    # one line: on Windows `claude` is a .cmd shim and cmd.exe cuts arguments at the first newline
    return base + (" You know your owner well. Facts about him (answer questions about him from these, otherwise use them only when relevant): " + " ".join(facts) if facts else "")


def ask_claude(prompt, cfg):
    """One bare `claude -p` call; returns the spoken answer or None on failure."""
    try:
        out = subprocess.run(
            # bare call: no tools, MCP, skills, hooks or settings; ~1k input tokens instead of ~74k
            [shutil.which("claude") or "claude", "-p", "--model", cfg["listen"].get("summary_model", "haiku"), "--tools", "", "--strict-mcp-config",
             "--disable-slash-commands", "--setting-sources", "", "--no-session-persistence", "--system-prompt", system_prompt()],
            input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=90,
            cwd=tempfile.gettempdir(),  # real folder outside any repo (Store Python virtualizes LOCALAPPDATA), so no project CLAUDE.md shapes the answer
        )
        text = spoken(out.stdout)
        if out.returncode == 0 and text:
            return text
        log(f"claude -p failed: {(out.stdout + out.stderr).strip()[:200]}")
    except (OSError, subprocess.TimeoutExpired) as e:
        log(f"claude -p failed: {e}")
    return None


def build_summary(cfg):
    lc = cfg["listen"]
    sessions = active_sessions(lc.get("window_hours", 2))
    if not sessions:
        return lc["nothing_line"]
    return ask_claude(summary_prompt(sessions, cfg), cfg) or plain_summary(sessions, cfg)


def spoken(text):
    """One line of speech: drop blank lines and any TLDR line a global CLAUDE.md asks for."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return " ".join(l for l in lines if not l.lower().startswith(("tldr", "**tldr")))


def plain_summary(sessions, cfg):
    """No-LLM fallback: 'At <project>, <session title>.' per project."""
    names = cfg.get("projects", {})
    parts = []
    for s in sessions:
        folder = hook.folder_name(s["cwd"])
        what = s["title"] or (s["prompt"][:80] if s["prompt"] else "work is open")
        parts.append(f"At {names.get(folder, {}).get('name', folder)}: {what}.")
    return "Sir, " + " ".join(parts)


def test():
    import tempfile
    global PROJECTS
    cfg = config()
    assert spoken("At A, x.\n\nAt B, y.\n\n**TLDR:** z") == "At A, x. At B, y."
    assert text_of({"content": [{"type": "text", "text": "a"}, {"type": "tool_use"}]}) == "a"
    with tempfile.TemporaryDirectory() as tmp:
        old, PROJECTS = PROJECTS, Path(tmp)
        try:
            d = Path(tmp) / "p"
            d.mkdir()
            lines = [
                {"type": "user", "cwd": "F:\\x\\woo-rts", "gitBranch": "b1", "message": {"content": "make 3D models"}},
                {"type": "user", "cwd": "F:\\x\\woo-rts", "message": {"content": "<tool_result>x"}},
                {"type": "custom-title", "customTitle": "Hall models"},
                {"type": "assistant", "cwd": "F:\\x\\woo-rts", "message": {"content": [{"type": "text", "text": "done hall"}]}},
            ]
            (d / "s.jsonl").write_text("\n".join(map(json.dumps, lines)) + "\nnot json\n", encoding="utf-8")
            (d / "scratch.jsonl").write_text(json.dumps({"type": "user", "cwd": "C:\\scratch-workspaces\\a"}), encoding="utf-8")
            got = active_sessions(1)
            assert len(got) == 1, got
            s = got[0]
            assert (s["title"], s["branch"], s["prompt"], s["reply"]) == ("Hall models", "b1", "make 3D models", "done hall"), s
            assert "the Real Time Strategy game" in summary_prompt(got, cfg)
            assert plain_summary(got, cfg) == "Sir, At the Real Time Strategy game: Hall models."
            os.utime(d / "s.jsonl", (0, 0))
            assert active_sessions(1) == []
        finally:
            PROJECTS = old
    print("ok")


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["--test"]:
        test()
    else:
        print(build_summary(config()))
