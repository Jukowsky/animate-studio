"""
Plan biçimi ve doğrulama.

plan.json:
{
  "baslik": "...",
  "vuruslar": [
    {"id": 0, "cumleler": [],     "sablon": "baslik", "params": {...}, "sure": 2.5},   # sessiz açılış
    {"id": 1, "cumleler": [0, 1], "sablon": "harita", "params": {...}, "etiket": "İÇ SÖMÜRGE", "zemin": "yesil"},
    ...
  ]
}
Bir vuruş = ekranda tek bir görsel fikir + onu anlatan 1-3 cümle. Her cümle tam olarak bir vuruşta yer alır,
sıra korunur. Sesi olmayan vuruşların (cumleler boş) "sure" alanı olmalı.
"""
from yazivideo.sahne.sablonlar import SABLONLAR

ZEMINLER = ("yesil", "toprak", "gri")


def dogrula(plan, belge, yedek=None):
    """Planı onarır: bilinmeyen şablon, eksik ya da tekrar eden cümle, sıra bozukluğu.
    yedek(vurus_metni) -> (sablon, params) eksikler için kural tabanlı seçim yapar."""
    n = len(belge["cumleler"])
    gorulen, temiz = set(), []
    for v in plan.get("vuruslar", []):
        cs = [c for c in dict.fromkeys(v.get("cumleler", [])) if isinstance(c, int) and 0 <= c < n and c not in gorulen]
        if v.get("cumleler") and not cs:
            continue
        gorulen.update(cs)
        v = dict(v, cumleler=sorted(cs))
        if v.get("sablon") not in SABLONLAR:
            v["sablon"], v["params"] = yedek(_metin(belge, cs)) if yedek else ("nesne", {"ikon": "kutu"})
        if not cs:
            v["sure"] = float(v.get("sure", 2.5))
        if v.get("zemin") not in ZEMINLER:
            v.pop("zemin", None)
        temiz.append(v)
    eksik = sorted(set(range(n)) - gorulen)
    for c in eksik:
        sab, par = yedek(_metin(belge, [c])) if yedek else ("nesne", {"ikon": "kutu"})
        temiz.append({"cumleler": [c], "sablon": sab, "params": par})
    # sıralama: sesli vuruşlar ilk cümlelerine göre, sessizler bulundukları yerde kalır
    anahtar, son = [], -1.0
    for v in temiz:
        son = float(v["cumleler"][0]) if v["cumleler"] else son + 0.001
        anahtar.append(son)
    sirali = [v for _, v in sorted(zip(anahtar, range(len(temiz))), key=lambda x: x[0])]
    sirali = [temiz[i] for i in sirali]
    for i, v in enumerate(sirali):
        v["id"] = i
    return {"baslik": plan.get("baslik") or belge.get("baslik"), "vuruslar": sirali}


def _metin(belge, cs):
    return " ".join(belge["cumleler"][c]["metin"] for c in cs)
