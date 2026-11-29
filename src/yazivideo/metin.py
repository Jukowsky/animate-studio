"""
Yazıyı temizler, bölümlere, paragraflara ve cümlelere ayırır.

Girdi düz metindir (bir haber sitesinden kopyalanmış hali de olur):
- tek başına sayı olan satırlar ve hemen ardından gelen fotoğraf altı yazısı atlanır,
- "takip edin", "WhatsApp", "İlgili haber" gibi tanıtım satırlarından sonrası kesilir,
- kısa, noktalama ile bitmeyen satırlar bölüm başlığı sayılır (seslendirilmez, ekranda etiket olur).
"""
import re
from dataclasses import asdict, dataclass

TANITIM = [r"takip ed", r"whatsapp", r"telegram", r"ilgili haber", r"arşivi için tıklayınız",
           r"^kaydet$", r"abone ol", r"bizi izleyin"]
KISALTMA = ("dr", "prof", "doç", "st", "vb", "vs", "bkz", "yy", "örn", "no", "s")


def tr_kucuk(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def tr_buyuk(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


@dataclass
class Cumle:
    id: int
    metin: str
    paragraf: int
    bolum: str | None


def temizle(ham, ek_atla=()):
    satirlar = [s.strip() for s in ham.replace("\r", "").split("\n")]
    temiz, atla_sonraki = [], False
    for s in satirlar:
        if not s:
            continue
        k = tr_kucuk(s)
        if any(re.search(d, k) for d in TANITIM):
            break
        if re.fullmatch(r"\d{1,2}", s):
            atla_sonraki = True
            continue
        if atla_sonraki:
            atla_sonraki = False
            continue
        if any(re.search(d, s) for d in ek_atla):
            continue
        temiz.append(s)
    return temiz


def baslik_mi(s):
    ic = s.strip("'\"“”‘’ ")
    if not ic:
        return False
    return (len(ic.split()) <= 7 and not re.search(r"[.!?…:;,]$", ic)
            and (ic[0].isupper() or ic[0].isdigit()))


def cumlelere_bol(paragraf):
    parcalar = re.split(r"(?<=[.!?…])\s+(?=[\"“‘'(]?[A-ZÇĞİÖŞÜ0-9])", paragraf.strip())
    sonuc = []
    for p in parcalar:
        if sonuc and re.search(r"(?:^|\s)(%s)\.$" % "|".join(KISALTMA), tr_kucuk(sonuc[-1])):
            sonuc[-1] += " " + p
        else:
            sonuc.append(p)
    return [s for s in sonuc if s.strip()]


def coz(ham, ek_atla=()):
    """Yazıyı {"baslik", "cumleler": [...]} sözlüğüne çevirir."""
    satirlar = temizle(ham, ek_atla)
    baslik = None
    if satirlar and baslik_mi(satirlar[0]):
        baslik = satirlar.pop(0).strip("'\"“”‘’ ")
    cumleler, bolum, p_no = [], None, 0
    for s in satirlar:
        if baslik_mi(s):
            bolum = s.strip("'\"“”‘’ ")
            continue
        for c in cumlelere_bol(s):
            cumleler.append(Cumle(len(cumleler), c, p_no, bolum))
        p_no += 1
    return {"baslik": baslik, "cumleler": [asdict(c) for c in cumleler]}
