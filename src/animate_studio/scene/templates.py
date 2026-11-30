"""
Scene templates. The planner (Claude or rule-based) picks one of these for every beat.

Every template has the form `f(s, p)`: s is the scene (layout, timed playback, sound effects), p the params.
It returns the objects it created as a Group; the scene removes them at the next beat.
The docstrings are given to the planner as the catalog; define the params there.
"""
import inspect
import math

import numpy as np
from manim import (DOWN, LEFT, PI, RIGHT, UP, ArcBetweenPoints, Create, DashedVMobject, Dot, FadeIn, GrowFromCenter,
                   Group, ImageMobject, Line, Rectangle, RoundedRectangle, VGroup, Wiggle, Write)

from animate_studio.article import tr_upper
from animate_studio.scene import figures as F
from animate_studio.scene import icons as I
from animate_studio.scene import maps as M
from animate_studio.scene.theme import (BLUE, INK, MUTED, NAME_TAG, ORANGE, PAPER, RED, band_span, boxed,
                                        center_on, make_text, pill, place_below, stack)

TEMPLATES = {}


def template(name):
    def register(f):
        TEMPLATES[name] = f
        return f
    return register


def catalog():
    return "\n\n".join(f"### {name}\n{inspect.getdoc(f)}" for name, f in TEMPLATES.items())


# ---------------- helpers ----------------
def _arr(v):
    return np.array(v, dtype=float)


def _plant(s, m, x):
    """Stands a figure on the ground."""
    m.move_to([x, 0, 0])
    m.shift(UP * (s.L.ground_y - 0.05 - m.get_bottom()[1]))
    return m


def _card(content, size=18, fill=PAPER, text_color=INK, max_width=None):
    t = centered(content, size, text_color, True, 18)
    if max_width and t.width > max_width:
        t.scale_to_fit_width(max_width)
    c = t.cap_height()
    return boxed(t, fill, pad_x=0.9 * c, pad_y=0.8 * c, radius=0.35 * c, stroke_color="#cbbfa6", stroke_width=1.5)


def _pill(content, color=NAME_TAG, size=13):
    return pill(content, color, size)


def _wrap(content, n):
    words, line, lines = content.split(), "", []
    for w in words:
        if line and len(line) + len(w) + 1 > n:
            lines.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        lines.append(line)
    return "\n".join(lines)


def centered(content, size, color=INK, bold=False, n=18):
    """Multi-line text with centred lines and evenly spaced baselines."""
    return stack([make_text(line, size, color, bold) for line in _wrap(content, n).split("\n")])


def _figure(s, d, x, scale=1.0):
    d = dict(d or {})
    return _plant(s, F.figure(**d).scale(s.L.figure_scale * scale), x)


def label_band(s, content):
    t = make_text(tr_upper(content), 22 * s.L.text_scale, "#ffffff", weight="ULTRABOLD")
    if t.width > s.L.W * 0.8:
        t.scale_to_fit_width(s.L.W * 0.8)
    c = t.cap_height()
    return boxed(t, RED, pad_x=1.1 * c, pad_y=0.75 * c, radius=0.25 * c).move_to([0, s.L.label_y, 0])


# ---------------- templates ----------------
@template("title")
def title(s, p):
    """Large title inside the circle. For the opening, a section change or one striking phrase.
    params: text (short, at most 6 words), subtitle (optional smaller line), year (optional, e.g. "1602")"""
    head = stack([make_text(line, 30 * s.L.text_scale, INK, weight="ULTRABOLD")
                  for line in _wrap(tr_upper(p.get("text", "")), 14).split("\n")])
    g = VGroup(head)
    if p.get("year"):
        year = make_text(str(p["year"]), 40 * s.L.text_scale, RED, weight="ULTRABOLD")
        center_on(year, head.band_center() + UP * (band_span(head) / 2 + 0.5 * head.cap_height()
                                                   + year.cap_height() / 2 + 0.25))
        g.add(year)
    if p.get("subtitle"):
        sub = centered(p["subtitle"], 16 * s.L.text_scale, MUTED, False, 26)
        g.add(place_below(sub, head, 1.1 * head.cap_height()))
    if g.width > s.L.circle_r * 1.7:
        g.scale_to_fit_width(s.L.circle_r * 1.7)
    g.move_to(s.L.circle_center)
    s.sfx("whoosh", -10)
    s.timed_play(FadeIn(g, shift=UP * 0.2, lag_ratio=0.15), rt=0.9)
    return Group(g)


