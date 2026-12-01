"""
Preflight checks. `create` runs the critical ones before synthesis (fail fast, nothing billed for a run
that cannot finish); `animate-studio check` runs them all, for setting up a server.

Each check returns ("ok" | "warn" | "fail", detail). A "fail" stops a run; a "warn" degrades it.
"""
import os
import sys
import tempfile

from animate_studio import settings as S


def _writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path):
            pass
        return "ok", path
    except OSError as e:
        return "fail", f"{path} is not writable ({e.__class__.__name__})"


def python_version():
    ok = sys.version_info >= (3, 10)
    return ("ok" if ok else "fail"), f"Python {sys.version.split()[0]}" + ("" if ok else " (3.10 or newer needed)")


def directories():
    results = [_writable(p) for p in (S.WORK, S.OUTPUT, S.CACHE)]
    failed = [d for s, d in results if s == "fail"]
    return ("fail", "; ".join(failed)) if failed else ("ok", f"work {S.WORK}, output {S.OUTPUT}, cache {S.CACHE}")


def voice(cfg, network=True):
    engine = cfg["tts"]["engine"]
    if engine == "chirp3":
        from animate_studio.tts import chirp
        try:
            chirp.credentials_path()
            if network:
                chirp.check()
        except chirp.ChirpError as e:
            return "fail", str(e)
        return "ok", f"Chirp 3 HD, voice {cfg['tts'].get('voice') or chirp.DEFAULT_VOICE}" + \
            ("" if network else " (credentials file found, token not checked)")
    if engine == "espeak":
        from animate_studio.tts.engines import espeak_binary
        try:
            return "warn", f"espeak-ng at {espeak_binary()} (robotic: tests only, never publish)"
        except RuntimeError as e:
            return "fail", str(e)
    from animate_studio.tts.engines import ENGINES
    return ("ok" if engine in ENGINES else "fail"), f"engine {engine}"


def rendering():
    try:
        from animate_studio.scene import theme
        theme.make_text("Deneme İŞÇĞÜÖ", 20)
    except Exception as e:
        return "fail", f"Manim, Cairo or Pango is not working ({e.__class__.__name__}: {e})"
    return "ok", f"Manim text rendering with {theme.FONT}"


def font():
    from animate_studio.scene import theme
    theme.register_fonts()
    if theme.FONT != "Montserrat" or not theme.registered_at_runtime:
        return "ok", f"{theme.FONT} is installed"
    return "warn", ("Montserrat is not installed system-wide, so it is registered per run. On Windows every new "
                    "text then takes about 5 s and keeps about 128 MB that is never freed (measured 2026-12-01): "
                    "a video longer than a few minutes runs out of memory. Install the files in "
                    "animate_studio/assets/fonts (see docs/DEPLOY.md) or set look.font to an installed family, "
                    "e.g. \"Segoe UI\".")


def claude(cfg):
    from animate_studio.images.choose import claude_available
    if claude_available():
        return "ok", f"Claude ({cfg['planner'].get('model')}) plans the video and picks images"
    return "warn", ("ANTHROPIC_API_KEY not set or the anthropic package missing: rule-based planner and "
                    "heuristic image choice")


def image_sources(cfg):
    from animate_studio.images import sources
    sources.set_user_agent((cfg.get("images") or {}).get("user_agent"))
    if not sources._identified():
        return "warn", ("no contact information in images.user_agent: Wikimedia allows 10 requests per "
                        "minute (200 with it), so image search is slower")
    return "ok", "image API User-Agent carries contact information"


def run(cfg, full=True, network=True):
    """[(name, status, detail)] for the configured run."""
    checks = [("python", python_version), ("directories", directories),
              ("voice", lambda: voice(cfg, network))]
    if full:
        checks += [("rendering", rendering), ("font", font), ("claude", lambda: claude(cfg)),
                   ("images", lambda: image_sources(cfg))]
    return [(name, *fn()) for name, fn in checks]


def failed(results):
    return [r for r in results if r[1] == "fail"]
