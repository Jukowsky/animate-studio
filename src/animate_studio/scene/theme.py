"""
Colours, text and layout. Flat illustration theme.

Text is set in Montserrat (SIL Open Font License, bundled in assets/fonts and registered at import, so the
dev machine and the server render identically). Text is positioned by font metrics, not by its ink box:
make_text() measures the baseline and cap height of every text with an invisible reference "H", so a label
with dotted capitals (İ, Ü, Ö), cedillas (Ş, Ç) or descenders sits exactly where a plain one does.
"""
import glob
import os
from dataclasses import dataclass

import numpy as np
from manim import UP, RoundedRectangle, Text, VGroup

BACKGROUND = "#ebe1cf"
CIRCLE = "#ddcdb0"
GROUND = {"green": ("#a7af8c", "#919c76"), "soil": ("#c8b290", "#b9a17e"), "grey": ("#b9b3a6", "#a49e91")}
INK = "#3a332c"
MUTED = "#6b6158"
RED = "#b9473c"
ORANGE = "#d99a45"
BLUE = "#7a9bb0"
NAVY = "#3d4a5c"
GOLD = "#f2c14e"
PAPER = "#f6f0e2"
SUBTITLE_BOX = "#2f2a26"
NAME_TAG = "#3d4452"
MAP_OTHER = "#e4d8bf"
MAP_BORDER = "#b9a888"

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "fonts")
FONT = "Montserrat"          # config.yaml look.font overrides it
LEADING = 1.75               # distance between baselines, in cap heights
_registered = False
registered_at_runtime = False   # True when the bundled fonts had to be registered (not installed)


def font_installed(family=None):
    """True if the font family is installed on the system (the fast path)."""
    import manimpango
    return (family or FONT) in manimpango.list_fonts()


def register_fonts():
    """Makes the bundled fonts available to Pango for this process, unless the family is installed.
    Install the fonts on any machine that renders often (see README): on Windows, registering them per
    process makes every text noticeably slower to lay out."""
    global _registered, registered_at_runtime
    if _registered:
        return
    _registered = True
    if FONT != "Montserrat" or font_installed():
        return
    import manimpango
    for path in sorted(glob.glob(os.path.join(FONT_DIR, "*.ttf"))):
        manimpango.register_font(path)
    registered_at_runtime = True


class Label(VGroup):
    """Text glyphs plus their font metrics. band_offset: from the ink centre to the middle of the cap band
    (baseline to cap height); ref_height: ink height when measured, so both scale with the text."""
    band_offset = 0.0
    cap = 0.0
    ref_height = 0.0

    def _k(self):
        return self.height / self.ref_height if self.ref_height else 1.0

    def band_center(self):
        return self.get_center() + UP * self.band_offset * self._k()

    def cap_height(self):
        return self.cap * self._k()

    def baseline(self):
        """Baseline of the last line."""
        return self.band_center()[1] - band_span(self) / 2

    def cap_top(self):
        """Cap height of the first line."""
        return self.band_center()[1] + band_span(self) / 2


def _purge_broken_text_cache():
    """Removes unreadable SVGs from Manim's text cache (left behind by a run killed while writing)."""
    import xml.etree.ElementTree as ET
    from manim import config
    for path in glob.glob(os.path.join(config.get_dir("text_dir"), "*.svg")):
        try:
            ET.parse(path)
        except (ET.ParseError, OSError):
            try:
                os.remove(path)
            except OSError:
                pass


TEXT_ATTEMPTS = 4


def _text(content, **kw):
    """Text() with a guard for empty cache files. Now and then (seen during renders, never in isolation)
    Pango has not finished writing a text's SVG when Manim reads it, or a killed run left an empty one.
    Waiting a moment lets the file be completed or removed; then the text is laid out again."""
    import gc
    import time
    import xml.etree.ElementTree as ET
    for attempt in range(TEXT_ATTEMPTS):
        try:
            return Text(content, **kw)
        except ET.ParseError:
            if attempt == TEXT_ATTEMPTS - 1:
                raise
            gc.collect()
            time.sleep(0.2 * (attempt + 1))
            _purge_broken_text_cache()


