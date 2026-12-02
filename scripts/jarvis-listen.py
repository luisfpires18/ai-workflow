"""Jarvis listener: say "Hey Jarvis, what is the current state?" and hear one sentence per active project.

Wake word runs locally (openWakeWord "hey_jarvis"); no audio leaves the PC until it fires.
After the wake word: records until silence, ElevenLabs speech-to-text, then answers.
Summary source: Claude Code transcripts in ~/.claude/projects touched in the last `window_hours`,
condensed by `claude -p` (your plan, no API key). Voice: the jarvis.json voice, via jarvis-hook.py.
Settings: the "listen" and "projects" sections of jarvis.json.
Needs: pip install openwakeword sounddevice numpy; ELEVENLABS_API_KEY; Windows (winsound).

  python scripts/jarvis-listen.py            run the listener (autostart: see SETUP.md)
  python scripts/jarvis-listen.py --summary  speak the summary once, no microphone
  python scripts/jarvis-listen.py --test     self-check, no network
"""
import importlib.util
import json
import os
import subprocess
import sys
import time
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("jarvis_hook", HERE / "jarvis-hook.py")
hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hook)

PROJECTS = Path.home() / ".claude" / "projects"
RATE = 16000
CHUNK = 1280  # 80 ms, the frame size openWakeWord expects


def config():
    return json.loads(hook.CONFIG.read_text(encoding="utf-8"))


# ---- summary ---------------------------------------------------------------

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
            f"Owner's last request: {s['prompt'][:600]}\nAssistant's last reply: {s['reply'][-600:]}"
        )
    return (
        "You are Jarvis, a British butler AI. Say what is being worked on right now, one short spoken sentence "
        "per project, in the form 'At <project>, we are <doing what>.' Plain words, no markdown, no lists, "
        "no file names or branch names unless they are the point, under 60 words total. Never say issue, pull "
        "request, milestone or round numbers or codes (like 508, M10, WA03): name the work itself in words, "
        "e.g. 'reviewing the plan for the hall models'.\n\n" + "\n\n".join(blocks)
    )


def build_summary(cfg):
    lc = cfg["listen"]
    sessions = active_sessions(lc.get("window_hours", 2))
    if not sessions:
        return lc["nothing_line"]
    try:
        out = subprocess.run(
            # bare call: no tools, MCP, skills, hooks or settings; ~1k input tokens instead of ~74k
            ["claude", "-p", "--model", lc.get("summary_model", "haiku"), "--tools", "", "--strict-mcp-config",
             "--disable-slash-commands", "--setting-sources", "", "--no-session-persistence", "--system-prompt", "You are Jarvis, a concise British butler AI."],
            input=summary_prompt(sessions, cfg), capture_output=True, text=True, encoding="utf-8", timeout=90,
            cwd=hook.CACHE,  # outside any repo, so no project CLAUDE.md shapes the answer
        )
        text = spoken(out.stdout)
        if out.returncode == 0 and text:
            return text
        log(f"claude -p failed: {(out.stdout + out.stderr).strip()[:200]}")
    except (OSError, subprocess.TimeoutExpired) as e:
        log(f"claude -p failed: {e}")
    return plain_summary(sessions, cfg)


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


# ---- voice -----------------------------------------------------------------

def say(text, cfg, keep=True):
    """Speak text in the Jarvis voice. keep=False drops the audio after playing (one-off text)."""
    import winsound
    hook.CACHE.mkdir(parents=True, exist_ok=True)
    path = hook.wav_for(text, cfg)
    winsound.PlaySound(str(path), winsound.SND_FILENAME)
    if not keep:
        path.unlink(missing_ok=True)


def transcribe(pcm):
    """ElevenLabs speech-to-text for 16 kHz mono int16 PCM."""
    import io
    import wave
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)
    boundary = uuid.uuid4().hex
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v1\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="q.wav"\r\n'
        f"Content-Type: audio/wav\r\n\r\n"
    ).encode() + buf.getvalue() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/speech-to-text", data=body,
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"],
                 "Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    return json.loads(urllib.request.urlopen(req, timeout=30).read()).get("text", "")


