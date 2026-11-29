"""
TTS engines, all free:
  piper : offline, open source (MIT). The Turkish model is downloaded on first use. Default.
  edge  : Microsoft Edge online voices (edge-tts). More natural; needs internet, not an official API.
  espeak: espeak-ng. Robotic but runs anywhere; for fallback and tests.
"""
import asyncio
import os
import subprocess
import urllib.request
import wave

from animate_studio.settings import CACHE, ensure_dir

PIPER_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/tr/tr_TR/{name}/{quality}/{voice}.onnx"
_piper_voices = {}


def _piper_model(voice):
    target = ensure_dir(CACHE, "tts_models")
    _, name, quality = voice.split("-")
    onnx = os.path.join(target, voice + ".onnx")
    for ext in ("", ".json"):
        if not os.path.exists(onnx + ext):
            print(f"  Downloading Piper model: {voice}.onnx{ext}")
            urllib.request.urlretrieve(PIPER_URL.format(name=name, quality=quality, voice=voice) + ext, onnx + ext)
    return onnx


def piper(text, path, settings):
    from piper import PiperVoice
    model = _piper_model(settings["piper_voice"])
    if model not in _piper_voices:
        _piper_voices[model] = PiperVoice.load(model)
    voice = _piper_voices[model]
    length = 1.0 / float(settings.get("rate", 1.0))
    with wave.open(path, "wb") as w:
        if hasattr(voice, "synthesize_wav"):
            from piper import SynthesisConfig
            voice.synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=length))
        else:
            voice.synthesize(text, w, length_scale=length)


def edge(text, path, settings):
    import edge_tts
    rate = f"{int(round((float(settings.get('rate', 1.0)) - 1) * 100)):+d}%"
    asyncio.run(edge_tts.Communicate(text, settings["edge_voice"], rate=rate).save(path))


def espeak(text, path, settings):
    subprocess.run(["espeak-ng", "-v", "tr", "-s", str(int(155 * float(settings.get("rate", 1.0)))),
                    "-w", path, text], check=True, capture_output=True)


ENGINES = {"piper": (piper, "wav"), "edge": (edge, "mp3"), "espeak": (espeak, "wav")}
