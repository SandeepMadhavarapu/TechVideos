"""Procedurally generated background music (original, royalty-free).

A soft synth pad + plucked arpeggio + light beat. Different seed per video
so every Reel gets a slightly different bed.
"""
import numpy as np

SR = 24000


def _note(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def _env(n, a=0.01, r=0.3):
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(a, 1e-4))
    e *= np.exp(-t / max(r, 1e-4))
    return e


def generate(duration, bpm=104, seed=0, mood=None):
    rng = np.random.default_rng(seed)
    n = int(duration * SR)
    out = np.zeros(n, dtype=np.float32)
    beat = 60 / bpm
    bar = beat * 4
    # i - vi - IV - V style progressions in a few keys
    roots = [57, 60, 62, 55][rng.integers(0, 4)]
    prog = [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]]
    kick_on, arp_on = True, True
    if mood == "tense":
        bpm, beat, bar = 96, 60 / 96, 4 * 60 / 96
        prog = [[0, 3, 7], [0, 3, 7], [-4, 0, 3], [-2, 2, 5]]   # minor, ominous
    elif mood == "absurd":
        bpm, beat, bar = 124, 60 / 124, 4 * 60 / 124
        prog = [[0, 4, 7], [5, 9, 12], [7, 11, 14], [5, 9, 12]]  # bouncy major
    elif mood == "dreamy":
        bpm, beat, bar = 72, 60 / 72, 4 * 60 / 72
        prog = [[0, 4, 7, 11], [-3, 0, 4, 7], [5, 9, 12, 16], [7, 11, 14, 17]]
        kick_on = False
    t_all = np.arange(n) / SR

    # pad
    for b in range(int(duration / bar) + 1):
        chord = prog[b % 4]
        s = int(b * bar * SR)
        e = min(n, int((b + 1) * bar * SR))
        if s >= n:
            break
        tt = t_all[s:e]
        seg = np.zeros(e - s, dtype=np.float32)
        for iv in chord:
            f = _note(roots + iv - 12)
            seg += np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.003 * f * tt)
        fade = np.minimum(1, np.minimum(np.arange(e - s), (e - s) - np.arange(e - s)) / (0.15 * SR))
        out[s:e] += 0.05 * seg * fade

    # arpeggio (16ths)
    step = beat / 2
    for i in range(int(duration / step)):
        chord = prog[int(i * step / bar) % 4]
        iv = chord[[0, 1, 2, 1][i % 4]] + (12 if i % 8 >= 4 else 0)
        f = _note(roots + iv + 12)
        s = int(i * step * SR)
        ln = int(0.35 * SR)
        e = min(n, s + ln)
        tt = np.arange(e - s) / SR
        tone = np.sign(np.sin(2 * np.pi * f * tt)) * 0.3 + np.sin(2 * np.pi * f * tt)
        out[s:e] += 0.035 * tone * _env(e - s, 0.004, 0.12)

    # kick + hat
    for i in range(int(duration / beat) if kick_on else 0):
        s = int(i * beat * SR)
        ln = int(0.25 * SR)
        e = min(n, s + ln)
        tt = np.arange(e - s) / SR
        f = 110 * np.exp(-tt * 18) + 45
        out[s:e] += 0.22 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(e - s, 0.002, 0.09)
        hs = int((i + 0.5) * beat * SR)
        he = min(n, hs + int(0.05 * SR))
        if hs < n:
            out[hs:he] += 0.03 * rng.standard_normal(he - hs) * _env(he - hs, 0.001, 0.015)

    # global fade in/out
    fi = int(0.8 * SR)
    fo = int(1.5 * SR)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    return out / (np.max(np.abs(out)) + 1e-6)


def mix(voice, music, music_gain=0.16, duck_to=0.45):
    """Mix voice over music, ducking the music while someone talks."""
    n = len(voice)
    music = music[:n] if len(music) >= n else np.pad(music, (0, n - len(music)))
    win = int(0.05 * SR)
    env = np.convolve(np.abs(voice), np.ones(win) / win, mode="same")
    talking = (env > 0.02).astype(np.float32)
    sm = int(0.25 * SR)
    talking = np.convolve(talking, np.ones(sm) / sm, mode="same")
    gain = music_gain * (1 - (1 - duck_to) * np.clip(talking, 0, 1))
    out = voice + music * gain
    return out / max(1.0, np.max(np.abs(out)) / 0.95)
