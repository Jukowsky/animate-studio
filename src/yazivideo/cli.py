"""
Komut satırı.

    yazivideo olustur yazi.txt                      # yazıdan videoya, tek adım
    yazivideo olustur yazi.txt --format yatay --kalite dusuk
    yazivideo planla yazi.txt                       # sadece plan; calisma/<ad>/plan.json düzenlenebilir
    yazivideo render <ad>                           # düzenlenmiş planla yeniden üret
    yazivideo katalog                               # şablon kataloğunu yazdır
"""
import argparse
import json
import os
import shutil

from yazivideo import ayarlar as A
from yazivideo.metin import coz


def _belge(yazi_yolu):
    with open(yazi_yolu, encoding="utf-8") as f:
        return coz(f.read())


def _planla(belge, ayar, secim):
    from yazivideo.plan import kural, llm
    from yazivideo.plan.sema import dogrula
    secim = secim or ayar["planlayici"].get("tur", "otomatik")
    plan = None
    if secim in ("otomatik", "llm") and llm.kullanilabilir():
        try:
            print("Plan: Claude ile hazırlanıyor...")
            plan = llm.planla(belge, ayar["planlayici"])
        except Exception as e:
            print(f"  LLM planı alınamadı ({e.__class__.__name__}: {e}); kural tabanlı plana geçiliyor")
    elif secim == "llm":
        print("  ANTHROPIC_API_KEY yok ya da anthropic paketi kurulu değil; kural tabanlı plan kullanılıyor")
    if plan is None:
        print("Plan: kural tabanlı")
        plan = kural.planla(belge)
    return dogrula(plan, belge, yedek=kural.sec)


def _uret(ad, belge, plan, ayar, bicim, kalite):
    from yazivideo.gorsel.isle import gorselleri_hazirla
    from yazivideo.sahne import tema
    from yazivideo.sahne.video import render
    from yazivideo.tts.seslendir import seslendir
    kok = A.klasor(A.CALISMA, ad)
    if ayar.get("gorunum", {}).get("yazi_tipi"):
        tema.YAZI_TIPI = ayar["gorunum"]["yazi_tipi"]
    print(f"Seslendirme: {ayar['tts']['motor']}")
    zaman = seslendir(belge, plan, ayar["tts"], kok, ayar.get("altyazi"))
    print("Görseller hazırlanıyor")
    gorseller, kaynaklar = gorselleri_hazirla(plan, kok, ayar.get("gorsel", {}))
    kaynaklar = ([f"Metin: {ayar['metin']['kaynak']}"] if ayar.get("metin", {}).get("kaynak") else []) + kaynaklar
    kaynaklar.append("Harita: Natural Earth (kamu malı)")
    kaynaklar.append(f"Seslendirme: {ayar['tts']['motor']} (sentetik ses)")
    with open(os.path.join(kok, "kaynaklar.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(kaynaklar) + "\n")
    print(f"Render: {bicim}, {kalite}")
    veri = {"plan": plan, "zaman": zaman, "gorseller": gorseller, "kaynaklar": kaynaklar,
            "ayar": ayar.get("gorunum", {})}
    cikis = os.path.join(A.klasor(A.CIKTI), f"{ad}_{bicim}_{kalite}.mp4")
    render(veri, bicim, kalite, kok, cikis)
    print(f"Hazır: {os.path.relpath(cikis)}")
    return cikis


def main(argv=None):
    ap = argparse.ArgumentParser(prog="yazivideo", description="Yazıdan seslendirmeli açıklayıcı video")
    alt = ap.add_subparsers(dest="komut", required=True)
    for ad in ("olustur", "planla"):
        k = alt.add_parser(ad)
        k.add_argument("yazi")
        k.add_argument("--ad")
        k.add_argument("--planlayici", choices=["otomatik", "llm", "kural"])
    r = alt.add_parser("render")
    r.add_argument("ad")
    for k in (alt.choices["olustur"], r):
        k.add_argument("--format", default=None, choices=list(A.FORMATLAR))
        k.add_argument("--kalite", default=None, choices=list(A.KALITE))
        k.add_argument("--tts", choices=["piper", "edge", "espeak"])
        k.add_argument("--plan", help="hazır bir plan.json kullan")
    k = alt.add_parser("katalog")
    a = ap.parse_args(argv)

    if a.komut == "katalog":
        from yazivideo.sahne.sablonlar import katalog
        print(katalog())
        return
    ayar = A.yukle()
    if getattr(a, "tts", None):
        ayar["tts"]["motor"] = a.tts
    bicim = getattr(a, "format", None) or ayar["video"]["format"]
    kalite = getattr(a, "kalite", None) or ayar["video"]["kalite"]

    if a.komut in ("olustur", "planla"):
        belge = _belge(a.yazi)
        ad = a.ad or A.kisa_ad(belge.get("baslik") or os.path.splitext(os.path.basename(a.yazi))[0])
        kok = A.klasor(A.CALISMA, ad)
        shutil.copy(a.yazi, os.path.join(kok, "yazi.txt"))
        json.dump(belge, open(os.path.join(kok, "metin.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if getattr(a, "plan", None):
            from yazivideo.plan import kural
            from yazivideo.plan.sema import dogrula
            plan = dogrula(json.load(open(a.plan, encoding="utf-8")), belge, yedek=kural.sec)
        else:
            plan = _planla(belge, ayar, a.planlayici)
        json.dump(plan, open(os.path.join(kok, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{len(belge['cumleler'])} cümle, {len(plan['vuruslar'])} vuruş -> {os.path.relpath(kok)}/plan.json")
        if a.komut == "olustur":
            _uret(ad, belge, plan, ayar, bicim, kalite)
    elif a.komut == "render":
        kok = os.path.join(A.CALISMA, a.ad)
        belge = json.load(open(os.path.join(kok, "metin.json"), encoding="utf-8"))
        from yazivideo.plan import kural
        from yazivideo.plan.sema import dogrula
        plan_yolu = a.plan or os.path.join(kok, "plan.json")
        plan = dogrula(json.load(open(plan_yolu, encoding="utf-8")), belge, yedek=kural.sec)
        _uret(a.ad, belge, plan, ayar, bicim, kalite)


if __name__ == "__main__":
    main()
