"""Voices for each scene.

Order of preference per line:
  1. A pre-made file in the story's voice_dir: 01.mp3, 02.mp3, ... (e.g. ElevenLabs takes)
  2. ElevenLabs API (if ELEVENLABS_API_KEY is set) -> saved into voice_dir for reuse
  3. Kokoro offline fallback (free, lower quality)

Returns one voice track plus timing (scene start/end, per-word times for captions).
"""
import base64
import json
import os
import re
import subprocess
import tempfile

import numpy as np

SR = 24000
GAP = 0.18
LEAD_IN = 0.15
TAIL = 1.2

KOKORO_VOICES = {
    "byte": {"voice": "am_michael", "speed": 1.13, "pitch": 0.94},
    "glitch": {"voice": "am_puck", "speed": 1.2, "pitch": 1.16},
    "narrator": {"voice": "am_adam", "speed": 1.05, "pitch": 1.0},
}


def pitch_shift(x, factor):
    """Shift pitch, keep duration (ffmpeg asetrate + atempo)."""
    if abs(factor - 1) < 1e-3:
        return x
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
         "-af", f"asetrate={int(SR * factor)},aresample={SR},atempo={1 / factor:.4f}",
         "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def decode(path, tempo=1.0):
    """Any audio file -> mono float32 at SR, via ffmpeg (optionally sped up, pitch kept)."""
    af = ["-af", f"atempo={tempo}"] if abs(tempo - 1) > 1e-3 else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *af, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _trim(x, thresh=0.012):
    idx = np.where(np.abs(x) > thresh)[0]
    if len(idx) == 0:
        return x
    a = max(0, idx[0] - int(0.03 * SR))
    b = min(len(x), idx[-1] + int(0.08 * SR))
    return x[a:b]


def squeeze(x, max_gap=0.26, thresh=0.015):
    """Shorten long silences inside a line (keeps pacing snappy for Reels)."""
    win = int(0.02 * SR)
    n = len(x) // win
    if n < 3:
        return x
    rms = np.sqrt(np.mean(x[: n * win].reshape(n, win) ** 2, axis=1))
    silent = rms < thresh
    keep = np.ones(n, bool)
    run = 0
    lim = int(max_gap / 0.02)
    for i in range(n):
        run = run + 1 if silent[i] else 0
        if run > lim:
            keep[i] = False
    chunks = [x[i * win:(i + 1) * win] for i in range(n) if keep[i]]
    return np.concatenate(chunks + [x[n * win:]])


def clean_text(s):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", s)).strip()


def _word_times(text, start, dur):
    words = clean_text(text).split()
    weights = [len(re.sub(r"[^\w%+-]", "", w)) + 2 + (4 if w[-1] in ".!?," else 0) + (6 if w.endswith("...") else 0) for w in words]
    total = sum(weights) or 1
    t = start
    out = []
    for w, wt in zip(words, weights):
        d = dur * wt / total
        out.append({"word": w, "start": t, "end": t + d})
        t += d
    return out


def elevenlabs_line(prompt, voice_id, model, out_path):
    """Generate one line with the ElevenLabs API (for running on your own machine)."""
    import requests
    key = os.environ["ELEVENLABS_API_KEY"]
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
                      headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
                      json={"text": prompt, "model_id": model or "eleven_v3"}, timeout=120)
    r.raise_for_status()
    with open(out_path, "wb") as f:
        f.write(r.content)


_kokoro = None


def kokoro_line(text, speaker):
    global _kokoro
    from kokoro_onnx import Kokoro
    if _kokoro is None:
        base = os.environ.get("KOKORO_DIR", os.path.expanduser("~/models"))
        if not os.path.exists(os.path.join(base, "voices-v1.0.bin")):
            base = "models"
        m = os.path.join(base, "kokoro-v1.0.int8.onnx")
        _kokoro = Kokoro(m, os.path.join(base, "voices-v1.0.bin"))
    v = KOKORO_VOICES.get(speaker, KOKORO_VOICES["narrator"])
    s, sr = _kokoro.create(clean_text(text), voice=v["voice"], speed=v["speed"], lang="en-us")
    return pitch_shift(s.astype(np.float32), v.get("pitch", 1.0))


def synthesize(story, root="."):
    scenes = story["scenes"]
    vdir = os.path.join(root, story.get("voice_dir", f"voices/{story.get('slug', 'story')}"))
    os.makedirs(vdir, exist_ok=True)
    voices = story.get("voices", {})
    track = [np.zeros(int(LEAD_IN * SR), dtype=np.float32)]
    t = LEAD_IN
    timing = []
    used = []
    for i, sc in enumerate(scenes):
        scene_start = t
        if sc.get("pause_before"):
            pb = float(sc["pause_before"])
            track.append(np.zeros(int(pb * SR), dtype=np.float32))
            t += pb
        if sc.get("silent"):
            # visual-only beat: on-screen cards + sfx, no dialogue
            dur = float(sc["silent"])
            timing.append({"index": i, "speaker": sc["speaker"], "start": t, "end": t + dur, "words": [], "silent": True})
            track.append(np.zeros(int(dur * SR), dtype=np.float32))
            used.append("silent")
            t += dur
            continue
        path = os.path.join(vdir, f"{i + 1:02d}.mp3")
        v = voices.get(sc["speaker"], {})
        if not os.path.exists(path) and os.environ.get("ELEVENLABS_API_KEY") and v.get("voice_id"):
            elevenlabs_line(sc.get("voice_prompt", sc["text"]), v["voice_id"], v.get("model"), path)
        if os.path.exists(path):
            x = decode(path, story.get("tempo", 1.0))
            used.append("file")
        else:
            cache = os.path.join(vdir, f"{i + 1:02d}.kokoro.npy")
            key = sc.get("text") + json.dumps(KOKORO_VOICES.get(sc["speaker"], {}))
            if os.path.exists(cache) and os.path.exists(cache + ".key") and open(cache + ".key").read() == key:
                x = np.load(cache)
            else:
                x = kokoro_line(sc.get("text"), sc["speaker"])
                np.save(cache, x)
                open(cache + ".key", "w").write(key)
            used.append("kokoro")
        x = squeeze(_trim(x))
        x = x / (np.max(np.abs(x)) + 1e-6) * 0.9
        dur = len(x) / SR
        timing.append({"index": i, "speaker": sc["speaker"], "start": t, "end": t + dur, "scene_start": scene_start,
                       "words": _word_times(sc["text"], t, dur)})
        track.append(x)
        gap = GAP if i < len(scenes) - 1 else story.get("tail", TAIL)
        track.append(np.zeros(int(gap * SR), dtype=np.float32))
        t += dur + gap
    return np.concatenate(track), timing, used


def mouth_envelope(voice, timing, fps, speaker):
    n = int(np.ceil(len(voice) / SR * fps)) + 1
    env = np.zeros(n, dtype=np.float32)
    hop = SR / fps
    for seg in timing:
        if seg["speaker"] != speaker:
            continue
        for f in range(int(seg["start"] * fps), min(int(seg["end"] * fps) + 1, n)):
            chunk = voice[int(f * hop): int((f + 1) * hop)]
            if len(chunk):
                env[f] = np.sqrt(np.mean(chunk ** 2))
    if env.max() > 0:
        env = np.clip(env / (np.percentile(env[env > 0], 90) + 1e-6), 0, 1)
    return np.convolve(env, np.array([0.25, 0.5, 0.25]), mode="same")
