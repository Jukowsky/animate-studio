"""
Düz (flat) illüstrasyon tarzı figürler. Kodla çizilir, böylece her videoda aynı tutarlı tarz korunur.

    figur(rol="isci", ad="KUZEYLİ İŞÇİ")
    figur(rol="aydin", ad="GRAMSCI", sac="kivircik", gozluk=True)

Rol bir başlangıç ayarıdır; her özellik ayrıca verilebilir (ceket, pantolon, sapka, sac, biyik,
gozluk, kravat, tulum, onluk, yaka17, etek, gobek, ten). Kollar ayrı katmandır, poz verilebilir.
"""
import math

from manim import (DOWN, LEFT, PI, RIGHT, UP, Circle, Dot, Ellipse, Line, Polygon, Rectangle,
                   Rotate, RoundedRectangle, Sector, VGroup)

from yazivideo.metin import tr_buyuk
from yazivideo.sahne.tema import ISIM_ETIKET, yazi

TENLER = ["#f1c9a5", "#e2b08a", "#c98f66", "#8d5a3b"]
SAC_RENK = "#3b2a1f"

ROLLER = {
    "genel": dict(ceket="#7a8a9a", pantolon="#4a5560", sac="kisa"),
    "isci": dict(ceket="#e9e4da", pantolon="#4f6d8f", tulum=True, sapka="kasket", sapka_renk="#3f5878"),
    "koylu": dict(ceket="#8a5a3c", pantolon="#5a4636", sapka="kasket", sapka_renk="#4a3a2c", biyik=True),
    "patron": dict(ceket="#2b2b33", pantolon="#2b2b33", sapka="silindir", kravat="#b9473c", biyik=True, gobek=True),
    "aydin": dict(ceket="#2f3440", pantolon="#2f3440", sac="kivircik", gozluk=True, kravat="#2f3440"),
    "tuccar17": dict(ceket="#3a3a48", pantolon="#2a2a30", sapka="genis", yaka17=True, sac="uzun", biyik=True),
    "esnaf": dict(ceket="#6b7f4f", pantolon="#4a4a3a", onluk=True, sapka="bere"),
    "memur": dict(ceket="#5a5a66", pantolon="#44444c", kravat="#3a5a8a", sac="kisa"),
    "politikaci": dict(ceket="#1f2a44", pantolon="#1f2a44", kravat="#b9473c", sac="kel"),
    "asker": dict(ceket="#5b6b45", pantolon="#4a5838", sapka="kasket", sapka_renk="#4a5838"),
    "kadin": dict(ceket="#a0524a", pantolon="#5a3a3a", sac="topuz", etek=True),
    "yatirimci": dict(ceket="#6a5a8a", pantolon="#3e3650", sapka="fotr", sapka_renk="#2e2a3a", kravat="#e2b84a"),
    "ogrenci": dict(ceket="#c98a3a", pantolon="#3d4a5c", sac="kisa"),
}


def _r(w, h, renk, x=0.0, y=0.0, r=0.0):
    m = RoundedRectangle(width=w, height=h, corner_radius=r, fill_color=renk, fill_opacity=1,
                         stroke_width=0) if r else \
        Rectangle(width=w, height=h, fill_color=renk, fill_opacity=1, stroke_width=0)
    return m.move_to([x, y, 0])


def _kol(taraf, renk, ten):
    x = 0.255 * taraf
    kol = VGroup(_r(0.1, 0.42, renk, x, -0.0, 0.05), Circle(radius=0.048, fill_color=ten, fill_opacity=1,
                                                            stroke_width=0).move_to([x, -0.22, 0]))
    return kol