@template("figure")
def figure(s, p):
    """One figure standing on the ground. For a person, a representative of a group, or a role.
    params: figure {role, name, ...}  (role: generic|worker|peasant|boss|intellectual|merchant17|shopkeeper|clerk|
              politician|soldier|woman|investor|student; name: small name tag above the figure;
              also hair (short|curly|long|bun|bald), hat (cap|top_hat|fedora|wide_brim|beret),
              glasses, moustache, tie (colour), jacket (colour), skin (0-3))
            pose: normal|point|arms_open|wave|thoughtful
            sign: short quote or slogan on a white card above the circle (at most 8 words)
            icon: name of an icon standing next to the figure (see the object template)
            desk: true puts a desk in front of the figure (lectern, speech)"""
    side = p.get("icon")
    x = -s.L.W * 0.14 if side else 0
    f = _figure(s, p.get("figure"), x)
    g = Group(f)
    anims = [FadeIn(f, shift=UP * 0.25)]
    if p.get("desk"):
        top = Rectangle(width=s.L.circle_r * 1.5, height=0.1, fill_color="#6b4a32", fill_opacity=1, stroke_width=0)
        top.move_to([x + 0.2, f.get_center()[1] - 0.05, 0])
        legs = VGroup(*[Rectangle(width=0.07, height=abs(top.get_y() - s.L.ground_y) + 0.2, fill_color="#6b4a32",
                                  fill_opacity=1, stroke_width=0).next_to(top, DOWN, buff=0).align_to(top, d)
                        for d in (LEFT, RIGHT)])
        desk = VGroup(top, legs)
        g.add(desk)
        anims.append(FadeIn(desk))
    if side:
        n = I.icon(side)
        n.scale_to_fit_height(min(1.0, s.L.circle_r * 0.5)).next_to(f, RIGHT, buff=0.3).align_to(f, DOWN)
        g.add(n)
        anims.append(FadeIn(n, scale=0.6))
    s.sfx("pop", -14)
    s.timed_play(*anims, rt=0.7)
    if p.get("sign"):
        card = _card(p["sign"], 15 * s.L.text_scale, max_width=s.L.circle_r * 1.4)
        card.move_to(_arr(s.L.circle_center) + UP * s.L.circle_r * 0.62).rotate(0.03)
        g.add(card)
        s.sfx("tick", -10)
        s.timed_play(FadeIn(card, shift=DOWN * 0.15), rt=0.5)
    moves = F.pose(f, p.get("pose", "normal"))
    if moves:
        s.timed_play(*moves, rt=0.6)
    return g


@template("two_figures")
def two_figures(s, p):
    """Two figures facing each other: contrast, conflict, trade or conversation.
    params: left {figure settings, see figure}, right {figure settings}
            relation: conflict (red lightning between them) | trade (item left to right, money right to left) | talk | none
            item: icon that changes hands in a trade (default share)
            quote: short quote in the left figure's speech card in a talk"""
    dx = s.L.W * (0.22 if s.L.vertical else 0.12)
    a, b = _figure(s, p.get("left"), -dx), _figure(s, p.get("right"), dx)
    s.sfx("pop", -14)
    s.timed_play(FadeIn(a, shift=RIGHT * 0.3), FadeIn(b, shift=LEFT * 0.3), rt=0.7)
    g = Group(a, b)
    relation = p.get("relation")
    if relation == "conflict":
        bolt = VGroup(*[I.lightning().scale(0.35).rotate(-PI / 2 + 0.3 * k) for k in (-1, 1)]).arrange(RIGHT, buff=0)
        bolt.move_to((a.get_center() + b.get_center()) / 2 + UP * 0.25)
        g.add(bolt)
        s.sfx("stamp", -10)
        s.timed_play(*F.pose(a, "point"), FadeIn(bolt, scale=0.4), rt=0.5)
        s.timed_play(Wiggle(bolt), rt=0.6)
    elif relation == "trade":
        item = I.icon(p.get("item", "share")).scale_to_fit_height(0.5).next_to(a, UP, buff=0.1)
        money = I.coin().scale(1.2).next_to(b, UP, buff=0.1)
        g.add(item, money)
        s.timed_play(FadeIn(item), FadeIn(money), rt=0.3)
        s.sfx("coins", -8)
        s.timed_play(item.animate(path_arc=-1.2).next_to(b, UP, buff=0.1),
                     money.animate(path_arc=-1.2).next_to(a, UP, buff=0.1), rt=1.0)
    elif relation == "talk" and p.get("quote"):
        card = _card(p["quote"], 14 * s.L.text_scale, max_width=s.L.W * 0.45).next_to(a, UP, buff=0.15)
        card.shift(RIGHT * 0.3)
        g.add(card)
        s.timed_play(FadeIn(card, shift=UP * 0.1), rt=0.4)
    return g


