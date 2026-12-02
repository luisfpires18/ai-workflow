"""Jarvis listener: say "Hey Jarvis, what is the current state?" and hear one sentence per active project.
Any other question goes to a bare `claude -p` and comes back as a one- or two-sentence spoken answer.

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
import sys
import time
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("jarvis_hook", HERE / "jarvis-hook.py")
hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hook)
_spec = importlib.util.spec_from_file_location("jarvis_summary", HERE / "jarvis-summary.py")
summary = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(summary)
log, build_summary = summary.log, summary.build_summary

RATE = 16000
CHUNK = 1280  # 80 ms, the frame size openWakeWord expects


def config():
    return json.loads(hook.CONFIG.read_text(encoding="utf-8"))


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
        # spoken aloud and billed per character by ElevenLabs, so keep it short
        prompt = f"Answer in at most two short spoken sentences, no markdown or lists.\n\nQuestion: {question}"
        say(summary.ask_claude(prompt, cfg) or lc["unknown_line"], cfg, keep=False)


# ---- listener --------------------------------------------------------------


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
                time.sleep(0.2)  # let the speaker's tail fade
                drain(stream)  # the mic buffered "Yes, sir?" while it played; never transcribe Jarvis himself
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
            drain(stream)  # drop audio captured while Jarvis answered


def drain(stream):
    """Discard every chunk the input stream buffered so far."""
    while stream.read_available >= CHUNK:
        stream.read(CHUNK)


# ---- self-check ------------------------------------------------------------

def test():
    cfg = config()
    assert wants_state("Hey Jarvis, what is the current state?", cfg)
    assert wants_state("What's the state?", cfg)
    assert wants_state("what are we doing", cfg)
    assert not wants_state("tell me a joke", cfg)
    assert speech_gate(10) == 40.0 and speech_gate(100) == 250.0

    class FakeStream:  # drain() must empty the buffer, so the question excludes the acknowledgment
        def __init__(self, chunks):
            self.chunks = chunks

        @property
        def read_available(self):
            return self.chunks * CHUNK

        def read(self, n):
            self.chunks -= 1
    s = FakeStream(5)
    drain(s)
    assert s.read_available == 0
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