def _sac(stil, renk):
    if stil == "kisa":
        return VGroup(Sector(radius=0.168, angle=PI, start_angle=0, fill_color=renk, fill_opacity=1,
                             stroke_width=0).move_to([0, 0.535, 0]))
    if stil == "kivircik":
        g = VGroup()
        for i in range(9):
            a = 0.1 + i * (PI - 0.2) / 8
            g.add(Circle(radius=0.062, fill_color=renk, fill_opacity=1, stroke_width=0)
                  .move_to([0.155 * math.cos(a), 0.44 + 0.155 * math.sin(a), 0]))
        g.add(Circle(radius=0.08, fill_color=renk, fill_opacity=1, stroke_width=0).move_to([0, 0.6, 0]))
        return g
    if stil == "uzun":
        return VGroup(_sac("kisa", renk), _r(0.05, 0.2, renk, -0.155, 0.4), _r(0.05, 0.2, renk, 0.155, 0.4))
    if stil == "topuz":
        return VGroup(_sac("kisa", renk), Circle(radius=0.075, fill_color=renk, fill_opacity=1,
                                                 stroke_width=0).move_to([0, 0.63, 0]))
    return VGroup()


def _sapka(stil, renk):
    if stil == "kasket":
        return VGroup(Ellipse(width=0.35, height=0.15, fill_color=renk, fill_opacity=1, stroke_width=0).move_to([0, 0.57, 0]),
                      Ellipse(width=0.2, height=0.05, fill_color=renk, fill_opacity=1, stroke_width=0)
                      .move_to([0.13, 0.535, 0]))
    if stil == "silindir":
        return VGroup(_r(0.22, 0.3, renk, 0, 0.73), _r(0.38, 0.04, renk, 0, 0.585), _r(0.22, 0.04, "#b9473c", 0, 0.62))
    if stil == "fotr":
        return VGroup(Polygon([-0.13, 0.58, 0], [0.13, 0.58, 0], [0.1, 0.72, 0], [-0.1, 0.72, 0],
                              fill_color=renk, fill_opacity=1, stroke_width=0),
                      Ellipse(width=0.46, height=0.07, fill_color=renk, fill_opacity=1, stroke_width=0).move_to([0, 0.58, 0]))
    if stil == "genis":
        return VGroup(Ellipse(width=0.58, height=0.07, fill_color=renk, fill_opacity=1, stroke_width=0).move_to([0, 0.58, 0]),
                      _r(0.25, 0.17, renk, 0, 0.67))
    if stil == "bere":
        return VGroup(Ellipse(width=0.35, height=0.13, fill_color=renk, fill_opacity=1, stroke_width=0).move_to([0, 0.59, 0]))
    return VGroup()