@template("crowd")
def crowd(s, p):
    """A crowd, a part of society or many people (investors, workers, a board).
    params: count (number of figures, 3-18), role (all in one role; mixed if omitted),
            name (small name tag above the group)"""
    n = max(3, min(18, int(p.get("count", 9))))
    roles = [p["role"]] if p.get("role") else ["generic", "shopkeeper", "worker", "woman", "investor", "peasant"]
    cols = min(n, 6 if s.L.vertical else 9)
    figs = VGroup(*[F.figure(roles[i % len(roles)], skin=i % 3) for i in range(n)])
    figs.arrange_in_grid(cols=cols, buff=(0.02, -0.25))
    figs.scale_to_fit_width(min(s.L.circle_r * 1.8, figs.width * s.L.figure_scale * 0.75))
    _plant(s, figs, 0)
    g = Group(figs)
    s.sfx("pop", -14)
    s.timed_play(FadeIn(figs, lag_ratio=0.06, shift=UP * 0.2), rt=1.0)
    if p.get("name"):
        tag = _pill(p["name"], NAME_TAG, 15).next_to(figs, UP, buff=0.12)
        g.add(tag)
        s.timed_play(FadeIn(tag), rt=0.3)
    return g


@template("map")
def map_view(s, p):
    """Country or region map with highlighted countries, city points and route arrows between them.
    params: countries [English Natural Earth names, e.g. "Italy", "Netherlands", "Spain", "Turkey"]: the map's focus
            highlight {country name: "orange"|"blue"|"red"}: countries to colour (default: the countries in orange)
            points [{name, lat, lon}]: labelled cities and places
            arrows [[i, j], ...]: dashed route arrows between points, by index in the points list (from i to j)"""
    colours = {"orange": ORANGE, "blue": BLUE, "red": RED}
    countries = p.get("countries") or list((p.get("highlight") or {}).keys())
    points = p.get("points") or []
    box = M.country_bounds(countries) if countries else None
    if points:
        lons, lats = [q["lon"] for q in points], [q["lat"] for q in points]
        box = (min(lons + ([box[0]] if box else [])), max(lons + ([box[1]] if box else [])),
               min(lats + ([box[2]] if box else [])), max(lats + ([box[3]] if box else [])))
    if not box:
        box = (-12, 40, 34, 60)
    pad = 0.12 * max(box[1] - box[0], box[3] - box[2], 4)
    box = (box[0] - pad, box[1] + pad, box[2] - pad, box[3] + pad)
    highlight = {c: colours.get(k, ORANGE)
                 for c, k in (p.get("highlight") or {c: "orange" for c in countries}).items()}
    drawn, _, project = M.draw(box, s.L.circle_center, s.L.circle_r * 1.75, highlight,
                               clip=(s.L.circle_center, s.L.circle_r * 0.99))
    g = Group(drawn)
    s.timed_play(FadeIn(drawn, lag_ratio=0.02), rt=0.9)
    pts = []
    for q in points:
        pos = _arr(project(q["lon"], q["lat"]))
        dot = Dot(pos, radius=0.05, color=RED)
        tag = _pill(q.get("name", ""), NAME_TAG, 11).next_to(dot, UP, buff=0.06)
        pts.append(pos)
        g.add(dot, tag)
        s.timed_play(GrowFromCenter(dot), FadeIn(tag, shift=DOWN * 0.05), rt=0.3)
    for i, j in p.get("arrows") or []:
        if i < len(pts) and j < len(pts):
            arc = ArcBetweenPoints(pts[i], pts[j], angle=-0.6)
            arrow = DashedVMobject(arc.copy().set_stroke(RED, 2.5), num_dashes=18)
            g.add(arrow)
            s.sfx("whoosh", -14)
            s.timed_play(Create(arrow), rt=0.7)
    return g


