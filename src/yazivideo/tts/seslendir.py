"""
Seslendirme: her cümle ayrı sentezlenir, sessizliği kırpılır, kelimeleri zamanlanır;
sonra plandaki her vuruşun cümleleri tek ses dosyasında birleşir.

Çıktı: calisma/<ad>/zaman.json
  {"vuruslar": {"<id>": {"ses": yol, "sure": sn, "kelimeler": [{"k","bas","son"}], "gruplar": [[...]]}}}
Süreler vuruşun başından itibaren saniyedir; sahne bu sürelerle ilerler, böylece görüntü sesle tam eşleşir.
"""
import hashlib
import json
import os

from yazivideo.ayarlar import klasor
from yazivideo.tts import ses as S
from yazivideo.tts.hizalama import gruplar, kelime_zamanlari
from yazivideo.tts.motorlar import MOTORLAR

CUMLE_ARASI = 0.22
VURUS_SONU = 0.35


def _imza(metin, ayar):
    return hashlib.sha1(json.dumps([metin, ayar.get("motor"), ayar.get("piper_ses"),
                                    ayar.get("edge_ses"), ayar.get("hiz")]).encode()).hexdigest()[:16]


def cumle_sesleri(belge, ayar, kok):
    """Her cümle için kırpılmış ses ve kelime zamanları. Değişmeyen cümleler yeniden üretilmez."""
    hedef = klasor(kok, "ses", "cumle")
    fonk, uz = MOTORLAR[ayar["motor"]]
    sonuc = {}
    for c in belge["cumleler"]:
        imza = _imza(c["metin"], ayar)
        ham = os.path.join(hedef, f"c{c['id']:03d}_{imza}.{uz}")
        if not os.path.exists(ham):
            fonk(c["metin"], ham, ayar)
        x = S.kirp(S.oku(ham))
        temiz = os.path.join(hedef, f"c{c['id']:03d}_{imza}_k.wav")
        S.yaz(temiz, x)
        sure = len(x) / S.SR
        sonuc[c["id"]] = (x, kelime_zamanlari(c["metin"], sure, temiz, ayar))
    return sonuc


def seslendir(belge, plan, ayar, kok, altyazi_ayar=None):
    altyazi_ayar = altyazi_ayar or {}
    cs = cumle_sesleri(belge, ayar, kok)
    hedef = klasor(kok, "ses", "vurus")
    zaman = {"vuruslar": {}}
    for v in plan["vuruslar"]:
        parcalar, kelimeler, t = [], [], 0.0
        for i, cid in enumerate(v["cumleler"]):
            x, kz = cs[cid]
            if i:
                parcalar.append(S.sessizlik(CUMLE_ARASI))
                t += CUMLE_ARASI
            parcalar.append(x)
            kelimeler += [{"k": k["k"], "bas": round(t + k["bas"], 3), "son": round(t + k["son"], 3)} for k in kz]
            t += len(x) / S.SR
        if parcalar:
            parcalar.append(S.sessizlik(VURUS_SONU))
            yol = os.path.join(hedef, f"v{v['id']:03d}.wav")
            import numpy as np
            S.yaz(yol, np.concatenate(parcalar))
            sure = t + VURUS_SONU
        else:
            yol, sure = None, float(v.get("sure", 2.5))
        zaman["vuruslar"][str(v["id"])] = {
            "ses": yol, "sure": round(sure, 3), "kelimeler": kelimeler,
            "gruplar": gruplar(kelimeler, altyazi_ayar.get("max_kelime", 3), altyazi_ayar.get("max_karakter", 20)),
        }
    with open(os.path.join(kok, "zaman.json"), "w", encoding="utf-8") as f:
        json.dump(zaman, f, ensure_ascii=False, indent=1)
    return zaman
