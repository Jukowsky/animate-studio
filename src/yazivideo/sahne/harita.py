"""Natural Earth (kamu malı) verisinden harita. Veri ilk kullanımda bir kez indirilir."""
import json
import math
import os
import urllib.request

from manim import Circle, Intersection, Polygon, VGroup

from yazivideo.ayarlar import ONBELLEK, klasor
from yazivideo.sahne.tema import HARITA_DIGER, HARITA_KENAR

URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
       "ne_50m_admin_0_countries.geojson")
_veri = None


def veri():
    global _veri
    if _veri is None:
        yol = os.path.join(klasor(ONBELLEK, "harita"), "ne_50m_countries.geojson")
        if not os.path.exists(yol):
            urllib.request.urlretrieve(URL, yol)
        with open(yol, encoding="utf-8") as f:
            _veri = json.load(f)
    return _veri


def _halkalar(f):
    g = f["geometry"]
    polis = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    return [p[0] for p in polis]


def ulke_kutusu(adlar):
    """Verilen ülkelerin (en büyük parçalarının) lon/lat sınırları."""
    lo, la = [], []
    for f in veri()["features"]:
        if f["properties"]["ADMIN"] in adlar:
            halka = max(_halkalar(f), key=len)
            lo += [c[0] for c in halka]
            la += [c[1] for c in halka]
    return (min(lo), max(lo), min(la), max(la)) if lo else None


def ciz(kutu, merkez, kenar, vurgu=None, sinir_opak=0.6, kirp=None):
    """kutu=(lon0,lon1,lat0,lat1) bölgesini merkez etrafında kenar x kenar alana sığdırır.
    (harita, ulkeler sözlüğü, projeksiyon fonksiyonu) döndürür."""
    vurgu = vurgu or {}
    lon0, lon1, lat0, lat1 = kutu
    latm = (lat0 + lat1) / 2
    c = math.cos(math.radians(latm))
    gen, yuk = (lon1 - lon0) * c, (lat1 - lat0)
    k = kenar / max(gen, yuk)
    lonm = (lon0 + lon1) / 2

    def p(lon, lat):
        return [merkez[0] + (lon - lonm) * c * k, merkez[1] + (lat - latm) * k, 0]

    pay = 0.6 * max(lon1 - lon0, lat1 - lat0)
    if kirp:   # (merkez, yaricap): haritayi daireye kirp
        km, kr = kirp
        daire = Circle(radius=kr).move_to(km)
    grup, ulkeler = VGroup(), {}
    for f in veri()["features"]:
        ad = f["properties"]["ADMIN"]
        sekil = VGroup()
        for halka in _halkalar(f):
            los, las = [q[0] for q in halka], [q[1] for q in halka]
            if max(los) < lon0 - pay or min(los) > lon1 + pay or max(las) < lat0 - pay or min(las) > lat1 + pay:
                continue
            if len(halka) < 5:
                continue
            noktalar = [p(a, b) for a, b in halka[:-1]]
            poli = Polygon(*noktalar)
            if kirp:
                d = [math.hypot(q[0] - km[0], q[1] - km[1]) for q in noktalar]
                if min(d) > kr and not _icinde(km, noktalar):
                    continue
                if max(d) > kr:
                    try:
                        poli = Intersection(poli, daire)
                    except Exception:
                        continue
                    if len(poli.points) == 0:
                        continue
            sekil.add(poli)
        if len(sekil):
            sekil.set_fill(vurgu.get(ad, HARITA_DIGER), opacity=1).set_stroke(HARITA_KENAR, 1.2, opacity=sinir_opak)
            ulkeler[ad] = sekil
            grup.add(sekil)
    return grup, ulkeler, p


def _icinde(nokta, poligon):
    """Nokta poligonun içinde mi (daire tamamen bir ülkenin içindeyse)."""
    x, y, ic = nokta[0], nokta[1], False
    for i in range(len(poligon)):
        x1, y1 = poligon[i][0], poligon[i][1]
        x2, y2 = poligon[i - 1][0], poligon[i - 1][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ic = not ic
    return ic
