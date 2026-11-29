"""Düz illüstrasyon tarzı nesneler. IKONLAR sözlüğündeki adlar planlarda kullanılır."""
import math

from manim import (DOWN, LEFT, PI, RIGHT, UP, Arc, Circle, Ellipse, Line, Polygon, Rectangle,
                   RoundedRectangle, Square, Triangle, VGroup)

from yazivideo.sahne.tema import ALTIN, KIRMIZI, LACIVERT, MUREKKEP, yazi


def _r(w, h, renk, x=0.0, y=0.0, r=0.0):
    m = RoundedRectangle(width=w, height=h, corner_radius=r, fill_color=renk, fill_opacity=1, stroke_width=0) if r \
        else Rectangle(width=w, height=h, fill_color=renk, fill_opacity=1, stroke_width=0)
    return m.move_to([x, y, 0])


def para():
    return VGroup(Circle(radius=0.2, fill_color=ALTIN, fill_opacity=1, stroke_color="#b8902e", stroke_width=3),
                  Circle(radius=0.12, stroke_color="#b8902e", stroke_width=2))


def para_yigini():
    g = VGroup()
    for k, n in enumerate((5, 4, 3)):
        for i in range(n):
            g.add(para().scale(0.8).move_to([(i - (n - 1) / 2) * 0.33, k * 0.22, 0]))
    return g


def gemi():
    return VGroup(Polygon([-0.6, 0, 0], [0.6, 0, 0], [0.45, -0.28, 0], [-0.45, -0.28, 0],
                          fill_color="#8a5a3c", fill_opacity=1, stroke_width=0),
                  Line([0, 0, 0], [0, 0.8, 0], stroke_width=4, color=MUREKKEP),
                  Polygon([0.04, 0.75, 0], [0.04, 0.1, 0], [0.48, 0.1, 0], fill_color="#f6f0e2", fill_opacity=1, stroke_width=0),
                  Polygon([-0.04, 0.6, 0], [-0.04, 0.15, 0], [-0.36, 0.15, 0], fill_color="#efe6d2", fill_opacity=1, stroke_width=0),
                  Polygon([0, 0.8, 0], [0, 0.68, 0], [-0.2, 0.74, 0], fill_color=KIRMIZI, fill_opacity=1, stroke_width=0))


def bina():
    """Banka, borsa, devlet binası."""
    g = VGroup(_r(1.5, 0.12, "#a89a86", 0, -0.55), _r(1.6, 0.1, "#a89a86", 0, -0.63))
    for i in range(5):
        g.add(_r(0.14, 0.75, "#efe9dc", -0.56 + i * 0.28, -0.12))
    g.add(_r(1.5, 0.12, "#a89a86", 0, 0.3),
          Polygon([-0.82, 0.36, 0], [0.82, 0.36, 0], [0, 0.78, 0], fill_color="#a89a86", fill_opacity=1, stroke_width=0))
    return g


def fabrika():
    g = VGroup(_r(1.6, 0.7, "#9a6a50", 0, -0.3),
               Polygon([-0.8, 0.05, 0], [-0.4, 0.35, 0], [-0.4, 0.05, 0], [0, 0.35, 0], [0, 0.05, 0], [0.4, 0.35, 0],
                       [0.4, 0.05, 0], [0.8, 0.35, 0], [0.8, 0.05, 0], fill_color="#9a6a50", fill_opacity=1, stroke_width=0),
               _r(0.18, 0.8, "#7a5440", 0.55, 0.5))
    for i in range(3):
        g.add(_r(0.22, 0.2, "#f2d58a", -0.5 + i * 0.45, -0.3))
    for i in range(3):
        g.add(Circle(radius=0.1 + 0.04 * i, fill_color="#c9c2b6", fill_opacity=0.8, stroke_width=0)
              .move_to([0.6 + 0.12 * i, 1.0 + 0.18 * i, 0]))
    return g


def tren():
    g = VGroup(_r(0.9, 0.45, "#3b3f46", 0.9, 0), _r(0.3, 0.3, "#3b3f46", 1.15, 0.35), _r(0.12, 0.25, "#2a2d33", 0.65, 0.35))
    for i in range(2):
        g.add(_r(0.85, 0.42, "#8a4a38", -0.15 - i * 0.95, 0, 0.04))
        for j in range(3):
            g.add(_r(0.16, 0.14, "#f2d58a", -0.42 - i * 0.95 + j * 0.27, 0.05))
    for x in (-1.75, -1.35, -0.8, -0.4, 0.65, 1.05, 1.25):
        g.add(Circle(radius=0.09, fill_color="#2a2522", fill_opacity=1, stroke_width=0).move_to([x, -0.25, 0]))
    return g


def araba():
    return VGroup(_r(1.2, 0.32, "#d99a45", 0, 0, 0.1),
                  Polygon([-0.35, 0.15, 0], [0.3, 0.15, 0], [0.2, 0.42, 0], [-0.25, 0.42, 0], fill_color="#d99a45",
                          fill_opacity=1, stroke_width=0),
                  _r(0.2, 0.18, "#cfe0ea", -0.12, 0.27), _r(0.2, 0.18, "#cfe0ea", 0.12, 0.27),
                  Circle(radius=0.12, fill_color="#2a2522", fill_opacity=1, stroke_width=0).move_to([-0.35, -0.17, 0]),
                  Circle(radius=0.12, fill_color="#2a2522", fill_opacity=1, stroke_width=0).move_to([0.35, -0.17, 0]))


