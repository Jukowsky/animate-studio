"""
Flat illustration figures. Drawn in code, so every video keeps the same consistent style.

    figure(role="worker", name="KUZEYLİ İŞÇİ")
    figure(role="intellectual", name="GRAMSCI", hair="curly", glasses=True)

A role is a starting preset; every attribute can also be given on its own (jacket, trousers, hat, hair,
moustache, glasses, tie, overalls, apron, ruff, skirt, belly, skin). Arms are a separate layer and can be posed.
"""
import math

from manim import PI, Circle, Dot, Ellipse, Line, Polygon, Rectangle, Rotate, RoundedRectangle, Sector, VGroup

from animate_studio.article import tr_upper
from animate_studio.scene.theme import NAME_TAG, make_text

SKINS = ["#f1c9a5", "#e2b08a", "#c98f66", "#8d5a3b"]
HAIR_COLOR = "#3b2a1f"

ROLES = {
    "generic": dict(jacket="#7a8a9a", trousers="#4a5560", hair="short"),
    "worker": dict(jacket="#e9e4da", trousers="#4f6d8f", overalls=True, hat="cap", hat_color="#3f5878"),
    "peasant": dict(jacket="#8a5a3c", trousers="#5a4636", hat="cap", hat_color="#4a3a2c", moustache=True),
    "boss": dict(jacket="#2b2b33", trousers="#2b2b33", hat="top_hat", tie="#b9473c", moustache=True, belly=True),
    "intellectual": dict(jacket="#2f3440", trousers="#2f3440", hair="curly", glasses=True, tie="#2f3440"),
    "merchant17": dict(jacket="#3a3a48", trousers="#2a2a30", hat="wide_brim", ruff=True, hair="long", moustache=True),
    "shopkeeper": dict(jacket="#6b7f4f", trousers="#4a4a3a", apron=True, hat="beret"),
    "clerk": dict(jacket="#5a5a66", trousers="#44444c", tie="#3a5a8a", hair="short"),
    "politician": dict(jacket="#1f2a44", trousers="#1f2a44", tie="#b9473c", hair="bald"),
    "soldier": dict(jacket="#5b6b45", trousers="#4a5838", hat="cap", hat_color="#4a5838"),
    "woman": dict(jacket="#a0524a", trousers="#5a3a3a", hair="bun", skirt=True),
    "investor": dict(jacket="#6a5a8a", trousers="#3e3650", hat="fedora", hat_color="#2e2a3a", tie="#e2b84a"),
    "student": dict(jacket="#c98a3a", trousers="#3d4a5c", hair="short"),
}


def _rect(w, h, color, x=0.0, y=0.0, r=0.0):
    m = RoundedRectangle(width=w, height=h, corner_radius=r, fill_color=color, fill_opacity=1,
                         stroke_width=0) if r else \
        Rectangle(width=w, height=h, fill_color=color, fill_opacity=1, stroke_width=0)
    return m.move_to([x, y, 0])


def _arm(side, color, skin):
    x = 0.255 * side
    return VGroup(_rect(0.1, 0.42, color, x, -0.0, 0.05),
                  Circle(radius=0.048, fill_color=skin, fill_opacity=1, stroke_width=0).move_to([x, -0.22, 0]))


def _hair(style, color):
    if style == "short":
        return VGroup(Sector(radius=0.168, angle=PI, start_angle=0, fill_color=color, fill_opacity=1,
                             stroke_width=0).move_to([0, 0.535, 0]))
    if style == "curly":
        g = VGroup()
        for i in range(9):
            a = 0.1 + i * (PI - 0.2) / 8
            g.add(Circle(radius=0.062, fill_color=color, fill_opacity=1, stroke_width=0)
                  .move_to([0.155 * math.cos(a), 0.44 + 0.155 * math.sin(a), 0]))
        g.add(Circle(radius=0.08, fill_color=color, fill_opacity=1, stroke_width=0).move_to([0, 0.6, 0]))
        return g
    if style == "long":
        return VGroup(_hair("short", color), _rect(0.05, 0.2, color, -0.155, 0.4), _rect(0.05, 0.2, color, 0.155, 0.4))
    if style == "bun":
        return VGroup(_hair("short", color), Circle(radius=0.075, fill_color=color, fill_opacity=1,
                                                    stroke_width=0).move_to([0, 0.63, 0]))
    return VGroup()   # bald, none


def _hat(style, color):
    if style == "cap":
        return VGroup(Ellipse(width=0.35, height=0.15, fill_color=color, fill_opacity=1, stroke_width=0)
                      .move_to([0, 0.57, 0]),
                      Ellipse(width=0.2, height=0.05, fill_color=color, fill_opacity=1, stroke_width=0)
                      .move_to([0.13, 0.535, 0]))
    if style == "top_hat":
        return VGroup(_rect(0.22, 0.3, color, 0, 0.73), _rect(0.38, 0.04, color, 0, 0.585),
                      _rect(0.22, 0.04, "#b9473c", 0, 0.62))
    if style == "fedora":
        return VGroup(Polygon([-0.13, 0.58, 0], [0.13, 0.58, 0], [0.1, 0.72, 0], [-0.1, 0.72, 0],
                              fill_color=color, fill_opacity=1, stroke_width=0),
                      Ellipse(width=0.46, height=0.07, fill_color=color, fill_opacity=1, stroke_width=0)
                      .move_to([0, 0.58, 0]))
    if style == "wide_brim":
        return VGroup(Ellipse(width=0.58, height=0.07, fill_color=color, fill_opacity=1, stroke_width=0)
                      .move_to([0, 0.58, 0]), _rect(0.25, 0.17, color, 0, 0.67))
    if style == "beret":
        return VGroup(Ellipse(width=0.35, height=0.13, fill_color=color, fill_opacity=1, stroke_width=0)
                      .move_to([0, 0.59, 0]))
    return VGroup()


