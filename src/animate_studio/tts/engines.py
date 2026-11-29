"""
TTS engines. Every engine writes the narration of a piece of text to a WAV file: synth(text, path, settings).

  chirp3: Google Cloud Chirp 3 HD (default, production). Needs GOOGLE_APPLICATION_CREDENTIALS.
  espeak: espeak-ng. Robotic; for tests and offline development only, never for a published video.

There is deliberately no fallback from chirp3 to another engine: if Chirp cannot be used, the run fails.
"""
import os
import shutil
import subprocess

from animate_studio.tts import chirp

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


ENGINES = {"chirp3": chirp.synthesize, "espeak": espeak}

# How each engine is credited on the closing card
CREDIT_NAMES = {"chirp3": "Google Cloud Chirp 3 HD", "espeak": "eSpeak NG"}
