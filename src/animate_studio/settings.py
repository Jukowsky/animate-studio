"""Settings and project paths."""
import os
import re

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.path.join(ROOT, "cache")      # downloaded images, map data, TTS models, sound effects
WORK = os.path.join(ROOT, "work")        # intermediate files per video (plan, audio, images)
OUTPUT = os.path.join(ROOT, "output")    # finished videos

# Manim frame size in scene units; the height is always 8
FORMATS = {
    "vertical": {"pixels": (1080, 1920), "frame": (4.5, 8.0)},
    "horizontal": {"pixels": (1920, 1080), "frame": (14.2222, 8.0)},
    "square": {"pixels": (1080, 1080), "frame": (8.0, 8.0)},
}
# quality: (pixel scale, frames per second)
# "youtube" is the server preset: 1280x720 at 25 fps keeps an 8 minute column under 30 minutes
# of rendering on one core (measured 2026-11-30)
QUALITY = {"low": (0.5, 15), "medium": (0.6667, 30), "youtube": (0.6667, 25), "high": (1.0, 30)}


def load(path=None):
    with open(path or os.path.join(ROOT, "config.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def slug(text):
    """ASCII folder and file name from a (Turkish) title."""
    s = text.replace("İ", "i").replace("I", "ı").lower()
    for a, b in zip("çğıöşüâîû", "cgiosuaiu"):
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:40] or "video"


def ensure_dir(*parts):
    path = os.path.join(*parts)
    os.makedirs(path, exist_ok=True)
    return path