def figure(role="generic", name=None, skin=0, tag_color=NAME_TAG, **custom):
    o = dict(ROLES.get(role, ROLES["generic"]))
    o.update({k: v for k, v in custom.items() if v is not None})
    skin_c = SKINS[int(skin) % len(SKINS)] if not isinstance(skin, str) else skin
    jacket, trousers = o.get("jacket", "#7a8a9a"), o.get("trousers", "#4a5560")
    hair_c = o.get("hair_color", HAIR_COLOR)

    g = VGroup()
    # legs and shoes
    g.add(_rect(0.13, 0.5, trousers, -0.075, -0.55), _rect(0.13, 0.5, trousers, 0.075, -0.55))
    g.add(_rect(0.17, 0.07, "#2a2522", -0.095, -0.81, 0.03), _rect(0.17, 0.07, "#2a2522", 0.095, -0.81, 0.03))
    if o.get("skirt"):
        g.add(Polygon([-0.22, -0.28, 0], [0.22, -0.28, 0], [0.27, -0.58, 0], [-0.27, -0.58, 0],
                      fill_color=trousers, fill_opacity=1, stroke_width=0))
    # body
    g.add(_rect(0.46, 0.56, jacket, 0, -0.04, 0.1))
    if o.get("belly"):
        g.add(Ellipse(width=0.5, height=0.46, fill_color=jacket, fill_opacity=1, stroke_width=0).move_to([0, -0.12, 0]))
    if o.get("overalls"):
        g.add(_rect(0.46, 0.16, trousers, 0, -0.26, 0.04), _rect(0.3, 0.24, trousers, 0, -0.1),
              Line([-0.13, 0.02, 0], [-0.18, 0.22, 0], stroke_width=5, color=trousers),
              Line([0.13, 0.02, 0], [0.18, 0.22, 0], stroke_width=5, color=trousers))
    else:
        g.add(Polygon([-0.08, 0.24, 0], [0.08, 0.24, 0], [0, 0.1, 0], fill_color="#efe9dc", fill_opacity=1,
                      stroke_width=0))
    if o.get("tie"):
        g.add(Polygon([0, 0.2, 0], [0.035, 0.12, 0], [0, -0.12, 0], [-0.035, 0.12, 0],
                      fill_color=o["tie"], fill_opacity=1, stroke_width=0))
    if o.get("apron"):
        g.add(_rect(0.3, 0.42, "#e6e0d0", 0, -0.14, 0.03))
    if o.get("ruff"):
        g.add(Ellipse(width=0.42, height=0.11, fill_color="#fbf8f0", fill_opacity=1, stroke_width=0)
              .move_to([0, 0.235, 0]))
    # arms (separate, can be posed)
    arm_c = "#e9e4da" if o.get("overalls") else jacket
    left, right = _arm(-1, arm_c, skin_c), _arm(1, arm_c, skin_c)
    left_sh = Dot([-0.25, 0.2, 0], radius=0.001, fill_opacity=0)
    right_sh = Dot([0.25, 0.2, 0], radius=0.001, fill_opacity=0)
    left.rotate(-0.08, about_point=left_sh.get_center())
    right.rotate(0.08, about_point=right_sh.get_center())
    g.add(left, right, left_sh, right_sh)
    # head
    g.add(_rect(0.08, 0.07, skin_c, 0, 0.27))
    g.add(Circle(radius=0.16, fill_color=skin_c, fill_opacity=1, stroke_width=0).move_to([0, 0.43, 0]))
    g.add(_hair(o.get("hair", "short" if not o.get("hat") else "none"), hair_c))
    g.add(Dot([-0.055, 0.44, 0], radius=0.018, color="#2a2522"), Dot([0.055, 0.44, 0], radius=0.018, color="#2a2522"))
    g.add(Line([-0.035, 0.36, 0], [0.035, 0.36, 0], stroke_width=2, color="#7a3a30"))
    if o.get("moustache"):
        g.add(_rect(0.13, 0.035, hair_c, 0, 0.385, 0.015))
    if o.get("glasses"):
        for x in (-0.055, 0.055):
            g.add(Circle(radius=0.045, stroke_color="#2a2522", stroke_width=2).move_to([x, 0.44, 0]))
        g.add(Line([-0.01, 0.44, 0], [0.01, 0.44, 0], stroke_width=2, color="#2a2522"))
    g.add(_hat(o.get("hat"), o.get("hat_color", "#2a2522")))

    if name:
        t = make_text(tr_upper(name), 13, "#ffffff", bold=True)
        box = RoundedRectangle(width=t.width + 0.14, height=t.height + 0.09, corner_radius=0.03,
                               fill_color=tag_color, fill_opacity=1, stroke_width=0)
        tag = VGroup(box, t.move_to(box)).move_to([0, max(0.82, g.get_top()[1] + 0.14), 0])
        g.add(tag)
        g.name_tag = tag
    g.left_arm, g.right_arm, g.left_shoulder, g.right_shoulder = left, right, left_sh, right_sh
    return g


def pose(f, name):
    """Animations that move the figure's arms."""
    if name == "point":
        return [Rotate(f.right_arm, 2.0, about_point=f.right_shoulder.get_center())]
    if name == "arms_open":
        return [Rotate(f.right_arm, 1.1, about_point=f.right_shoulder.get_center()),
                Rotate(f.left_arm, -1.1, about_point=f.left_shoulder.get_center())]
    if name == "wave":
        return [Rotate(f.right_arm, 2.5, about_point=f.right_shoulder.get_center())]
    if name == "thoughtful":
        return [Rotate(f.right_arm, 2.6, about_point=f.right_shoulder.get_center())]
    return []