def kale():
    g = VGroup(_r(1.2, 0.8, "#a59a8a", 0, 0))
    for i in range(5):
        g.add(_r(0.18, 0.18, "#a59a8a", -0.48 + i * 0.24, 0.48))
    g.add(_r(0.3, 0.42, "#4a4038", 0, -0.19, 0.08))
    return g


def belge():
    g = VGroup(_r(0.8, 1.05, "#f6f0e2", 0, 0))
    for i in range(5):
        g.add(Line([-0.28, 0.3 - i * 0.15, 0], [0.28 - (0.15 if i == 4 else 0), 0.3 - i * 0.15, 0], stroke_width=3, color="#b9ad96"))
    g.add(Circle(radius=0.11, fill_color=KIRMIZI, fill_opacity=1, stroke_width=0).move_to([0.22, -0.36, 0]))
    return g


def hisse():
    g = belge()
    g.add(yazi("HİSSE", 14, "#6b5a3a", kalin=True).move_to([0, 0.42, 0]))
    return g


def defter():
    return VGroup(_r(0.75, 0.95, "#7a4b2a", 0, 0, 0.04), _r(0.6, 0.85, "#f6f0e2", 0.06, 0),
                  *[Line([-0.15, 0.25 - i * 0.14, 0], [0.28, 0.25 - i * 0.14, 0], stroke_width=2, color="#b9ad96") for i in range(5)])


def terazi():
    g = VGroup(Line([0, -0.7, 0], [0, 0.55, 0], stroke_width=6, color=MUREKKEP),
               Line([-0.35, -0.7, 0], [0.35, -0.7, 0], stroke_width=6, color=MUREKKEP),
               Line([-0.9, 0.55, 0], [0.9, 0.55, 0], stroke_width=5, color=MUREKKEP))
    for x in (-0.9, 0.9):
        g.add(Line([x, 0.55, 0], [x, 0.05, 0], stroke_width=2, color=MUREKKEP),
              Arc(radius=0.3, start_angle=PI, angle=PI, color=MUREKKEP, stroke_width=4).move_to([x, -0.05, 0]))
    return g


def saat():
    return VGroup(Circle(radius=0.45, fill_color="#f6f0e2", fill_opacity=1, stroke_color=MUREKKEP, stroke_width=4),
                  Line([0, 0, 0], [0, 0.28, 0], stroke_width=5, color=MUREKKEP),
                  Line([0, 0, 0], [0.2, -0.1, 0], stroke_width=4, color=MUREKKEP))


def grafik(yon=1):
    g = VGroup(Line([-0.7, -0.5, 0], [-0.7, 0.6, 0], stroke_width=4, color=MUREKKEP),
               Line([-0.7, -0.5, 0], [0.8, -0.5, 0], stroke_width=4, color=MUREKKEP))
    if yon > 0:
        n = [(-0.6, -0.35), (-0.2, -0.1), (0.1, -0.2), (0.4, 0.2), (0.7, 0.45)]
        renk = "#5f8a55"
    else:
        n = [(-0.6, 0.45), (-0.2, 0.25), (0.1, 0.35), (0.4, -0.1), (0.7, -0.35)]
        renk = KIRMIZI
    g.add(*[Line([*n[i], 0], [*n[i + 1], 0], stroke_width=6, color=renk) for i in range(len(n) - 1)])
    return g


def kutu():
    return VGroup(_r(0.9, 0.7, "#b88a5a", 0, 0, 0.03), Line([-0.45, 0.12, 0], [0.45, 0.12, 0], stroke_width=3, color="#8a6440"),
                  _r(0.18, 0.7, "#c99c6c", 0, 0))


def kapi():
    return VGroup(_r(0.75, 1.3, "#7a5235", 0, 0, 0.03), Circle(radius=0.04, fill_color=ALTIN, fill_opacity=1,
                                                               stroke_width=0).move_to([0.25, -0.05, 0]))


def simsek(renk=KIRMIZI):
    return Polygon([0, 0.5, 0], [-0.2, 0, 0], [0, 0, 0], [-0.1, -0.5, 0], [0.2, 0.08, 0], [0.02, 0.08, 0], [0.15, 0.5, 0],
                   fill_color=renk, fill_opacity=1, stroke_width=0)


def soru():
    return VGroup(Circle(radius=0.3, fill_color=ALTIN, fill_opacity=1, stroke_width=0), yazi("?", 34, "#ffffff", kalin=True))


def ev():
    return VGroup(_r(1.0, 0.7, "#c9a77e", 0, -0.2),
                  Polygon([-0.6, 0.15, 0], [0.6, 0.15, 0], [0, 0.65, 0], fill_color=KIRMIZI, fill_opacity=1, stroke_width=0),
                  _r(0.22, 0.38, "#7a5235", 0, -0.36), _r(0.2, 0.18, "#f2d58a", 0.3, -0.12))


IKONLAR = {"para": para, "para_yigini": para_yigini, "gemi": gemi, "bina": bina, "banka": bina, "borsa": bina,
           "fabrika": fabrika, "tren": tren, "araba": araba, "kale": kale, "belge": belge, "yasa": belge,
           "hisse": hisse, "defter": defter, "terazi": terazi, "saat": saat, "grafik": grafik,
           "grafik_dusen": lambda: grafik(-1), "kutu": kutu, "mal": kutu, "kapi": kapi, "simsek": simsek,
           "soru": soru, "ev": ev}


def ikon(ad):
    return IKONLAR.get(ad, kutu)()
