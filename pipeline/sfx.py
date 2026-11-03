"""Procedural sound effects (original, royalty-free)."""
import numpy as np

SR = 24000


def _t(d):
    return np.arange(int(d * SR)) / SR


def whoosh(d=0.35):
    t = _t(d)
    n = np.random.default_rng(1).standard_normal(len(t))
    # sweep a simple one-pole lowpass cutoff up then down
    env = np.sin(np.pi * t / d) ** 2
    out = np.zeros_like(n)
    y = 0.0
    for i in range(len(n)):
        a = 0.02 + 0.25 * env[i]
        y += a * (n[i] - y)
        out[i] = y
    return 0.9 * out * env / (np.abs(out).max() + 1e-6)


def ding(f=1320, d=0.6):
    t = _t(d)
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) + 0.25 * np.sin(2 * np.pi * 3.01 * f * t)
    return 0.35 * s * np.exp(-t * 7)


def pop(d=0.12):
    t = _t(d)
    f = 900 * np.exp(-t * 30) + 200
    return 0.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35)


def coins():
    out = np.zeros(int(1.4 * SR))
    rng = np.random.default_rng(5)
    for k in range(9):
        s = int(rng.uniform(0, 1.0) * SR)
        c = ding(rng.uniform(2200, 3400), 0.3) * 0.6
        out[s:s + len(c)] += c[: len(out) - s]
    return out


def alarm():
    out = []
    for k in range(4):
        t = _t(0.16)
        f = 880 if k % 2 == 0 else 660
        out.append(0.25 * np.sign(np.sin(2 * np.pi * f * t)) * np.minimum(1, (0.16 - t) * 40))
        out.append(np.zeros(int(0.04 * SR)))
    return np.concatenate(out)


def hit(d=0.8):
    t = _t(d)
    f = 70 * np.exp(-t * 4) + 38
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
    n = np.random.default_rng(2).standard_normal(len(t)) * np.exp(-t * 25) * 0.3
    return 0.9 * (boom + n)


def tick(d=0.06):
    t = _t(d)
    return 0.25 * np.random.default_rng(4).standard_normal(len(t)) * np.exp(-t * 90)


BANK = {"tick": tick, "whoosh": whoosh, "ding": ding, "pop": pop, "coins": coins, "alarm": alarm, "hit": hit}


def place(track, name, at, gain=1.0):
    fn = BANK.get(name)
    if fn is None:
        return
    s = fn()
    i = int(max(0, at) * SR)
    if i >= len(track):
        return
    e = min(len(track), i + len(s))
    track[i:e] += gain * s[: e - i]
