"""Ses efektleri ve fon müziği: tamamen kodla üretilir, telif ve ücret yok."""
import os
import wave

import numpy as np

from yazivideo.ayarlar import ONBELLEK, klasor

SR = 44100


def _yaz(yol, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
    with wave.open(yol, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def _t(s):
    return np.arange(int(SR * s)) / SR


def _yumusat(x, n):
    return np.convolve(x, np.ones(n) / n, mode="same")


def _para():
    t, x = _t(0.6), 0
    for g in (0.0, 0.08):
        tt = np.clip(t - g, 0, None)
        for f, d in ((2350, 9), (3720, 12), (5230, 15)):
            x = x + (t >= g) * np.sin(2 * np.pi * f * tt) * np.exp(-d * tt)
    return x


def _damga():
    t = _t(0.3)
    return np.sin(2 * np.pi * 70 * t) * np.exp(-14 * t) + \
        _yumusat(np.random.default_rng(1).normal(size=len(t)), 30) * np.exp(-40 * t) * 3


def _whoosh():
    t = _t(0.6)
    g = np.random.default_rng(2).normal(size=len(t))
    return (_yumusat(g, 12) - _yumusat(g, 80)) * np.sin(np.pi * t / t[-1]) ** 2


def _pop():
    t = _t(0.12)
    return np.sin(2 * np.pi * (900 - 3000 * t) * t) * np.exp(-30 * t)


def _tik():
    t = _t(0.05)
    return np.sin(2 * np.pi * 1900 * t) * np.exp(-90 * t)


EFEKTLER = {"para": _para, "damga": _damga, "whoosh": _whoosh, "pop": _pop, "tik": _tik}


def efekt_yolu(ad):
    hedef = klasor(ONBELLEK, "efektler")
    yol = os.path.join(hedef, ad + ".wav")
    if not os.path.exists(yol):
        _yaz(yol, EFEKTLER[ad]())
    return yol


def muzik_yolu(sure):
    hedef = klasor(ONBELLEK, "efektler")
    yol = os.path.join(hedef, f"muzik_{int(sure)}.wav")
    if os.path.exists(yol):
        return yol
    t = _t(int(sure) + 1)
    x = np.zeros_like(t)
    akorlar = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (130.81, 196.0, 261.63), (196.0, 246.94, 293.66)]
    for i in range(int(np.ceil(len(t) / SR / 4))):
        bas, son = i * 4.0, min(len(t) / SR, i * 4.0 + 5.0)
        m = (t >= bas) & (t < son)
        tt = t[m] - bas
        z = np.minimum(1, tt / 1.5) * np.minimum(1, (son - bas - tt) / 1.5)
        for f in akorlar[i % 4]:
            x[m] += (np.sin(2 * np.pi * (f - 0.6) * tt) + np.sin(2 * np.pi * (f + 0.6) * tt)) * z * 0.15
    x *= np.minimum(1, t / 2) * np.minimum(1, (t[-1] - t) / 2.5)
    _yaz(yol, x)
    return yol
