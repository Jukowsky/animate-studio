"""
Sahne şablonları. Planlayıcı (LLM ya da kural tabanlı) her vuruş için bunlardan birini seçer.

Her şablon `f(s, p)` biçimindedir: s sahne (yerleşim, zamanlı oynatma, efekt), p parametreler.
Oluşturduğu nesneleri bir Group olarak döndürür; sahne bir sonraki vuruşta bunları kaldırır.
Docstring'ler planlayıcıya katalog olarak verilir; parametreleri orada tanımlayın.
"""
import inspect
import math

import numpy as np
from manim import (DOWN, LEFT, ORIGIN, PI, RIGHT, UP, Arrow, Circle, CurvedArrow, DashedVMobject, Dot,
                   FadeIn, GrowArrow, GrowFromCenter, Group, ImageMobject, Line, Rectangle, Rotate,
                   RoundedRectangle, Succession, VGroup, Wiggle, Write, Create, ArcBetweenPoints, MoveAlongPath)

from yazivideo.metin import tr_buyuk
from yazivideo.sahne import figurler as F
from yazivideo.sahne import harita as H
from yazivideo.sahne import ikonlar as I
from yazivideo.sahne.tema import (ALTIN, ISIM_ETIKET, KAGIT, KIRMIZI, LACIVERT, MAVI, MUREKKEP, TURUNCU, yazi)

SABLONLAR = {}


def sablon(ad):
    def kaydet(f):
        SABLONLAR[ad] = f
        return f
    return kaydet


def katalog():
    return "\n\n".join(f"### {ad}\n{inspect.getdoc(f)}" for ad, f in SABLONLAR.items())


# ---------------- yardımcılar ----------------
def _ayak_bas(s, m, x):
    """Figürü zemine oturtur."""
    m.move_to([x, 0, 0])
    m.shift(UP * (s.Y.zy - 0.05 - m.get_bottom()[1]))
    return m


def _kart(metin, boy=18, renk=KAGIT, yazi_renk=MUREKKEP, max_gen=None):
    t = ortali(metin, boy, yazi_renk, True, 18)
    if max_gen and t.width > max_gen:
        t.scale_to_fit_width(max_gen)
    k = RoundedRectangle(width=t.width + 0.3, height=t.height + 0.22, corner_radius=0.05, fill_color=renk,
                         fill_opacity=1, stroke_color="#cbbfa6", stroke_width=1.5)
    return VGroup(k, t.move_to(k))


def _hap(metin, renk=ISIM_ETIKET, boy=13):
    t = yazi(tr_buyuk(metin), boy, "#ffffff", kalin=True)
    k = RoundedRectangle(width=t.width + 0.14, height=t.height + 0.09, corner_radius=0.03, fill_color=renk,
                         fill_opacity=1, stroke_width=0)
    return VGroup(k, t.move_to(k))


def _sar(metin, n):
    kel, satir, sonuc = metin.split(), "", []
    for k in kel:
        if satir and len(satir) + len(k) + 1 > n:
            sonuc.append(satir)
            satir = k
        else:
            satir = (satir + " " + k).strip()
    if satir:
        sonuc.append(satir)
    return "\n".join(sonuc)


def ortali(metin, boy, renk=MUREKKEP, kalin=False, n=18):
    """Çok satırlı, satırları ortalanmış yazı."""
    return VGroup(*[yazi(sat, boy, renk, kalin) for sat in _sar(metin, n).split("\n")]).arrange(DOWN, buff=0.08)


def _figur(s, d, x, olcek=1.0):
    d = dict(d or {})
    return _ayak_bas(s, F.figur(**d).scale(s.Y.olcek * olcek), x)


def etiket_bandi(s, metin):
    t = yazi(tr_buyuk(metin), 22 * s.Y.yazi_olcek, "#ffffff", kalin=True)
    if t.width > s.Y.W * 0.8:
        t.scale_to_fit_width(s.Y.W * 0.8)
    k = RoundedRectangle(width=t.width + 0.4, height=t.height + 0.25, corner_radius=0.04, fill_color=KIRMIZI,
                         fill_opacity=1, stroke_width=0)
    return VGroup(k, t.move_to(k)).move_to([0, s.Y.ey, 0])