def make_text(content, size=24, color=INK, bold=False, weight=None):
    """One line of text as a Label. Use this for all text (never call Text directly)."""
    register_fonts()
    weight = weight or ("BOLD" if bold else "NORMAL")
    probe = _text("H" + str(content), font=FONT, font_size=size, color=color, weight=weight, disable_ligatures=True)
    ref, glyphs = probe.submobjects[0], probe.submobjects[1:]
    label = Label(*glyphs)
    band_mid = (ref.get_top()[1] + ref.get_bottom()[1]) / 2
    if glyphs:
        label.band_offset = band_mid - label.get_center()[1]
        label.ref_height = label.height
    else:                                   # empty text: keep the metrics on an empty, positioned group
        label.move_to(ref.get_center())
    label.cap = ref.height
    return label


def center_on(label, point):
    """Moves a Label so the middle of its cap band is at point (optical centre)."""
    point = np.array(point, dtype=float)
    if not isinstance(label, Label) or len(label.submobjects) == 0:
        return label.move_to(point)
    label.shift(point - label.band_center())
    return label


def stack(lines, leading=LEADING):
    """Lines centred horizontally with evenly spaced baselines (not ink boxes). Returns a Label."""
    block = Label(*lines)
    if not lines:
        return block
    cap = max(line.cap_height() for line in lines)
    for i, line in enumerate(lines):
        center_on(line, [0, -i * leading * cap, 0])
    first, last = lines[0].band_center()[1], lines[-1].band_center()[1]
    block.band_offset = (first + last) / 2 - block.get_center()[1]
    block.ref_height = block.height
    block.cap = cap
    block.span = (first - last) + cap        # cap top of the first line to the baseline of the last
    return block


def band_span(label):
    """Height from the first cap top to the last baseline, at the label's current scale."""
    span = getattr(label, "span", None) or label.cap
    return span * label._k() if isinstance(label, Label) else label.height


def place_below(label, above, gap):
    """Puts label's first cap top `gap` below the last baseline of `above` (both Labels, one or more
    lines), centred horizontally."""
    y = above.baseline() - gap - band_span(label) / 2
    return center_on(label, [above.get_center()[0], y, 0])


def boxed(label, fill, pad_x, pad_y, radius, **style):
    """A rounded box sized from the label's metrics (same height for any letters), label centred inside."""
    box = RoundedRectangle(width=label.width + 2 * pad_x, height=band_span(label) + 2 * pad_y,
                           corner_radius=radius, fill_color=fill, fill_opacity=style.pop("opacity", 1),
                           stroke_width=style.pop("stroke_width", 0), **style)
    center_on(label, box.get_center())
    return VGroup(box, label)


def pill(content, color=NAME_TAG, size=13, text_color="#ffffff"):
    """Small capitalised name tag."""
    from animate_studio.article import tr_upper
    t = make_text(tr_upper(content), size, text_color, weight="BOLD")
    c = t.cap_height()
    return boxed(t, color, pad_x=0.75 * c, pad_y=0.55 * c, radius=0.3 * c)


@dataclass
class Layout:
    """Positions for a frame size. Works for vertical (9:16), horizontal (16:9) and square."""
    W: float
    H: float

    def __post_init__(self):
        vertical = self.H > self.W * 1.2
        if vertical:
            self.circle_r = self.W * 0.44                     # circle radius
            self.circle_center = (0.0, self.H * 0.165, 0.0)   # circle centre
            self.ground_y = -self.H * 0.04                    # top edge of the ground
            self.subtitle_y = -self.H * 0.115                 # subtitles
            self.label_y = -self.H * 0.36                     # label band
            self.figure_scale = 0.85                          # figure scale
        else:
            self.circle_r = self.H * 0.36
            self.circle_center = (0.0, self.H * 0.06, 0.0)
            self.ground_y = -self.H * 0.2
            self.subtitle_y = -self.H * 0.31
            self.label_y = -self.H * 0.425
            self.figure_scale = 1.45
        self.vertical = vertical
        self.text_scale = 1.0 if vertical else 1.25
