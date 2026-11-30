"""Reading, writing, trimming and levelling audio. Every format is read with PyAV (installed with Manim)."""
import wave

import av
import numpy as np

SR = 24000


def read(path, sr=SR):
    with av.open(path) as container:
        resampler = av.AudioResampler(format="flt", layout="mono", rate=sr)
        parts = []
        for frame in container.decode(audio=0):
            for r in resampler.resample(frame):
                parts.append(r.to_ndarray().reshape(-1))
        for r in resampler.resample(None):
            parts.append(r.to_ndarray().reshape(-1))
    return np.concatenate(parts) if parts else np.zeros(1, dtype=np.float32)


def write(path, x, sr=SR):
    data = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def trim(x, sr=SR, threshold=0.02, margin=0.04):
    """Drops leading and trailing silence."""
    window = max(1, int(sr * 0.01))
    energy = np.convolve(np.abs(x), np.ones(window) / window, mode="same")
    peak = energy.max() if energy.size else 0
    if peak <= 0:
        return x
    active = np.where(energy > threshold * peak)[0]
    start = max(0, active[0] - int(margin * sr))
    end = min(len(x), active[-1] + int(margin * sr))
    return x[start:end]


def silence(duration, sr=SR):
    return np.zeros(int(duration * sr), dtype=np.float32)


def db(value):
    return 10 ** (value / 20)


def speech_rms(x, sr=SR):
    """RMS over the frames that carry speech (pauses would drag a plain RMS down)."""
    n = max(1, int(sr * 0.02))
    count = len(x) // n
    if count == 0:
        return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0
    frames = np.sqrt(np.mean(np.square(x[:count * n].reshape(count, n)), axis=1))
    active = frames[frames > 0.1 * np.percentile(frames, 95)]
    return float(np.sqrt(np.mean(np.square(active)))) if active.size else 0.0


def soft_limit(x, ceiling_db=-1.0):
    """Rounds off peaks above 70% of the ceiling so nothing ever exceeds it."""
    c = db(ceiling_db)
    t = 0.7 * c
    a = np.abs(x)
    over = a > t
    y = x.copy()
    y[over] = np.sign(x[over]) * (t + (c - t) * np.tanh((a[over] - t) / (c - t)))
    return y


def normalize(x, target_db=-18.0, sr=SR):
    """Brings speech to the same level in every beat: speech RMS at target_db dBFS, peaks limited."""
    rms = speech_rms(x, sr)
    if rms <= 0:
        return x
    return soft_limit(x * (db(target_db) / rms))
