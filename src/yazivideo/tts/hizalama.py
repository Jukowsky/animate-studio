"""
Kelime zamanlaması: her kelimenin cümle sesi içinde ne zaman söylendiği.

Varsayılan yöntem hece ağırlıklıdır: cümle sesi kırpılmış olduğu için cümle sınırları kesindir,
cümle içinde süre kelimelerin hece sayısına ve noktalama duraklarına göre paylaştırılır.
faster-whisper kuruluysa ve ayarlarda açıksa, gerçek kelime zamanları sesten çıkarılır.
"""
import re

from yazivideo.metin import tr_kucuk

UNLU = set("aeıioöuüâîû")


def hece(kelime):
    k = tr_kucuk(re.sub(r"[^\wâîûÂÎÛ]", "", kelime))
    if re.fullmatch(r"\d+", k):
        return max(2, len(k) * 2)          # rakamlar uzun okunur
    return max(1, sum(1 for h in k if h in UNLU))


def tahmin(kelimeler, sure):
    agirlik = []
    for k in kelimeler:
        a = hece(k)
        if re.search(r"[,;:]$", k):
            a += 1.0
        elif re.search(r"[.!?…]$", k):
            a += 1.4
        agirlik.append(a)
    toplam = sum(agirlik) or 1
    t, sonuc = 0.0, []
    for k, a in zip(kelimeler, agirlik):
        d = sure * a / toplam
        sonuc.append({"k": k, "bas": round(t, 3), "son": round(t + d, 3)})
        t += d
    return sonuc


_whisper = {}


def whisper(yol, kelimeler, ayar):
    from faster_whisper import WhisperModel
    boyut = ayar.get("whisper_model", "small")
    if boyut not in _whisper:
        _whisper[boyut] = WhisperModel(boyut, compute_type="int8")
    parcalar, _ = _whisper[boyut].transcribe(yol, language="tr", word_timestamps=True)
    bulunan = [w for p in parcalar for w in (p.words or [])]
    if len(bulunan) != len(kelimeler):
        return None
    return [{"k": k, "bas": round(w.start, 3), "son": round(w.end, 3)} for k, w in zip(kelimeler, bulunan)]


def kelime_zamanlari(metin, sure, wav_yolu, ayar):
    kelimeler = metin.split()
    if ayar.get("hizalama") == "whisper":
        try:
            z = whisper(wav_yolu, kelimeler, ayar)
            if z:
                return z
        except Exception as e:  # kurulu değilse ya da model indirilemezse
            print(f"  whisper kullanılamadı ({e.__class__.__name__}), hece tahmini kullanılıyor")
    return tahmin(kelimeler, sure)


def gruplar(kelimeler, max_kelime=3, max_karakter=20):
    """Altyazı için kelimeleri kısa öbeklere ayırır (ekranda aynı anda görünenler)."""
    sonuc, ob = [], []
    for k in kelimeler:
        uzun = sum(len(x["k"]) + 1 for x in ob) + len(k["k"]) > max_karakter
        if ob and (len(ob) >= max_kelime or uzun):
            sonuc.append(ob)
            ob = []
        ob.append(k)
        if re.search(r"[,.;:!?…]$", k["k"]):
            sonuc.append(ob)
            ob = []
    if ob:
        sonuc.append(ob)
    return sonuc