# ---------------- şablonlar ----------------
@sablon("baslik")
def baslik(s, p):
    """Dairenin içinde büyük başlık. Açılış, bölüm geçişi ya da tek bir çarpıcı ifade için.
    params: metin (kısa, en fazla 6 kelime), alt (isteğe bağlı küçük satır), yil (isteğe bağlı, örn "1602")"""
    g = VGroup()
    if p.get("yil"):
        g.add(yazi(str(p["yil"]), 40 * s.Y.yazi_olcek, KIRMIZI, kalin=True))
    g.add(ortali(tr_buyuk(p.get("metin", "")), 30 * s.Y.yazi_olcek, MUREKKEP, True, 14))
    if p.get("alt"):
        g.add(ortali(p["alt"], 16 * s.Y.yazi_olcek, "#6b6158", False, 26))
    g.arrange(DOWN, buff=0.2)
    if g.width > s.Y.dr * 1.7:
        g.scale_to_fit_width(s.Y.dr * 1.7)
    g.move_to(s.Y.dm)
    s.efekt("whoosh", -10)
    s.oynat(FadeIn(g, shift=UP * 0.2, lag_ratio=0.15), rt=0.9)
    return Group(g)


@sablon("figur")
def figur(s, p):
    """Zemin üstünde tek figür. Bir kişiyi, bir grubun temsilcisini ya da bir rolü anlatırken.
    params: figur {rol, ad, ...}  (rol: genel|isci|koylu|patron|aydin|tuccar17|esnaf|memur|politikaci|asker|kadin|yatirimci|ogrenci;
              ad: figürün üstündeki küçük isim etiketi; ayrıca sac(kisa|kivircik|uzun|topuz|kel), sapka(kasket|silindir|fotr|genis|bere),
              gozluk, biyik, kravat(renk), ceket(renk), ten(0-3) verilebilir)
            poz: normal|isaret|kollar_acik|el_salla|dusunceli
            tabela: dairenin üstünde beyaz kartta kısa söz ya da slogan (en fazla 8 kelime)
            nesne: figürün yanında duran ikon adı (bkz. nesne şablonu)
            masa: true ise figürün önünde masa (kürsü, konuşma)"""
    yan = p.get("nesne")
    x = -s.Y.W * 0.14 if yan else 0
    f = _figur(s, p.get("figur"), x)
    g = Group(f)
    anim = [FadeIn(f, shift=UP * 0.25)]
    if p.get("masa"):
        ust = Rectangle(width=s.Y.dr * 1.5, height=0.1, fill_color="#6b4a32", fill_opacity=1, stroke_width=0)
        ust.move_to([x + 0.2, f.get_center()[1] - 0.05, 0])
        ayak = VGroup(*[Rectangle(width=0.07, height=abs(ust.get_y() - s.Y.zy) + 0.2, fill_color="#6b4a32",
                                  fill_opacity=1, stroke_width=0).next_to(ust, DOWN, buff=0).align_to(ust, d)
                        for d in (LEFT, RIGHT)])
        masa = VGroup(ust, ayak)
        g.add(masa)
        anim.append(FadeIn(masa))
    if yan:
        n = I.ikon(yan)
        n.scale_to_fit_height(min(1.0, s.Y.dr * 0.5)).next_to(f, RIGHT, buff=0.3).align_to(f, DOWN)
        g.add(n)
        anim.append(FadeIn(n, scale=0.6))
    s.efekt("pop", -14)
    s.oynat(*anim, rt=0.7)
    if p.get("tabela"):
        kart = _kart(p["tabela"], 15 * s.Y.yazi_olcek, max_gen=s.Y.dr * 1.4)
        kart.move_to(np_arr(s.Y.dm) + UP * s.Y.dr * 0.62).rotate(0.03)
        g.add(kart)
        s.efekt("tik", -10)
        s.oynat(FadeIn(kart, shift=DOWN * 0.15), rt=0.5)
    pz = F.poz(f, p.get("poz", "normal"))
    if pz:
        s.oynat(*pz, rt=0.6)
    return g


def np_arr(v):
    return np.array(v, dtype=float)


