"""
Sound effects generated in code (no copyright, no cost) and the optional music bed.

Effects peak at -6 dBFS before their per-use gain, so they sit under the narration, which is
normalised to -18 dBFS speech RMS. There is no generated music: music only plays when the config points
to a licensed file, and it is ducked while someone speaks.
"""
import os
import wave

import numpy as np

from animate_studio import settings as S

SR = 44100
PEAK = 0.5            # -6 dBFS
VERSION = "v2"        # bump when the generated sounds or their level change (cache file names)


def _write(path, x, peak=PEAK):
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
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
    target = S.ensure_dir(S.CACHE, "sfx")
    path = os.path.join(target, f"{name}_{VERSION}.wav")
    if not os.path.exists(path):
        _write(path, SFX[name]())
    return path


def music_bed(music_file, speech, total, out, bed_db=-24.0, duck_db=-12.0, ramp=0.5):
    """Background music under the narration: `music_file` looped to `total` seconds, levelled to bed_db
    (RMS) and lowered by duck_db while someone speaks. speech: [(start, end)] seconds. Writes `out`."""
    from animate_studio.tts import audio as A
    x = A.read(music_file, SR)
    n = int(total * SR)
    x = np.tile(x, int(np.ceil(n / max(1, len(x)))))[:n]
    rms = float(np.sqrt(np.mean(np.square(x)))) or 1.0
    gain = np.full(n, A.db(bed_db) / rms, dtype=np.float32)
    for start, end in speech:
        gain[int(start * SR):int(end * SR)] *= A.db(duck_db)
    k = max(1, int(ramp * SR))
    gain = np.convolve(np.pad(gain, k, mode="edge"), np.ones(k) / k, mode="same")[k:-k]
    t = np.arange(n) / SR
    fade = np.minimum(1, t / 1.0) * np.minimum(1, (total - t) / 2.5)
    A.write(out, A.soft_limit(x * gain * fade, -6.0), SR)
    return out


def mix_sounds(sounds, out, sr=SR):
    """Mixes [(path, start seconds, gain dB or None)] into one mono track and writes it to `out`. Sounds add
    up and the sum is clipped, as Manim's own overlay does; a file used more than once (sound effects) is read
    once. Returns the track length in seconds."""
    from collections import Counter

    from animate_studio.tts import audio as A
    uses = Counter(path for path, _, _ in sounds)
    cache = {}
    track = np.zeros(int((max(start for _, start, _ in sounds) + 30) * sr), dtype=np.float32)
    end = 0
    for path, start, gain in sounds:
        x = cache.get(path)
        if x is None:
            x = A.read(path, sr).astype(np.float32)
            if uses[path] > 1:
                cache[path] = x
        if gain:
            x = x * np.float32(A.db(gain))
        i = max(0, int(round(start * sr)))
        if i + len(x) > len(track):
            track = np.concatenate([track, np.zeros(i + len(x) - len(track) + sr, dtype=np.float32)])
        track[i:i + len(x)] += x
        end = max(end, i + len(x))
    A.write(out, track[:end], sr)
    return end / sr
