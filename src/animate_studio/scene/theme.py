"""Colours, text style and layout. Flat illustration theme."""
from dataclasses import dataclass

from manim import BOLD, NORMAL, Text

BACKGROUND = "#ebe1cf"
CIRCLE = "#ddcdb0"
GROUND = {"green": ("#a7af8c", "#919c76"), "soil": ("#c8b290", "#b9a17e"), "grey": ("#b9b3a6", "#a49e91")}
INK = "#3a332c"
RED = "#b9473c"
ORANGE = "#d99a45"
BLUE = "#7a9bb0"
NAVY = "#3d4a5c"
GOLD = "#e2b84a"
PAPER = "#f6f0e2"
SUBTITLE_BOX = "#4d4741"
NAME_TAG = "#3d4452"
MAP_OTHER = "#e4d8bf"
MAP_BORDER = "#b9a888"

FONT = ""   # empty: system default; config.yaml -> look.font


def make_text(content, size=24, color=INK, bold=False):
    kw = {"font": FONT} if FONT else {}
    return Text(content, font_size=size, color=color, weight=BOLD if bold else NORMAL, **kw)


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
            self.subtitle_y = -self.H * 0.095                 # subtitles
            self.label_y = -self.H * 0.36                     # label band
            self.figure_scale = 0.85                          # figure scale
        else:
            self.circle_r = self.H * 0.36
            self.circle_center = (0.0, self.H * 0.06, 0.0)
            self.ground_y = -self.H * 0.2
            self.subtitle_y = -self.H * 0.31
            self.label_y = -self.H * 0.42
            self.figure_scale = 1.45
        self.vertical = vertical
        self.text_scale = 1.0 if vertical else 1.25
