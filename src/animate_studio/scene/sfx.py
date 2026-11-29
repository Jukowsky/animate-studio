"""Sound effects and background music, generated entirely in code: no copyright, no cost."""
import os
import wave

import numpy as np

from animate_studio.settings import CACHE, ensure_dir

SR = 44100


def _write(path, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def _t(seconds):
    return np.arange(int(SR * seconds)) / SR


def _smooth(x, n):
    return np.convolve(x, np.ones(n) / n, mode="same")


def _coins():
    t, x = _t(0.6), 0
    for g in (0.0, 0.08):
        tt = np.clip(t - g, 0, None)
        for f, d in ((2350, 9), (3720, 12), (5230, 15)):
            x = x + (t >= g) * np.sin(2 * np.pi * f * tt) * np.exp(-d * tt)
    return x


def _stamp():
    t = _t(0.3)
    return np.sin(2 * np.pi * 70 * t) * np.exp(-14 * t) + \
        _smooth(np.random.default_rng(1).normal(size=len(t)), 30) * np.exp(-40 * t) * 3


def _whoosh():
    t = _t(0.6)
    g = np.random.default_rng(2).normal(size=len(t))
    return (_smooth(g, 12) - _smooth(g, 80)) * np.sin(np.pi * t / t[-1]) ** 2


def _pop():
    t = _t(0.12)
    return np.sin(2 * np.pi * (900 - 3000 * t) * t) * np.exp(-30 * t)


def _tick():
    t = _t(0.05)
    return np.sin(2 * np.pi * 1900 * t) * np.exp(-90 * t)


SFX = {"coins": _coins, "stamp": _stamp, "whoosh": _whoosh, "pop": _pop, "tick": _tick}


def sfx_path(name):
    target = ensure_dir(CACHE, "sfx")
    path = os.path.join(target, name + ".wav")
    if not os.path.exists(path):
        _write(path, SFX[name]())
    return path


def music_path(duration):
    target = ensure_dir(CACHE, "sfx")
    path = os.path.join(target, f"music_{int(duration)}.wav")
    if os.path.exists(path):
        return path
    t = _t(int(duration) + 1)
    x = np.zeros_like(t)
    chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (130.81, 196.0, 261.63), (196.0, 246.94, 293.66)]
    for i in range(int(np.ceil(len(t) / SR / 4))):
        start, end = i * 4.0, min(len(t) / SR, i * 4.0 + 5.0)
        m = (t >= start) & (t < end)
        tt = t[m] - start
        env = np.minimum(1, tt / 1.5) * np.minimum(1, (end - start - tt) / 1.5)
        for f in chords[i % 4]:
            x[m] += (np.sin(2 * np.pi * (f - 0.6) * tt) + np.sin(2 * np.pi * (f + 0.6) * tt)) * env * 0.15
    x *= np.minimum(1, t / 2) * np.minimum(1, (t[-1] - t) / 2.5)
    _write(path, x)
    return path
