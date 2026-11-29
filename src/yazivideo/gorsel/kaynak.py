"""
Gerçek görseller: Wikimedia Commons'ta arar, yalnızca kamu malı ya da serbest lisanslı (CC0, CC BY, CC BY-SA)
dosyaları kabul eder, indirir ve atıf bilgisini saklar. İnternet yoksa ya da uygun görsel bulunamazsa
aramayı yazan bir yer tutucu üretilir; video yine oluşur.
"""
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request

from yazivideo.ayarlar import ONBELLEK, klasor

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "yazivideo/0.1 (egitim amacli video araci)"}
KABUL = ("public domain", "pd", "cc0", "cc by")
RED = ("nc", "nd", "fair use", "non-free")


def _temiz_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def _getir(url, zaman_asimi=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=zaman_asimi) as r:
        return r.read()


def commons_ara(arama, en_az=700):
    q = {"action": "query", "format": "json", "generator": "search", "gsrsearch": f"{arama} filetype:bitmap",
         "gsrnamespace": 6, "gsrlimit": 12, "prop": "imageinfo", "iiprop": "url|extmetadata|size",
         "iiurlwidth": 1600}
    veri = json.loads(_getir(API + "?" + urllib.parse.urlencode(q)))
    sayfalar = sorted((veri.get("query") or {}).get("pages", {}).values(), key=lambda s: s.get("index", 99))
    for s in sayfalar:
        ii = (s.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        lisans = _temiz_html(meta.get("LicenseShortName", {}).get("value", ""))
        lk = lisans.lower()
        if not any(k in lk for k in KABUL) or any(r in lk.replace("cc by", "") for r in RED):
            continue
        if min(ii.get("width", 0), ii.get("height", 0)) < en_az:
            continue
        return {"url": ii.get("thumburl") or ii.get("url"), "sayfa": ii.get("descriptionurl"),
                "baslik": s.get("title", "").replace("File:", ""), "lisans": lisans,
                "yazar": _temiz_html(meta.get("Artist", {}).get("value", ""))[:80]}
    return None


def bul(arama):
    """{yol, lisans, yazar, sayfa, baslik} ya da None. Sonuçlar önbelleğe alınır."""
    hedef = klasor(ONBELLEK, "gorseller")
    ad = hashlib.sha1(arama.encode()).hexdigest()[:12]
    meta_yol = os.path.join(hedef, ad + ".json")
    if os.path.exists(meta_yol):
        return json.load(open(meta_yol, encoding="utf-8"))
    try:
        b = commons_ara(arama)
        if not b:
            return None
        yol = os.path.join(hedef, ad + ".jpg")
        with open(yol, "wb") as f:
            f.write(_getir(b["url"], 60))
        b["yol"] = yol
        json.dump(b, open(meta_yol, "w", encoding="utf-8"), ensure_ascii=False)
        return b
    except Exception as e:
        print(f"  görsel aranamadı ({arama}): {e.__class__.__name__}")
        return None
