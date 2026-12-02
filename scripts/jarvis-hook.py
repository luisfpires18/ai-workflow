"""Jarvis voice hook: speaks a line through ElevenLabs when a Claude Code session needs the owner.

Hooks: Notification, PreToolUse (matcher AskUserQuestion), Stop, StopFailure.
What is said, and when, lives in jarvis.json next to this file. Never blocks: always exits 0.
Needs ELEVENLABS_API_KEY in the environment. Audio is cached per line, so each line costs credits once.
Windows only (winsound).
Self-check: python scripts/jarvis-hook.py --test
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
import wave
from pathlib import Path

CONFIG = Path(__file__).with_name("jarvis.json")
CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "jarvis-voice"
RATE = 22050


def event_of(data):
    """Map hook input to a jarvis.json event name, or None."""
    name = data.get("hook_event_name")
    if name == "Notification":
        return {"permission_prompt": "permission", "idle_prompt": "idle"}.get(data.get("notification_type"))
    if name == "PreToolUse" and data.get("tool_name") == "AskUserQuestion":
        return "question"
    return {"Stop": "done", "StopFailure": "error"}.get(name)


def folder_name(cwd):
    """Last folder of a Windows or POSIX path, on any OS (hook input carries Windows paths)."""
    return cwd.replace("\\", "/").rstrip("/").split("/")[-1]


def line_for(data, cfg):
    """Spoken line for this hook input, or None when muted or disabled."""
    event = event_of(data)
    rule = cfg.get("events", {}).get(event or "", {})
    if not rule.get("enabled"):
        return None
    folder = folder_name(data.get("cwd") or ".")
    proj = cfg.get("projects", {}).get(folder, {})
    if proj.get("mute"):
        return None
    return rule["line"].replace("{project}", proj.get("name", folder))


def cooled(key, seconds):
    """True if this key may speak now; records the time."""
    stamp = CACHE / f"cool-{hashlib.sha1(key.encode()).hexdigest()[:12]}"
    if stamp.exists() and time.time() - stamp.stat().st_mtime < seconds:
        return False
    stamp.touch()
    return True


def wav_for(text, cfg):
    """Cached WAV path for text; calls ElevenLabs on a cache miss."""
    digest = hashlib.sha1(f"{cfg['voice_id']}|{cfg['model']}|{text}".encode()).hexdigest()[:16]
    path = CACHE / f"{digest}.wav"
    if path.exists():
        return path
    key = os.environ["ELEVENLABS_API_KEY"]
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}?output_format=pcm_{RATE}",
        data=json.dumps({"text": text, "model_id": cfg["model"]}).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json"},
    )
    pcm = urllib.request.urlopen(req, timeout=15).read()
    tmp = path.with_suffix(".tmp")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)
    tmp.replace(path)
    return path


def speak(text):
    """Child process: fetch (if needed) and play, so the hook returns at once."""
    import winsound
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    winsound.PlaySound(str(wav_for(text, cfg)), winsound.SND_FILENAME)


def main():
    try:
        if sys.platform != "win32":
            return  # Windows only: playback uses winsound
        data = json.load(sys.stdin)
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        text = line_for(data, cfg)
        if not text or not os.environ.get("ELEVENLABS_API_KEY"):
            return
        CACHE.mkdir(parents=True, exist_ok=True)
        if not cooled(f"{data.get('cwd')}|{event_of(data)}", cfg.get("cooldown_seconds", 20)):
            return
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen([sys.executable, __file__, "--speak", text], creationflags=flags, close_fds=True)
    except Exception:
        pass  # a voice alert must never break a session


def test():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    cfg["events"]["permission"]["enabled"] = True
    cfg["events"]["done"]["enabled"] = False
    cfg["projects"]["muted-repo"] = {"mute": True}
    perm = {"hook_event_name": "Notification", "notification_type": "permission_prompt", "cwd": "F:/x/woo-runeforge"}
    assert event_of(perm) == "permission"
    assert line_for(perm, cfg) == cfg["events"]["permission"]["line"].replace("{project}", "Runeforge")
    ask = {"hook_event_name": "PreToolUse", "tool_name": "AskUserQuestion", "cwd": "C:/a/other"}
    assert event_of(ask) == "question" and "other" in (line_for(ask, cfg) or "other")
    assert event_of({"hook_event_name": "PreToolUse", "tool_name": "Bash"}) is None
    assert folder_name(r"F:\Workspace\Unity\woo-rts" + "\\") ==folder_name("/home/u/woo-rts") == "woo-rts"
    assert line_for({"hook_event_name": "Stop", "cwd": "C:/a/b"}, cfg) is None
    assert line_for({**perm, "cwd": "C:/a/muted-repo"}, cfg) is None
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--test"]:
        test()
    elif sys.argv[1:2] == ["--speak"]:
        speak(sys.argv[2])
    else:
        main()