@sablon("iki_figur")
def iki_figur(s, p):
    """İki figür karşı karşıya: karşıtlık, çatışma, alışveriş ya da konuşma.
    params: sol {figür ayarları, bkz. figur}, sag {figür ayarları}
            iliski: catisma (aralarında kırmızı şimşek) | alisveris (nesne soldan sağa, para sağdan sola) | konusma | yok
            nesne: alışverişte el değiştiren ikon (varsayılan hisse)
            soz: konuşmada sol figürün balonundaki kısa söz"""
    dx = s.Y.W * (0.22 if s.Y.dikey else 0.12)
    a, b = _figur(s, p.get("sol"), -dx), _figur(s, p.get("sag"), dx)
    s.efekt("pop", -14)
    s.oynat(FadeIn(a, shift=RIGHT * 0.3), FadeIn(b, shift=LEFT * 0.3), rt=0.7)
    g = Group(a, b)
    il = p.get("iliski")
    if il == "catisma":
        sim = VGroup(*[I.simsek().scale(0.35).rotate(-PI / 2 + 0.3 * k) for k in (-1, 1)]).arrange(RIGHT, buff=0)
        sim.move_to((a.get_center() + b.get_center()) / 2 + UP * 0.25)
        g.add(sim)
        s.efekt("damga", -10)
        s.oynat(*F.poz(a, "isaret"), FadeIn(sim, scale=0.4), rt=0.5)
        s.oynat(Wiggle(sim), rt=0.6)
    elif il == "alisveris":
        n = I.ikon(p.get("nesne", "hisse")).scale_to_fit_height(0.5).next_to(a, UP, buff=0.1)
        c = I.para().scale(1.2).next_to(b, UP, buff=0.1)
        g.add(n, c)
        s.oynat(FadeIn(n), FadeIn(c), rt=0.3)
        s.efekt("para", -8)
        s.oynat(n.animate(path_arc=-1.2).next_to(b, UP, buff=0.1), c.animate(path_arc=-1.2).next_to(a, UP, buff=0.1), rt=1.0)
    elif il == "konusma" and p.get("soz"):
        k = _kart(p["soz"], 14 * s.Y.yazi_olcek, max_gen=s.Y.W * 0.45).next_to(a, UP, buff=0.15).shift(RIGHT * 0.3)
        g.add(k)
        s.oynat(FadeIn(k, shift=UP * 0.1), rt=0.4)
    return g


@sablon("kalabalik")
def kalabalik(s, p):
    """Bir kalabalık, toplum kesimi ya da çok sayıda kişi (yatırımcılar, işçiler, bir kurul).
    params: sayi (gösterilecek figür sayısı, 3-18), rol (hepsi aynı rolde; yoksa karışık), etiket (grubun üstünde küçük isim)"""
    n = max(3, min(18, int(p.get("sayi", 9))))
    roller = [p["rol"]] if p.get("rol") else ["genel", "esnaf", "isci", "kadin", "yatirimci", "koylu"]
    sutun = min(n, 6 if s.Y.dikey else 9)
    figs = VGroup(*[F.figur(roller[i % len(roller)], ten=i % 3) for i in range(n)])
    figs.arrange_in_grid(cols=sutun, buff=(0.02, -0.25))
    figs.scale_to_fit_width(min(s.Y.dr * 1.8, figs.width * s.Y.olcek * 0.75))
    _ayak_bas(s, figs, 0)
    g = Group(figs)
    s.efekt("pop", -14)
    s.oynat(FadeIn(figs, lag_ratio=0.06, shift=UP * 0.2), rt=1.0)
    if p.get("etiket"):
        e = _hap(p["etiket"], ISIM_ETIKET, 15).next_to(figs, UP, buff=0.12)
        g.add(e)
        s.oynat(FadeIn(e), rt=0.3)
    return g


@sablon("harita")
def harita(s, p):
    """Ülke ya da bölge haritası; vurgulanan ülkeler, şehir noktaları ve aralarında rota okları.
    params: ulkeler [İngilizce Natural Earth adları, örn "Italy", "Netherlands", "Spain", "Turkey"]: haritanın odağı
            vurgu {ülke adı: "turuncu"|"mavi"|"kirmizi"}: renklendirilecek ülkeler (yoksa ulkeler turuncu)
            noktalar [{ad, lat, lon}]: etiketli şehirler, yerler
            oklar [[i, j], ...]: noktalar listesindeki sıra numaralarıyla kesikli rota okları (i'den j'ye)"""
    renkler = {"turuncu": TURUNCU, "mavi": MAVI, "kirmizi": KIRMIZI}
    ulkeler = p.get("ulkeler") or list((p.get("vurgu") or {}).keys())
    noktalar = p.get("noktalar") or []
    kutu = H.ulke_kutusu(ulkeler) if ulkeler else None
    if noktalar:
        los, las = [n["lon"] for n in noktalar], [n["lat"] for n in noktalar]
        kutu = (min(los + ([kutu[0]] if kutu else [])), max(los + ([kutu[1]] if kutu else [])),
                min(las + ([kutu[2]] if kutu else [])), max(las + ([kutu[3]] if kutu else [])))
    if not kutu:
        kutu = (-12, 40, 34, 60)
    pay = 0.12 * max(kutu[1] - kutu[0], kutu[3] - kutu[2], 4)
    kutu = (kutu[0] - pay, kutu[1] + pay, kutu[2] - pay, kutu[3] + pay)
    vurgu = {u: renkler.get(r, TURUNCU) for u, r in (p.get("vurgu") or {u: "turuncu" for u in ulkeler}).items()}
    hr, _, prj = H.ciz(kutu, s.Y.dm, s.Y.dr * 1.75, vurgu, kirp=(s.Y.dm, s.Y.dr * 0.99))
    g = Group(hr)
    s.oynat(FadeIn(hr, lag_ratio=0.02), rt=0.9)
    pts = []
    for n in noktalar:
        pos = np_arr(prj(n["lon"], n["lat"]))
        d = Dot(pos, radius=0.05, color=KIRMIZI)
        e = _hap(n.get("ad", ""), ISIM_ETIKET, 11).next_to(d, UP, buff=0.06)
        pts.append(pos)
        g.add(d, e)
        s.oynat(GrowFromCenter(d), FadeIn(e, shift=DOWN * 0.05), rt=0.3)
    for i, j in p.get("oklar") or []:
        if i < len(pts) and j < len(pts):
            yay = ArcBetweenPoints(pts[i], pts[j], angle=-0.6)
            ok = DashedVMobject(yay.copy().set_stroke(KIRMIZI, 2.5), num_dashes=18)
            g.add(ok)
            s.efekt("whoosh", -14)
            s.oynat(Create(ok), rt=0.7)
    return g


