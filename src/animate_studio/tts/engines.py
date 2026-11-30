"""
TTS engines. Every engine writes the narration of a piece of text to a WAV file: synth(text, path, settings).

  chirp3: Google Cloud Chirp 3 HD (default, production). Needs GOOGLE_APPLICATION_CREDENTIALS.
  espeak: espeak-ng. Robotic; for tests and offline development only, never for a published video.
  draft:  no voice at all. A stand-in signal as long as a news reader would take (spoken syllables at a steady
          pace, pauses at commas and sentence ends), so beat lengths and word times come out realistic. Only
          `animate-studio preview` uses it, and the preview drops the audio track; create and render refuse it.

There is deliberately no fallback from chirp3 to another engine: if Chirp cannot be used, the run fails.
"""
import os
import re
import shutil
import subprocess

from animate_studio.tts import chirp

DRAFT_RATE = 5.8                         # spoken syllables per second, like a news reader
DRAFT_GAPS = {"sentence": 0.55, "comma": 0.3, "word": 0.04}

_ESPEAK_PATHS = (r"C:\Program Files\eSpeak NG\espeak-ng.exe", r"C:\Program Files (x86)\eSpeak NG\espeak-ng.exe")


def espeak_binary():
    for name in ("espeak-ng", "espeak"):
        found = shutil.which(name)
        if found:
            return found
    for path in _ESPEAK_PATHS:
        if os.path.isfile(path):
            return path
    raise RuntimeError("espeak-ng is not installed")


def espeak(text, path, settings):
    subprocess.run([espeak_binary(), "-v", "tr", "-s", str(int(155 * float(settings.get("rate", 1.0)))),
                    "-w", path, text], check=True, capture_output=True)


def draft(text, path, settings):
    import numpy as np

    from animate_studio.tts import audio as A
    from animate_studio.tts.alignment import syllables
    rng = np.random.default_rng(len(text))
    rate = DRAFT_RATE * float(settings.get("rate", 1.0))
    parts = []
    for w in text.split():
        parts.append(rng.normal(0, 0.15, int(A.SR * max(1, syllables(w)) / rate)))
        if re.search(r"[.!?…][\"'”’»)]*$", w):
            gap = DRAFT_GAPS["sentence"]
        elif re.search(r"[,;:]$", w):
            gap = DRAFT_GAPS["comma"]
        else:
            gap = DRAFT_GAPS["word"]
        parts.append(np.zeros(int(A.SR * gap)))
    A.write(path, np.concatenate(parts or [np.zeros(A.SR // 2)]).astype(np.float32))


ENGINES = {"chirp3": chirp.synthesize, "espeak": espeak, "draft": draft}
PREVIEW_ONLY = ("draft",)                # never in a finished video

# How each engine is credited on the closing card
CREDIT_NAMES = {"chirp3": "Google Cloud Chirp 3 HD", "espeak": "eSpeak NG", "draft": "taslak (ses yok)"}
