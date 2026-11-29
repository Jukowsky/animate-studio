"""Renkler, yazı biçimi ve yerleşim. Düz (flat) illüstrasyon teması."""
from dataclasses import dataclass

from manim import BOLD, NORMAL, Text

ARKA = "#ebe1cf"
DAIRE = "#ddcdb0"
ZEMIN = {"yesil": ("#a7af8c", "#919c76"), "toprak": ("#c8b290", "#b9a17e"), "gri": ("#b9b3a6", "#a49e91")}
MUREKKEP = "#3a332c"
KIRMIZI = "#b9473c"
TURUNCU = "#d99a45"
MAVI = "#7a9bb0"
LACIVERT = "#3d4a5c"
ALTIN = "#e2b84a"
KAGIT = "#f6f0e2"
ALTYAZI_KUTU = "#4d4741"
ISIM_ETIKET = "#3d4452"
HARITA_DIGER = "#e4d8bf"
HARITA_KENAR = "#b9a888"

YAZI_TIPI = ""   # boşsa sistemin varsayılanı; config.yaml -> gorunum.yazi_tipi


def yazi(metin, boy=24, renk=MUREKKEP, kalin=False):
    kw = {"font": YAZI_TIPI} if YAZI_TIPI else {}
    return Text(metin, font_size=boy, color=renk, weight=BOLD if kalin else NORMAL, **kw)


@dataclass
class Yerlesim:
    """Kare boyutuna göre konumlar. Dikey (9:16), yatay (16:9) ve kare çalışır."""
    W: float
    H: float

    def __post_init__(self):
        dikey = self.H > self.W * 1.2
        if dikey:
            self.dr = self.W * 0.44                      # daire yarıçapı
            self.dm = (0.0, self.H * 0.165, 0.0)          # daire merkezi
            self.zy = -self.H * 0.04                      # zemin üst çizgisi
            self.ay = -self.H * 0.095                     # altyazı
            self.ey = -self.H * 0.36                      # etiket bandı
            self.olcek = 0.85                             # figür ölçeği
        else:
            self.dr = self.H * 0.36
            self.dm = (0.0, self.H * 0.06, 0.0)
            self.zy = -self.H * 0.2
            self.ay = -self.H * 0.31
            self.ey = -self.H * 0.42
            self.olcek = 1.45
        self.dikey = dikey
        self.yazi_olcek = 1.0 if dikey else 1.25