@template("image")
def image(s, p):
    """Real photo or painting, found automatically in freely licensed archives (Wikipedia, Wikimedia Commons,
    Openverse) and shown with a slow zoom. For real people, places, buildings, artworks, objects, documents and
    events that the sentences name or clearly evoke.
    params: queries (2-4 English search phrases, most specific first, e.g. ["Amsterdam harbour 17th century
            painting", "Dutch East India Company ships"]),
            entity (optional English Wikipedia title of the named person, place, organisation, event or work,
            e.g. "Dutch East India Company"; its lead image is tried first),
            caption (short caption under the image),
            frame: circle|rectangle, cutout: true removes the background around a person,
            pick (optional): the candidate to use, a "pick" value from `animate-studio images`
    If no fitting freely licensed image exists, the beat is drawn with an illustrated template instead."""
    path = (p.get("_image") or {}).get("path")
    if not path:
        return title(s, {"text": p.get("caption", "")})
    im = ImageMobject(path)
    grow = 1.08                     # total slow zoom over the beat; it ends exactly at the circle's size
    target = s.L.circle_r * 2 * (0.99 if p.get("frame", "circle") == "circle" else 0.92) / grow
    im.scale_to_fit_height(target) if im.height >= im.width else im.scale_to_fit_width(target)
    im.move_to(s.L.circle_center)
    im.set_z_index(-1)              # behind the ground, like the backdrop circle
    g = Group(im)
    s.timed_play(FadeIn(im), rt=0.7)
    rate = math.log(grow) / max(1.0, s.time_left())
    zoomed = [1.0]

    def zoom(m, dt):
        if zoomed[0] < grow:
            f = min(math.exp(rate * dt), grow / zoomed[0])
            zoomed[0] *= f
            m.scale(f, about_point=_arr(s.L.circle_center))
    im.add_updater(zoom)
    s.beat_updaters.append(im)
    below = []
    if p.get("caption"):
        cap = _pill(p["caption"], NAME_TAG, 15 * s.L.text_scale)
        cap.move_to(_arr(s.L.circle_center) + DOWN * (s.L.circle_r * 0.80))
        below.append(cap)
    credit = (p.get("_image") or {}).get("short_credit")
    if credit:
        # photo credit in the bottom-right corner of the frame, clear of subtitles and label bands
        note = make_text(credit, 10 * s.L.text_scale, "#ffffff")
        if note.width > s.L.W * 0.6:
            note.scale_to_fit_width(s.L.W * 0.6)
        margin = 1.6 * note.cap_height()
        center_on(note, [s.L.W / 2 - margin - note.width / 2, -s.L.H / 2 + margin + note.cap_height() / 2, 0])
        note.set_opacity(0.85)
        below.append(note)
    if below:
        under = VGroup(*below)
        g.add(under)
        s.timed_play(FadeIn(under), rt=0.3)
    return g


@template("timeline")
def timeline(s, p):
    """Timeline: 1 to 4 dates, each with a short note. For chronology, periods, repeated events.
    params: events [{year: "1602", text: "VOC kuruldu"}, ...]"""
    events = (p.get("events") or [])[:4]
    width = s.L.circle_r * 1.8
    y = s.L.circle_center[1] - 0.1
    line = Line([-width / 2, y, 0], [width / 2, y, 0], stroke_width=4, color=INK)
    g = Group(line)
    s.timed_play(Create(line), rt=0.5)
    slot = width / max(1, len(events))
    for i, e in enumerate(events):
        x = -width / 2 + slot * (i + 0.5)
        dot = Dot([x, y, 0], radius=0.07, color=RED)
        year = _pill(str(e.get("year", "")), RED, 17).next_to(dot, UP, buff=0.15)
        note = centered(e.get("text", "") or " ", 12 * s.L.text_scale, INK, True, 12).next_to(dot, DOWN, buff=0.15)
        if note.width > slot * 0.95:
            note.scale_to_fit_width(slot * 0.95)
        g.add(dot, year, note)
        s.sfx("tick", -10)
        s.timed_play(GrowFromCenter(dot), FadeIn(year, shift=DOWN * 0.1), FadeIn(note), rt=0.45)
        s.timed_wait(0.25)
    return g


