"""
Settings and paths.

The packaged default_config.yaml holds every key. A user config (--config, or ANIMATE_STUDIO_CONFIG) is
merged over it, so it only needs the keys it changes. work/, output/ and cache/ come from the config, then
from ANIMATE_STUDIO_WORK / _OUTPUT / _CACHE, and default to the current directory (never to the package's
install location).
"""
import os
import re

import yaml

PACKAGE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(PACKAGE, "default_config.yaml")

# Set by configure(); these defaults only apply to code that runs before it (tests, library use)
WORK = os.path.abspath("work")        # intermediate files per video (plan, audio, images)
OUTPUT = os.path.abspath("output")    # finished videos
CACHE = os.path.abspath("cache")      # TTS audio, images, map data, sound effects

# Manim frame size in scene units; the height is always 8
FORMATS = {
    "vertical": {"pixels": (1080, 1920), "frame": (4.5, 8.0)},
    "horizontal": {"pixels": (1920, 1080), "frame": (14.2222, 8.0)},
    "square": {"pixels": (1080, 1080), "frame": (8.0, 8.0)},
}
# quality: (pixel scale, frames per second)
# "youtube" is the server preset: 1280x720 at 25 fps keeps an 8 minute column under 30 minutes
# of rendering on one core (measured 2026-11-30)
# "preview" is what `animate-studio preview` uses: enough to judge every frame, fewer frames to draw
QUALITY = {"preview": (0.5, 10), "low": (0.5, 15), "medium": (0.6667, 30), "youtube": (0.6667, 25), "high": (1.0, 30)}


def _merge(base, extra):
    out = dict(base)
    for k, v in (extra or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load(path=None):
    """Defaults merged with the user config file, if any."""
    with open(DEFAULT_CONFIG, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    path = path or os.environ.get("ANIMATE_STUDIO_CONFIG")
    if path:
        with open(path, encoding="utf-8") as f:
            cfg = _merge(cfg, yaml.safe_load(f) or {})
    return cfg


def configure(cfg):
    """Resolves and stores the work, output and cache directories."""
    global WORK, OUTPUT, CACHE
    paths = cfg.get("paths") or {}

    def pick(key, env):
        return os.path.abspath(paths.get(key) or os.environ.get(env) or key)

    WORK = pick("work", "ANIMATE_STUDIO_WORK")
    OUTPUT = pick("output", "ANIMATE_STUDIO_OUTPUT")
    CACHE = pick("cache", "ANIMATE_STUDIO_CACHE")
    return WORK, OUTPUT, CACHE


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
