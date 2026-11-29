"""Ayarlar ve proje yolları."""
import os
import re

import yaml

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ONBELLEK = os.path.join(KOK, "onbellek")          # indirilen görseller, harita, TTS modelleri, efektler
CALISMA = os.path.join(KOK, "calisma")            # her video için ara dosyalar (plan, ses, görseller)
CIKTI = os.path.join(KOK, "cikti")                # bitmiş videolar

# Manim kare boyutu birim cinsinden; yükseklik hep 8
FORMATLAR = {
    "dikey": {"piksel": (1080, 1920), "kare": (4.5, 8.0)},
    "yatay": {"piksel": (1920, 1080), "kare": (14.2222, 8.0)},
    "kare": {"piksel": (1080, 1080), "kare": (8.0, 8.0)},
}
KALITE = {"dusuk": (0.5, 15), "orta": (0.6667, 30), "yuksek": (1.0, 30)}


def yukle(yol=None):
    with open(yol or os.path.join(KOK, "config.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def kisa_ad(metin):
    s = metin.replace("İ", "i").replace("I", "ı").lower()
    for a, b in zip("çğıöşüâîû", "cgiosuaiu"):
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:40] or "video"


def klasor(*parcalar):
    yol = os.path.join(*parcalar)
    os.makedirs(yol, exist_ok=True)
    return yol