def wants_state(text, cfg):
    t = text.lower()
    return any(w in t for w in cfg["listen"]["state_words"])


def answer(question, cfg):
    lc = cfg["listen"]
    if wants_state(question, cfg):
        say(lc["gather_line"], cfg)  # covers the 5-10 s the summary takes
        say(build_summary(cfg), cfg, keep=False)
    else:
        say(lc["unknown_line"], cfg)


# ---- listener --------------------------------------------------------------

def log(msg):
    """Append to jarvis.log in the audio cache folder (pythonw has no console)."""
    hook.CACHE.mkdir(parents=True, exist_ok=True)
    with open(hook.CACHE / "jarvis.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def speech_gate(ambient):
    """Mic level that counts as speech: well above the room's background, never near zero."""
    return max(ambient * 2.5, 40.0)


def record_until_silence(stream, np, gate, max_s=10.0, silence_s=1.2, start_timeout_s=5.0):
    """Record after the wake word until `silence_s` of quiet (or nothing said within start_timeout_s)."""
    frames, quiet, spoke, t0, peak = [], 0.0, False, time.time(), 0.0
    while time.time() - t0 < max_s:
        data, _ = stream.read(CHUNK)
        frames.append(data.tobytes())
        level = float(np.abs(data).mean())
        peak = max(peak, level)
        loud = level > gate
        spoke |= loud
        quiet = 0.0 if loud else quiet + CHUNK / RATE
        if spoke and quiet >= silence_s:
            break
        if not spoke and time.time() - t0 > start_timeout_s:
            log(f"no speech after wake word (peak level {peak:.0f}, gate {gate:.0f})")
            return b""
    log(f"recorded {time.time() - t0:.1f}s (peak level {peak:.0f}, gate {gate:.0f})")
    return b"".join(frames)


def listen():
    import numpy as np
    import sounddevice as sd
    from openwakeword.model import Model

    cfg = config()
    import openwakeword.utils
    openwakeword.utils.download_models(["hey_jarvis"])  # no-op once present; a fresh PC has no model yet
    model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
    log("listening")
    ambient = 50.0
    with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK) as stream:
        while True:
            data, _ = stream.read(CHUNK)
            ambient = 0.98 * ambient + 0.02 * float(np.abs(data).mean())  # slow average of room noise
            scores = model.predict(data[:, 0])
            if max(scores.values()) < cfg["listen"].get("wake_threshold", 0.5):
                continue
            log(f"wake word (score {max(scores.values()):.2f}, room level {ambient:.0f})")
            cfg = config()  # pick up jarvis.json edits without a restart
            try:
                say(cfg["listen"]["ack_line"], cfg)
                pcm = record_until_silence(stream, np, speech_gate(ambient))
                question = transcribe(pcm) if pcm else ""
                log(f"heard: {question!r}")
                if question.strip():
                    answer(question, cfg)
                else:
                    say(cfg["listen"]["missed_line"], cfg)
            except Exception as e:  # keep listening whatever one round does
                log(f"error: {e!r}")
            model.reset()
            while stream.read_available >= CHUNK:  # drop audio captured while Jarvis spoke
                stream.read(CHUNK)


# ---- self-check ------------------------------------------------------------

def test():
    import tempfile
    cfg = config()
    assert wants_state("Hey Jarvis, what is the current state?", cfg)
    assert wants_state("What's the state?", cfg)
    assert speech_gate(10) == 40.0 and speech_gate(100) == 250.0
    assert wants_state("what are we doing", cfg)
    assert not wants_state("tell me a joke", cfg)
    assert spoken("At A, x.\n\nAt B, y.\n\n**TLDR:** z") == "At A, x. At B, y."
    assert text_of({"content": [{"type": "text", "text": "a"}, {"type": "tool_use"}]}) == "a"
    with tempfile.TemporaryDirectory() as tmp:
        global PROJECTS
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
    arg = sys.argv[1:2]
    if arg == ["--test"]:
        test()
    elif arg == ["--summary"]:
        c = config()
        text = build_summary(c)
        print(text)
        say(text, c, keep=False)
    else:
        listen()
