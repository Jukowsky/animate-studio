"""
Command line.

    animate-studio create article.txt [--name ID] [--output FILE.mp4] [--config FILE] [--voice NAME]
    animate-studio create article.txt --format vertical --quality low
    animate-studio plan article.txt          # plan only; work/<name>/plan.json can be edited
    animate-studio render <name>             # produce again with the (edited) plan
    animate-studio catalog                   # directing rules and template catalog (what a plan writer reads)
    animate-studio check                     # verify credentials, libraries, fonts and directories

For a plan written by hand or by Claude Code (the skills in .claude/skills/):
    animate-studio start article.txt         # parse; print the run name and the numbered sentences
    animate-studio lint <name>               # report problems in work/<name>/plan.json (exit 1 on errors)
    animate-studio images <name>             # candidate sheets for the image beats, to pick from
    animate-studio preview <name>            # silent quick render with the draft voice + one frame per beat

Exit code 0 on success (create and render print the path of the video on stdout), 1 on failure with the
reason logged on stderr. Without --output the path is <output>/<name>_<format>_<quality>.mp4.
"""
import argparse
import json
import logging
import os
import shutil
import sys
import warnings

from animate_studio import settings as S
from animate_studio import ui_strings as UI

log = logging.getLogger("animate_studio")


class RunError(RuntimeError):
    """A run cannot continue; the message says why."""


class _StderrHandler(logging.StreamHandler):
    """Writes to whatever sys.stderr is at the moment (tests and embedding programs swap it)."""

    @property
    def stream(self):
        return sys.stderr

    @stream.setter
    def stream(self, value):
        pass


def setup_logging(level):
    log.setLevel(level)
    if not any(isinstance(h, _StderrHandler) for h in log.handlers):
        handler = _StderrHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%H:%M:%S"))
        log.addHandler(handler)
    log.propagate = False
    # pydub (imported by Manim) warns about ffmpeg; Manim uses PyAV, so the warning is noise
    warnings.filterwarnings("ignore", message="Couldn't find ffmpeg or avconv")


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def _load_article(path):
    from animate_studio.article import parse
    with open(path, encoding="utf-8") as f:
        doc = parse(f.read())
    if not doc["sentences"]:
        raise RunError(f"no sentences found in {path}")
    return doc


def _validated(plan, doc):
    from animate_studio.plan import rules
    from animate_studio.plan.schema import validate
    return validate(plan, doc, fallback=rules.choose)


def _make_plan(doc, cfg, kind):
    from animate_studio.plan import llm, rules
    kind = kind or cfg["planner"].get("kind", "auto")
    plan = None
    if kind in ("auto", "llm") and llm.available():
        try:
            log.info("Plan: asking Claude (%s)", cfg["planner"].get("model"))
            plan = llm.build_plan(doc, cfg["planner"])
        except Exception as e:
            log.warning("Claude plan failed (%s: %s); using the rule-based plan", e.__class__.__name__, e)
    elif kind == "llm":
        log.warning("ANTHROPIC_API_KEY is missing or the anthropic package is not installed; rule-based plan")
    if plan is None:
        log.info("Plan: rule-based")
        plan = rules.build_plan(doc)
    return _validated(plan, doc)


def _run_root(name):
    root = os.path.join(S.WORK, name)
    if not os.path.exists(os.path.join(root, "article.json")):
        raise RunError(f"no run named {name!r} in {S.WORK}; start one with `animate-studio start article.txt`")
    return root


def _raw_plan(root, path=None):
    path = path or os.path.join(root, "plan.json")
    if not os.path.exists(path):
        raise RunError(f"no plan at {path}")
    try:
        return _read_json(path)
    except ValueError as e:
        raise RunError(f"{path} is not valid JSON ({e})")


def _lint(root, plan, doc, fmt):
    from animate_studio.images.process import picks_by_search
    from animate_studio.plan.lint import lint
    return lint(plan, doc, picks_by_search(root), fmt)


