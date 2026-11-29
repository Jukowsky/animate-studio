"""Ses okuma, yazma, sessizlik kırpma. Her biçim PyAV ile okunur (Manim ile birlikte gelir)."""
import wave

import av
import numpy as np

SR = 24000


def oku(yol, sr=SR):
    with av.open(yol) as c:
        donustur = av.AudioResampler(format="flt", layout="mono", rate=sr)
        parcalar = []
        for kare in c.decode(audio=0):
            for r in donustur.resample(kare):
                parcalar.append(r.to_ndarray().reshape(-1))
        for r in donustur.resample(None):
            parcalar.append(r.to_ndarray().reshape(-1))
    return np.concatenate(parcalar) if parcalar else np.zeros(1, dtype=np.float32)


def yaz(yol, x, sr=SR):
    veri = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(yol, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(veri.tobytes())


def kirp(x, sr=SR, esik=0.02, pay=0.04):
    """Baştaki ve sondaki sessizliği atar."""
    pencere = max(1, int(sr * 0.01))
    enerji = np.convolve(np.abs(x), np.ones(pencere) / pencere, mode="same")
    tepe = enerji.max() if enerji.size else 0
    if tepe <= 0:
        return x
    aktif = np.where(enerji > esik * tepe)[0]
    bas = max(0, aktif[0] - int(pay * sr))
    son = min(len(x), aktif[-1] + int(pay * sr))
    return x[bas:son]


def sessizlik(sure, sr=SR):
    return np.zeros(int(sure * sr), dtype=np.float32)