@sablon("gorsel")
def gorsel(s, p):
    """Gerçek fotoğraf ya da tablo (kamu malı ya da serbest lisanslı arşivlerden otomatik bulunur), yavaş yakınlaşma ile.
    Tarihi yerler, eserler, belgeler, gerçek kişiler için. params: arama (İngilizce arama ifadesi, örn "Amsterdam harbour 17th century painting"),
    aciklama (görselin altında kısa açıklama), cerceve: daire|dikdortgen, kesit: true ise kişinin arka planı silinip daireye yerleştirilir"""
    yol = (p.get("_gorsel") or {}).get("yol")
    if not yol:
        return baslik(s, {"metin": p.get("aciklama", "")})
    im = ImageMobject(yol)
    hedef = s.Y.dr * 2 * (0.98 if p.get("cerceve", "daire") == "daire" else 0.92)
    im.scale_to_fit_height(hedef) if im.height >= im.width else im.scale_to_fit_width(hedef)
    im.move_to(s.Y.dm)
    g = Group(im)
    s.oynat(FadeIn(im), rt=0.7)
    hiz = 0.035

    def yaklas(m, dt):
        m.scale(1 + hiz * dt, about_point=np_arr(s.Y.dm))
    im.add_updater(yaklas)
    s.guncelleyiciler.append(im)
    alt = []
    if p.get("aciklama"):
        e = _hap(p["aciklama"], ISIM_ETIKET, 12).move_to(np_arr(s.Y.dm) + DOWN * (s.Y.dr * 0.86))
        alt.append(e)
    kaynak = (p.get("_gorsel") or {}).get("kisa_atif")
    if kaynak:
        alt.append(yazi(kaynak, 9, "#6b6158").move_to(np_arr(s.Y.dm) + DOWN * (s.Y.dr * 1.02)))
    if alt:
        ag = VGroup(*alt)
        g.add(ag)
        s.oynat(FadeIn(ag), rt=0.3)
    return g


@sablon("zaman")
def zaman(s, p):
    """Zaman çizgisi: 1-4 tarih, her biri kısa açıklamalı. Tarih sırası, dönemler, tekrarlanan olaylar için.
    params: olaylar [{yil: "1602", metin: "VOC kuruldu"}, ...]"""
    ol = (p.get("olaylar") or [])[:4]
    gen = s.Y.dr * 1.8
    y = s.Y.dm[1] - 0.1
    cizgi = Line([-gen / 2, y, 0], [gen / 2, y, 0], stroke_width=4, color=MUREKKEP)
    g = Group(cizgi)
    s.oynat(Create(cizgi), rt=0.5)
    for i, o in enumerate(ol):
        x = -gen / 2 + gen * (i + 0.5) / max(1, len(ol))
        d = Dot([x, y, 0], radius=0.07, color=KIRMIZI)
        yil = _hap(str(o.get("yil", "")), KIRMIZI, 17).next_to(d, UP, buff=0.15)
        m = ortali(o.get("metin", "") or " ", 12 * s.Y.yazi_olcek, MUREKKEP, True, 12).next_to(d, DOWN, buff=0.15)
        if m.width > gen / max(1, len(ol)) * 0.95:
            m.scale_to_fit_width(gen / max(1, len(ol)) * 0.95)
        g.add(d, yil, m)
        s.efekt("tik", -10)
        s.oynat(GrowFromCenter(d), FadeIn(yil, shift=DOWN * 0.1), FadeIn(m), rt=0.45)
        s.bekle(0.25)
    return g