def _log_lint(problems):
    for level, where, msg in problems:
        log.warning("plan %s %s: %s", level, where, msg)


def _preflight(cfg):
    from animate_studio import checks
    results = checks.run(cfg, full=False)
    for name, status, detail in results:
        (log.error if status == "fail" else log.debug)("check %s: %s", name, detail)
    if checks.failed(results):
        raise RunError("preflight checks failed; run `animate-studio check` for details")


def _produce(name, doc, plan, cfg, fmt, quality, output=None, save_plan=True):
    """Narration, images and render. Returns (video path, what was rendered: plan, timing, images, the beat
    start times the scene recorded). save_plan writes the plan back with beats that found no image re-planned;
    a preview leaves the writer's plan alone."""
    from animate_studio.images.process import prepare_images
    from animate_studio.scene import theme
    from animate_studio.scene.video import render
    from animate_studio.tts.engines import CREDIT_NAMES
    from animate_studio.tts.narrate import narrate
    root = S.ensure_dir(S.WORK, name)
    if cfg.get("look", {}).get("font"):
        theme.FONT = cfg["look"]["font"]
    engine = cfg["tts"]["engine"]
    log.info("Narration: %s%s", engine, f", {cfg['tts'].get('voice')}" if engine == "chirp3" else "")
    timing = narrate(doc, plan, cfg["tts"], root, cfg.get("subtitles"))
    log.info("Finding images")
    images, sources, plan = prepare_images(plan, doc, root, cfg.get("images", {}), cfg.get("planner"))
    if save_plan:
        _write_json(os.path.join(root, "plan.json"), plan)  # beats without a fitting image were re-planned
    log.info("  %d real image(s)", len(images))
    text_source = cfg.get("article", {}).get("source") or (
        UI.NEWSTTS_SOURCE.format(author=doc["author"]) if doc.get("author") else "")
    sources = ([UI.TEXT_CREDIT.format(text_source)] if text_source else []) + sources
    sources.append(UI.MAP_CREDIT)
    from animate_studio.tts.engines import PREVIEW_ONLY
    sources.append(UI.DRAFT_VOICE_CREDIT if engine in PREVIEW_ONLY
                   else UI.VOICE_CREDIT.format(CREDIT_NAMES.get(engine, engine)))
    with open(os.path.join(root, "sources.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(sources) + "\n")
    log.info("Render: %s, %s", fmt, quality)
    data = {"plan": plan, "timing": timing, "images": images, "sources": sources, "look": cfg.get("look", {}),
            "work": root}
    out = os.path.abspath(output) if output else os.path.join(S.ensure_dir(S.OUTPUT), f"{name}_{fmt}_{quality}.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    render(data, fmt, quality, root, out)
    log.info("Done: %s", out)
    return out, data


def _check(cfg):
    from animate_studio import checks
    results = checks.run(cfg)
    marks = {"ok": "ok  ", "warn": "warn", "fail": "FAIL"}
    for name, status, detail in results:
        print(f"[{marks[status]}] {name:<12} {detail}")
    return 1 if checks.failed(results) else 0


def build_parser():
    from animate_studio.tts.engines import ENGINES, PREVIEW_ONLY
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", help="config file merged over the packaged defaults")
    common.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    ap = argparse.ArgumentParser(prog="animate-studio", description="Narrated explainer video from a Turkish article")
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("create", "plan", "start"):
        c = sub.add_parser(name, parents=[common])
        c.add_argument("article")
        c.add_argument("--name", help="run name (folder under work/); default: from the title")
        if name != "start":
            c.add_argument("--planner", choices=["auto", "llm", "rules"])
    r = sub.add_parser("render", parents=[common])
    r.add_argument("name")
    pv = sub.add_parser("preview", parents=[common])
    pv.add_argument("name")
    for c in (sub.choices["create"], r):
        c.add_argument("--output", help="path of the video file to write")
        c.add_argument("--tts", choices=[e for e in ENGINES if e not in PREVIEW_ONLY])
        c.add_argument("--voice", help="Chirp 3 voice name, e.g. tr-TR-Chirp3-HD-Kore")
    for c in (sub.choices["create"], sub.choices["plan"], r, pv):
        c.add_argument("--plan", help="use this plan file instead of making one or reading work/<name>/plan.json")
    for c in (sub.choices["create"], r, pv):
        c.add_argument("--format", default=None, choices=list(S.FORMATS))
        c.add_argument("--quality", default=None, choices=list(S.QUALITY))
    for name in ("lint", "images"):
        c = sub.add_parser(name, parents=[common])
        c.add_argument("name")
        c.add_argument("--plan", help="use this plan file instead of work/<name>/plan.json")
    sub.choices["lint"].add_argument("--format", default=None, choices=list(S.FORMATS),
                                     help="format whose text lengths are checked (default: the configured one)")
    sub.add_parser("catalog", parents=[common])
    sub.add_parser("check", parents=[common])
    return ap


def _utf8_console():
    """Turkish text on a Windows console that defaults to a legacy code page."""
    for stream in (sys.stdout, sys.stderr):
        try:
            if (stream.encoding or "").lower().replace("-", "") != "utf8":
                stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    _utf8_console()
    a = build_parser().parse_args(argv)
    try:
        cfg = S.load(a.config)
    except (OSError, ValueError) as e:
        print(f"Error: cannot read the config ({e})", file=sys.stderr)
        return 1
    setup_logging(logging.DEBUG if a.verbose else getattr(logging, str(cfg.get("log_level", "INFO")).upper(), 20))
    S.configure(cfg)
    try:
        return _run(a, cfg)
    except KeyboardInterrupt:
        log.error("interrupted")
        return 130
    except Exception as e:
        from animate_studio.tts.chirp import ChirpError
        if isinstance(e, (RunError, ChirpError)):
            log.error("%s", e)
        else:
            log.error("failed: %s: %s", e.__class__.__name__, e)
            log.debug("details", exc_info=True)
        return 1


def _run(a, cfg):
    if a.command == "catalog":
        from animate_studio.plan.directing import brief
        print(brief())
        return 0
    if a.command == "check":
        return _check(cfg)
    if a.command == "start":
        return _start(a)
    if a.command in ("lint", "images"):
        return _lint_or_images(a, cfg)
    if getattr(a, "tts", None):
        cfg["tts"]["engine"] = a.tts
    if getattr(a, "voice", None):
        cfg["tts"]["voice"] = a.voice
    fmt = getattr(a, "format", None) or cfg["video"]["format"]
    quality = getattr(a, "quality", None) or cfg["video"]["quality"]
    if a.command == "preview":
        return _preview(a, cfg, fmt, getattr(a, "quality", None) or "preview")
    from animate_studio.tts.engines import PREVIEW_ONLY
    if a.command in ("create", "render") and cfg["tts"]["engine"] in PREVIEW_ONLY:
        raise RunError(f"the {cfg['tts']['engine']} voice is for previews only; "
                       "use `animate-studio preview`, or a real voice (chirp3) for a video")

    if a.command in ("create", "plan"):
        doc = _load_article(a.article)
        name = a.name or S.slug(doc.get("title") or os.path.splitext(os.path.basename(a.article))[0])
        if a.command == "create":
            _preflight(cfg)
        root = S.ensure_dir(S.WORK, name)
        if os.path.abspath(a.article) != os.path.abspath(os.path.join(root, "article.txt")):
            shutil.copy(a.article, os.path.join(root, "article.txt"))
        _write_json(os.path.join(root, "article.json"), doc)
        plan = _validated(_read_json(a.plan), doc) if getattr(a, "plan", None) else _make_plan(doc, cfg, a.planner)
        _write_json(os.path.join(root, "plan.json"), plan)
        log.info("%d sentences, %d beats -> %s", len(doc["sentences"]), len(plan["beats"]),
                 os.path.join(root, "plan.json"))
        if a.command == "create":
            print(_produce(name, doc, plan, cfg, fmt, quality, a.output)[0])
        return 0

    # render
    root = _run_root(a.name)
    _preflight(cfg)
    doc = _read_json(os.path.join(root, "article.json"))
    raw = _raw_plan(root, a.plan)
    _log_lint(_lint(root, raw, doc, fmt))
    print(_produce(a.name, doc, _validated(raw, doc), cfg, fmt, quality, a.output)[0])
    return 0


def _start(a):
    """Parses an article for a hand-written plan: work/<name>/article.json, and the numbered sentences on
    stdout. An existing plan.json is left alone."""
    from animate_studio.plan.directing import numbered
    doc = _load_article(a.article)
    name = a.name or S.slug(doc.get("title") or os.path.splitext(os.path.basename(a.article))[0])
    root = S.ensure_dir(S.WORK, name)
    if os.path.abspath(a.article) != os.path.abspath(os.path.join(root, "article.txt")):
        shutil.copy(a.article, os.path.join(root, "article.txt"))
    _write_json(os.path.join(root, "article.json"), doc)
    plan = os.path.join(root, "plan.json")
    print(f"name: {name}")
    print(f"plan file: {plan}" + (" (exists)" if os.path.exists(plan) else " (to write)"))
    print(f"title: {doc.get('title') or '-'}")
    if doc.get("author"):
        print(f"author: {doc['author']}")
    if doc.get("intro"):
        print(f"narrated over the opening title card, leave out of the plan: {doc['intro']}")
    print(f"sentences: {len(doc['sentences'])} (number in square brackets, section in parentheses)")
    print()
    print(numbered(doc))
    return 0


def _lint_or_images(a, cfg):
    from animate_studio.plan.lint import report
    root = _run_root(a.name)
    doc = _read_json(os.path.join(root, "article.json"))
    raw = _raw_plan(root, a.plan)
    if a.command == "images":
        from animate_studio.images.process import candidate_sheets
        if not isinstance(raw, dict) or not isinstance(raw.get("beats"), list):
            raise RunError("the plan has no beats; run `animate-studio lint` first")
        searches = candidate_sheets(_validated(raw, doc), doc, root, cfg.get("images", {}))
        for s in searches:
            print(f"b{s['beat']} sentences {s['sentences']}: {len(s['candidates'])} candidate(s)"
                  + (f" -> {s['sheet']}" if s["sheet"] else " (none: use an illustrated template)"))
        print(f"pick values and details: {os.path.join(root, 'candidates.json')}")
        return 0
    problems = _lint(root, raw, doc, a.format or cfg["video"]["format"])
    errors = sum(1 for p in problems if p[0] == "error")
    print(report(problems) or "plan is clean")
    if problems:
        print()
        print(f"{errors} error(s), {len(problems) - errors} warning(s)")
    return 1 if errors else 0


def _preview(a, cfg, fmt, quality):
    from animate_studio import preview
    root = _run_root(a.name)
    doc = _read_json(os.path.join(root, "article.json"))
    raw = _raw_plan(root, a.plan)
    _log_lint(_lint(root, raw, doc, fmt))
    cfg["tts"]["engine"] = "draft"
    _preflight(cfg)
    planned = _validated(raw, doc)
    rendered = os.path.join(root, f"preview_{fmt}_with_audio.mp4")
    _, data = _produce(a.name, doc, planned, cfg, fmt, quality, rendered, save_plan=False)
    replanned = [b["id"] for b, p in zip(data["plan"]["beats"], planned["beats"])
                 if b.get("template") != p.get("template")]
    video, sheet = preview.finish(rendered, data, root, fmt)
    if replanned:
        print("no fitting image, drawn with an illustration instead: " + ", ".join(f"b{i}" for i in replanned))
    print(f"video: {video}")
    print(f"frames: {sheet}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
