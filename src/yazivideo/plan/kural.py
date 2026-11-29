"""
Kural tabanlı planlayıcı: API anahtarı gerektirmez, çevrimdışı çalışır.
Cümleleri vuruşlara toplar; tarih, para, yer, kişi ve nesne sözcüklerine bakarak şablon seçer.
LLM planlayıcısı kadar yaratıcı değildir ama her yazıdan çalışan bir video çıkarır.
"""
import re

from yazivideo.metin import tr_buyuk, tr_kucuk

ULKE = {"hollanda": "Netherlands", "ispanya": "Spain", "italya": "Italy", "türkiye": "Turkey", "portekiz": "Portugal",
        "ingiltere": "United Kingdom", "fransa": "France", "almanya": "Germany", "hindistan": "India",
        "endonezya": "Indonesia", "çin": "China", "japonya": "Japan", "abd": "United States of America",
        "amerika": "United States of America", "rusya": "Russia", "yunanistan": "Greece", "mısır": "Egypt",
        "iran": "Iran", "irak": "Iraq", "suriye": "Syria", "belçika": "Belgium", "avusturya": "Austria",
        "polonya": "Poland", "isveç": "Sweden", "norveç": "Norway", "danimarka": "Denmark", "brezilya": "Brazil",
        "arjantin": "Argentina", "meksika": "Mexico", "kanada": "Canada", "güney afrika": "South Africa"}
SEHIR = {"amsterdam": (52.37, 4.90), "lizbon": (38.72, -9.14), "londra": (51.51, -0.13), "paris": (48.86, 2.35),
         "berlin": (52.52, 13.40), "madrid": (40.42, -3.70), "roma": (41.90, 12.50), "torino": (45.07, 7.69),
         "milano": (45.46, 9.19), "cenova": (44.41, 8.93), "napoli": (40.85, 14.27), "venedik": (45.44, 12.33),
         "istanbul": (41.01, 28.98), "ankara": (39.93, 32.86), "izmir": (38.42, 27.14), "new york": (40.71, -74.0),
         "brugge": (51.21, 3.22), "anvers": (51.22, 4.40), "batavya": (-6.2, 106.8), "cakarta": (-6.2, 106.8),
         "ümit burnu": (-34.36, 18.47), "moskova": (55.75, 37.62), "viyana": (48.21, 16.37)}
IKON = {"gemi": "gemi", "filo": "gemi", "sefer": "gemi", "liman": "gemi", "para": "para", "florin": "para_yigini",
        "lira": "para_yigini", "dolar": "para_yigini", "kâr": "para_yigini", "sermaye": "para_yigini",
        "hisse": "hisse", "borsa": "bina", "banka": "bina", "fabrika": "fabrika", "tren": "tren", "kale": "kale",
        "defter": "defter", "yasa": "belge", "yasak": "belge", "karar": "belge", "sözleşme": "belge", "fon": "para_yigini",
        "kriz": "grafik_dusen", "çöktü": "grafik_dusen", "fiyat": "grafik", "zaman": "saat", "bekl": "saat",
        "baharat": "kutu", "mal": "kutu", "ev": "ev", "kira": "kapi", "kapı": "kapi", "araba": "araba"}
ROL = {"işçi": "isci", "tüccar": "tuccar17", "esnaf": "esnaf", "patron": "patron", "sanayici": "patron",
       "yatırımcı": "yatirimci", "hissedar": "yatirimci", "tasarrufçu": "esnaf", "devlet": "politikaci",
       "yönetici": "patron", "komisyoncu": "yatirimci", "asker": "asker", "köylü": "koylu", "tarihçi": "aydin",
       "yazar": "aydin", "öğrenci": "ogrenci", "kadın": "kadin", "spekülatör": "yatirimci", "memur": "memur",
       "bakan": "politikaci", "sekreter": "politikaci"}
SAYI = re.compile(r"(%\s?\d+[.,]?\d*|\d+[.,]?\d*\s*(?:milyon|milyar|bin|trilyon)|yüzde\s?\d+)\s*(\w+)?", re.I)
YIL = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})(?:['’]?\w*)?")


def _bul(sozluk, metin):
    k = tr_kucuk(metin)
    return [(a, d) for a, d in sozluk.items() if re.search(r"(?<!\w)" + re.escape(a), k)]


def sec(metin):
    """Bir vuruş metni için (sablon, params) döndürür."""
    k = tr_kucuk(metin)
    sm = SAYI.search(metin)
    if sm:
        return "sayi", {"deger": sm.group(1).strip(), "birim": (sm.group(2) or "").strip(),
                        "ikon": "para_yigini" if re.search(r"florin|lira|dolar|para|sermaye", k) else "grafik"}
    ulkeler = [d for _, d in _bul(ULKE, metin)]
    sehirler = _bul(SEHIR, metin)
    if ulkeler or sehirler:
        noktalar = [{"ad": tr_buyuk(a), "lat": d[0], "lon": d[1]} for a, d in sehirler]
        oklar = [[i, i + 1] for i in range(len(noktalar) - 1)]
        return "harita", {"ulkeler": ulkeler, "noktalar": noktalar, "oklar": oklar}
    yillar = [m.group(1) for m in YIL.finditer(metin)]
    if len(yillar) >= 2:
        return "zaman", {"olaylar": [{"yil": y, "metin": ""} for y in yillar[:4]]}
    roller = [d for _, d in _bul(ROL, metin)]
    if len(roller) >= 2 and roller[0] != roller[1]:
        catisma = bool(re.search(r"kavga|kız|karşı|çatış|suçla|rakip", k))
        return "iki_figur", {"sol": {"rol": roller[0]}, "sag": {"rol": roller[1]},
                             "iliski": "catisma" if catisma else "alisveris"}
    if roller:
        return "figur", {"figur": {"rol": roller[0]}, "poz": "isaret"}
    ikonlar = [d for _, d in _bul(IKON, metin)]
    if ikonlar:
        return "nesne", {"ikon": ikonlar[0]}
    return "figur", {"figur": {"rol": "genel"}, "poz": "dusunceli"}


def planla(belge):
    cumleler = belge["cumleler"]
    vuruslar = []
    if belge.get("baslik"):
        vuruslar.append({"cumleler": [], "sablon": "baslik", "params": {"metin": belge["baslik"]}, "sure": 2.5})
    grup, bolum_onceki, zemin = [], object(), 0
    for c in cumleler:
        if grup and (c["paragraf"] != cumleler[grup[-1]]["paragraf"] or len(grup) >= 2 or
                     sum(len(cumleler[i]["metin"].split()) for i in grup) >= 14):
            vuruslar.append({"cumleler": grup})
            grup = []
        grup.append(c["id"])
    if grup:
        vuruslar.append({"cumleler": grup})
    for v in vuruslar:
        if not v["cumleler"]:
            continue
        metin = " ".join(cumleler[i]["metin"] for i in v["cumleler"])
        v["sablon"], v["params"] = sec(metin)
        bolum = cumleler[v["cumleler"][0]]["bolum"]
        if bolum != bolum_onceki:
            if bolum:
                v["etiket"] = bolum
            zemin += 1
            bolum_onceki = bolum
        v["zemin"] = ("yesil", "toprak")[zemin % 2]
        yil = YIL.search(metin)
        if yil and "etiket" not in v and v["sablon"] != "zaman":
            v["etiket"] = yil.group(0)
    return {"baslik": belge.get("baslik"), "vuruslar": vuruslar}