@sablon("sayi")
def sayi(s, p):
    """Büyük bir sayı ya da istatistik vurgusu (para miktarı, oran, kişi sayısı).
    params: deger (örn "6,4 milyon", "%40", "1.000"), birim (örn "florin", "kişi"), ikon (bkz. nesne; varsayılan para_yigini)"""
    ik = I.ikon(p.get("ikon", "para_yigini"))
    ik.scale_to_fit_height(s.Y.dr * 0.55).move_to(np_arr(s.Y.dm) + UP * s.Y.dr * 0.38)
    d = yazi(str(p.get("deger", "")), 44 * s.Y.yazi_olcek, KIRMIZI, kalin=True)
    if d.width > s.Y.dr * 1.7:
        d.scale_to_fit_width(s.Y.dr * 1.7)
    d.move_to(np_arr(s.Y.dm) + DOWN * s.Y.dr * 0.15)
    g = Group(ik, d)
    s.efekt("para", -8)
    s.oynat(FadeIn(ik, shift=DOWN * 0.3, lag_ratio=0.05), rt=0.7)
    s.oynat(Write(d), rt=0.6)
    if p.get("birim"):
        b = yazi(tr_buyuk(p["birim"]), 18 * s.Y.yazi_olcek, MUREKKEP, kalin=True).next_to(d, DOWN, buff=0.12)
        g.add(b)
        s.oynat(FadeIn(b), rt=0.3)
    return g


@sablon("liste")
def liste(s, p):
    """2-4 maddelik liste; maddeler konuşmaya yayılarak sırayla belirir. Sayılan özellikler, haklar, adımlar için.
    params: maddeler ["ordu", "kaleler", "donanma"] (her biri en fazla 4 kelime), ikonlar (isteğe bağlı, maddelerle aynı sırada ikon adları)"""
    md = (p.get("maddeler") or [])[:4]
    ikonlar = p.get("ikonlar") or []
    satirlar = VGroup()
    for i, m in enumerate(md):
        parca = VGroup()
        if i < len(ikonlar):
            parca.add(I.ikon(ikonlar[i]).scale_to_fit_height(0.32))
        parca.add(_kart(m, 15 * s.Y.yazi_olcek))
        satirlar.add(parca.arrange(RIGHT, buff=0.12))
    satirlar.arrange(DOWN, buff=0.15, aligned_edge=LEFT)
    if satirlar.width < s.Y.dr * 1.1:
        satirlar.scale_to_fit_width(s.Y.dr * 1.1)
    if satirlar.height > s.Y.dr * 1.5:
        satirlar.scale_to_fit_height(s.Y.dr * 1.5)
    satirlar.move_to(s.Y.dm)
    aralik = max(0.2, (s.kalan() - 0.5) / max(1, len(md)) - 0.35)
    for i, sat in enumerate(satirlar):
        s.efekt("tik", -10)
        s.oynat(FadeIn(sat, shift=RIGHT * 0.2), rt=0.35)
        if i < len(md) - 1:
            s.bekle(aralik)
    return Group(satirlar)


@sablon("nesne")
def nesne(s, p):
    """Bir nesne ya da kavramın ikonu, etiketiyle. params: ikon (para|para_yigini|gemi|bina|fabrika|tren|araba|kale|belge|hisse|defter|
    terazi|saat|grafik|grafik_dusen|kutu|kapi|ev|soru|simsek), ad (ikonun altında kısa etiket), adet (1-5, yan yana tekrar)"""
    n = max(1, min(5, int(p.get("adet", 1))))
    grup = VGroup(*[I.ikon(p.get("ikon", "kutu")) for _ in range(n)]).arrange(RIGHT, buff=0.15)
    grup.scale_to_fit_height(s.Y.dr * (0.8 if n == 1 else 0.45))
    if grup.width > s.Y.dr * 1.7:
        grup.scale_to_fit_width(s.Y.dr * 1.7)
    grup.move_to(s.Y.dm)
    g = Group(grup)
    s.efekt("pop", -12)
    s.oynat(FadeIn(grup, scale=0.6, lag_ratio=0.2), rt=0.7)
    if p.get("ad"):
        e = _hap(p["ad"], ISIM_ETIKET, 15).next_to(grup, DOWN, buff=0.15)
        g.add(e)
        s.oynat(FadeIn(e), rt=0.3)
    return g
