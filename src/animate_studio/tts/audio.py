"""Reading, writing and trimming audio. Every format is read with PyAV (installed with Manim)."""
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
