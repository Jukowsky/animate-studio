"""
TTS motorları. Hepsi ücretsiz:
  piper : çevrimdışı, açık kaynak (MIT). Türkçe model ilk kullanımda indirilir. Varsayılan.
  edge  : Microsoft Edge'in çevrimiçi sesleri (edge-tts). Daha doğal; internet ister, resmi bir API değildir.
  espeak: espeak-ng. Robotik ama her yerde çalışır; yedek ve test için.
"""
import asyncio
import os
import subprocess
import urllib.request
import wave

from yazivideo.ayarlar import ONBELLEK, klasor

PIPER_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/tr/tr_TR/{ad}/{kalite}/{ses}.onnx"
_piper_ses = {}


def _piper_model(ses):
    hedef = klasor(ONBELLEK, "tts_modelleri")
    _, ad, kalite = ses.split("-")
    onnx = os.path.join(hedef, ses + ".onnx")
    for ek in ("", ".json"):
        if not os.path.exists(onnx + ek):
            print(f"  Piper modeli indiriliyor: {ses}.onnx{ek}")
            urllib.request.urlretrieve(PIPER_URL.format(ad=ad, kalite=kalite, ses=ses) + ek, onnx + ek)
    return onnx


def piper(metin, yol, ayar):
    from piper import PiperVoice
    model = _piper_model(ayar["piper_ses"])
    if model not in _piper_ses:
        _piper_ses[model] = PiperVoice.load(model)
    v = _piper_ses[model]
    uzunluk = 1.0 / float(ayar.get("hiz", 1.0))
    with wave.open(yol, "wb") as w:
        if hasattr(v, "synthesize_wav"):
            from piper import SynthesisConfig
            v.synthesize_wav(metin, w, syn_config=SynthesisConfig(length_scale=uzunluk))
        else:
            v.synthesize(metin, w, length_scale=uzunluk)


def edge(metin, yol, ayar):
    import edge_tts
    oran = f"{int(round((float(ayar.get('hiz', 1.0)) - 1) * 100)):+d}%"
    asyncio.run(edge_tts.Communicate(metin, ayar["edge_ses"], rate=oran).save(yol))


def espeak(metin, yol, ayar):
    subprocess.run(["espeak-ng", "-v", "tr", "-s", str(int(155 * float(ayar.get("hiz", 1.0)))),
                    "-w", yol, metin], check=True, capture_output=True)


MOTORLAR = {"piper": (piper, "wav"), "edge": (edge, "mp3"), "espeak": (espeak, "wav")}