@template("number")
def number(s, p):
    """A large number or statistic (an amount of money, a ratio, a head count).
    params: value (e.g. "6,4 milyon", "%40", "1.000"), unit (e.g. "florin", "kişi"),
            icon (see object; default coin_stack)"""
    ic = I.icon(p.get("icon", "coin_stack"))
    ic.scale_to_fit_height(s.L.circle_r * 0.55).move_to(_arr(s.L.circle_center) + UP * s.L.circle_r * 0.38)
    value = make_text(str(p.get("value", "")), 44 * s.L.text_scale, RED, weight="ULTRABOLD")
    if value.width > s.L.circle_r * 1.7:
        value.scale_to_fit_width(s.L.circle_r * 1.7)
    center_on(value, _arr(s.L.circle_center) + DOWN * s.L.circle_r * 0.15)
    g = Group(ic, value)
    s.sfx("coins", -8)
    s.timed_play(FadeIn(ic, shift=DOWN * 0.3, lag_ratio=0.05), rt=0.7)
    s.timed_play(Write(value), rt=0.6)
    if p.get("unit"):
        unit = place_below(make_text(tr_upper(p["unit"]), 18 * s.L.text_scale, INK, bold=True), value,
                           0.45 * value.cap_height())
        g.add(unit)
        s.timed_play(FadeIn(unit), rt=0.3)
    return g


@template("list")
def bullet_list(s, p):
    """List of 2 to 4 items that appear one by one across the narration. For enumerated features, rights, steps.
    params: items ["ordu", "kaleler", "donanma"] (each at most 4 words),
            icons (optional icon names in the same order as the items)"""
    items = (p.get("items") or [])[:4]
    icons = p.get("icons") or []
    rows = VGroup()
    for i, item in enumerate(items):
        row = VGroup()
        if i < len(icons):
            row.add(I.icon(icons[i]).scale_to_fit_height(0.32))
        row.add(_card(item, 15 * s.L.text_scale))
        rows.add(row.arrange(RIGHT, buff=0.12))
    rows.arrange(DOWN, buff=0.15, aligned_edge=LEFT)
    if rows.width < s.L.circle_r * 1.1:
        rows.scale_to_fit_width(s.L.circle_r * 1.1)
    if rows.height > s.L.circle_r * 1.5:
        rows.scale_to_fit_height(s.L.circle_r * 1.5)
    rows.move_to(s.L.circle_center)
    gap = max(0.2, (s.time_left() - 0.5) / max(1, len(items)) - 0.35)
    for i, row in enumerate(rows):
        s.sfx("tick", -10)
        s.timed_play(FadeIn(row, shift=RIGHT * 0.2), rt=0.35)
        if i < len(items) - 1:
            s.timed_wait(gap)
    return Group(rows)


@template("object")
def object_view(s, p):
    """Icon of an object or idea, with a label. params: icon (coin|coin_stack|ship|building|factory|train|car|castle|
    document|share|ledger|scales|clock|chart|chart_down|box|door|house|question|lightning|bank|goods|law|
    stock_exchange; chart is growth, chart_down is decline),
    name (short label under the icon), count (1-5, repeated side by side)"""
    n = max(1, min(5, int(p.get("count", 1))))
    group = VGroup(*[I.icon(p.get("icon", "box")) for _ in range(n)]).arrange(RIGHT, buff=0.15)
    group.scale_to_fit_height(s.L.circle_r * (0.8 if n == 1 else 0.45))
    if group.width > s.L.circle_r * 1.7:
        group.scale_to_fit_width(s.L.circle_r * 1.7)
    group.move_to(s.L.circle_center)
    g = Group(group)
    s.sfx("pop", -12)
    s.timed_play(FadeIn(group, scale=0.6, lag_ratio=0.2), rt=0.7)
    if p.get("name"):
        tag = _pill(p["name"], NAME_TAG, 15).next_to(group, DOWN, buff=0.15)
        g.add(tag)
        s.timed_play(FadeIn(tag), rt=0.3)
    return g