def figur(rol="genel", ad=None, ten=0, etiket_renk=ISIM_ETIKET, **ozel):
    o = dict(ROLLER.get(rol, ROLLER["genel"]))
    o.update({k: v for k, v in ozel.items() if v is not None})
    ten_r = TENLER[int(ten) % len(TENLER)] if not isinstance(ten, str) else ten
    ceket, pantolon = o.get("ceket", "#7a8a9a"), o.get("pantolon", "#4a5560")
    sac_renk = o.get("sac_renk", SAC_RENK)

    g = VGroup()
    # bacaklar ve ayakkabılar
    g.add(_r(0.13, 0.5, pantolon, -0.075, -0.55), _r(0.13, 0.5, pantolon, 0.075, -0.55))
    g.add(_r(0.17, 0.07, "#2a2522", -0.095, -0.81, 0.03), _r(0.17, 0.07, "#2a2522", 0.095, -0.81, 0.03))
    if o.get("etek"):
        g.add(Polygon([-0.22, -0.28, 0], [0.22, -0.28, 0], [0.27, -0.58, 0], [-0.27, -0.58, 0],
                      fill_color=pantolon, fill_opacity=1, stroke_width=0))
    # gövde
    g.add(_r(0.46, 0.56, ceket, 0, -0.04, 0.1))
    if o.get("gobek"):
        g.add(Ellipse(width=0.5, height=0.46, fill_color=ceket, fill_opacity=1, stroke_width=0).move_to([0, -0.12, 0]))
    if o.get("tulum"):
        g.add(_r(0.46, 0.16, pantolon, 0, -0.26, 0.04), _r(0.3, 0.24, pantolon, 0, -0.1),
              Line([-0.13, 0.02, 0], [-0.18, 0.22, 0], stroke_width=5, color=pantolon),
              Line([0.13, 0.02, 0], [0.18, 0.22, 0], stroke_width=5, color=pantolon))
    else:
        g.add(Polygon([-0.08, 0.24, 0], [0.08, 0.24, 0], [0, 0.1, 0], fill_color="#efe9dc", fill_opacity=1, stroke_width=0))
    if o.get("kravat"):
        g.add(Polygon([0, 0.2, 0], [0.035, 0.12, 0], [0, -0.12, 0], [-0.035, 0.12, 0],
                      fill_color=o["kravat"], fill_opacity=1, stroke_width=0))
    if o.get("onluk"):
        g.add(_r(0.3, 0.42, "#e6e0d0", 0, -0.14, 0.03))
    if o.get("yaka17"):
        g.add(Ellipse(width=0.42, height=0.11, fill_color="#fbf8f0", fill_opacity=1, stroke_width=0).move_to([0, 0.235, 0]))
    # kollar (ayrı, poz verilebilir)
    kol_renk = "#e9e4da" if o.get("tulum") else ceket
    sol, sag = _kol(-1, kol_renk, ten_r), _kol(1, kol_renk, ten_r)
    sol_omuz, sag_omuz = Dot([-0.25, 0.2, 0], radius=0.001, fill_opacity=0), Dot([0.25, 0.2, 0], radius=0.001, fill_opacity=0)
    sol.rotate(-0.08, about_point=sol_omuz.get_center())
    sag.rotate(0.08, about_point=sag_omuz.get_center())
    g.add(sol, sag, sol_omuz, sag_omuz)
    # baş
    g.add(_r(0.08, 0.07, ten_r, 0, 0.27))
    g.add(Circle(radius=0.16, fill_color=ten_r, fill_opacity=1, stroke_width=0).move_to([0, 0.43, 0]))
    g.add(_sac(o.get("sac", "kisa" if not o.get("sapka") else "yok"), sac_renk))
    g.add(Dot([-0.055, 0.44, 0], radius=0.018, color="#2a2522"), Dot([0.055, 0.44, 0], radius=0.018, color="#2a2522"))
    g.add(Line([-0.035, 0.36, 0], [0.035, 0.36, 0], stroke_width=2, color="#7a3a30"))
    if o.get("biyik"):
        g.add(_r(0.13, 0.035, sac_renk, 0, 0.385, 0.015))
    if o.get("gozluk"):
        for x in (-0.055, 0.055):
            g.add(Circle(radius=0.045, stroke_color="#2a2522", stroke_width=2).move_to([x, 0.44, 0]))
        g.add(Line([-0.01, 0.44, 0], [0.01, 0.44, 0], stroke_width=2, color="#2a2522"))
    g.add(_sapka(o.get("sapka"), o.get("sapka_renk", "#2a2522")))

    if ad:
        t = yazi(tr_buyuk(ad), 13, "#ffffff", kalin=True)
        kutu = RoundedRectangle(width=t.width + 0.14, height=t.height + 0.09, corner_radius=0.03,
                                fill_color=etiket_renk, fill_opacity=1, stroke_width=0)
        etiket = VGroup(kutu, t.move_to(kutu)).move_to([0, max(0.82, g.get_top()[1] + 0.14), 0])
        g.add(etiket)
        g.etiket = etiket
    g.sol_kol, g.sag_kol, g.sol_omuz, g.sag_omuz = sol, sag, sol_omuz, sag_omuz
    return g


def poz(f, ad):
    """Figürün kollarını canlandıran animasyonları döndürür."""
    if ad == "isaret":
        return [Rotate(f.sag_kol, 2.0, about_point=f.sag_omuz.get_center())]
    if ad == "kollar_acik":
        return [Rotate(f.sag_kol, 1.1, about_point=f.sag_omuz.get_center()),
                Rotate(f.sol_kol, -1.1, about_point=f.sol_omuz.get_center())]
    if ad == "el_salla":
        return [Rotate(f.sag_kol, 2.5, about_point=f.sag_omuz.get_center())]
    if ad == "dusunceli":
        return [Rotate(f.sag_kol, 2.6, about_point=f.sag_omuz.get_center())]
    return []
