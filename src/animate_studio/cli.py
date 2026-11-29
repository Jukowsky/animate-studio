"""
Command line.

    animate-studio create article.txt                       # article to video in one step
    animate-studio create article.txt --format horizontal --quality low
    animate-studio plan article.txt                         # plan only; work/<name>/plan.json can be edited
    animate-studio render <name>                            # produce again with the edited plan
    animate-studio catalog                                  # print the template catalog
"""
import argparse
import json
import os
import shutil
import sys

from animate_studio import settings as S
from animate_studio import ui_strings as UI
from animate_studio.article import parse


def _load_article(path):
    with open(path, encoding="utf-8") as f:
        return parse(f.read())


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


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
            print("Plan: asking Claude...")
            plan = llm.build_plan(doc, cfg["planner"])
        except Exception as e:
            print(f"  Claude plan failed ({e.__class__.__name__}: {e}); using the rule-based plan")
    elif kind == "llm":
        print("  ANTHROPIC_API_KEY is missing or the anthropic package is not installed; using the rule-based plan")
    if plan is None:
        print("Plan: rule-based")
        plan = rules.build_plan(doc)
    return _validated(plan, doc)


def _produce(name, doc, plan, cfg, fmt, quality):
    from animate_studio.images.process import prepare_images
    from animate_studio.scene import theme
    from animate_studio.scene.video import render
    from animate_studio.tts.engines import CREDIT_NAMES
    from animate_studio.tts.narrate import narrate
    root = S.ensure_dir(S.WORK, name)
    if cfg.get("look", {}).get("font"):
        theme.FONT = cfg["look"]["font"]
    engine = cfg["tts"]["engine"]
    print(f"Narration: {engine}" + (f", {cfg['tts'].get('voice')}" if engine == "chirp3" else ""))
    timing = narrate(doc, plan, cfg["tts"], root, cfg.get("subtitles"))
    print("Finding images")
    images, sources, plan = prepare_images(plan, doc, root, cfg.get("images", {}), cfg.get("planner"))
    _write_json(os.path.join(root, "plan.json"), plan)      # beats without a fitting image were re-planned
    print(f"  {len(images)} real image(s)")
    article_source = cfg.get("article", {}).get("source")
    sources = ([UI.TEXT_CREDIT.format(article_source)] if article_source else []) + sources
    sources.append(UI.MAP_CREDIT)
    sources.append(UI.VOICE_CREDIT.format(CREDIT_NAMES.get(engine, engine)))
    with open(os.path.join(root, "sources.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(sources) + "\n")
    print(f"Render: {fmt}, {quality}")
    data = {"plan": plan, "timing": timing, "images": images, "sources": sources, "look": cfg.get("look", {}),
            "work": root}
    out = os.path.join(S.ensure_dir(S.OUTPUT), f"{name}_{fmt}_{quality}.mp4")
    render(data, fmt, quality, root, out)
    print(f"Done: {os.path.relpath(out)}")
    return out


def main(argv=None):
    from animate_studio.tts.chirp import ChirpError
    try:
        return _main(argv)
    except ChirpError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _main(argv=None):
    from animate_studio.tts.engines import ENGINES
    ap = argparse.ArgumentParser(prog="animate-studio", description="Narrated explainer video from an article")
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("create", "plan"):
        c = sub.add_parser(name)
        c.add_argument("article")
        c.add_argument("--name")
        c.add_argument("--planner", choices=["auto", "llm", "rules"])
    r = sub.add_parser("render")
    r.add_argument("name")
    for c in (sub.choices["create"], r):
        c.add_argument("--format", default=None, choices=list(S.FORMATS))
        c.add_argument("--quality", default=None, choices=list(S.QUALITY))
        c.add_argument("--tts", choices=list(ENGINES))
        c.add_argument("--voice", help="Chirp 3 voice name, e.g. tr-TR-Chirp3-HD-Kore")
        c.add_argument("--plan", help="use an existing plan.json")
    sub.add_parser("catalog")
    a = ap.parse_args(argv)

    if a.command == "catalog":
        from animate_studio.scene.templates import catalog
        print(catalog())
        return
    cfg = S.load()
    if getattr(a, "tts", None):
        cfg["tts"]["engine"] = a.tts
    if getattr(a, "voice", None):
        cfg["tts"]["voice"] = a.voice
    fmt = getattr(a, "format", None) or cfg["video"]["format"]
    quality = getattr(a, "quality", None) or cfg["video"]["quality"]

    if a.command in ("create", "plan"):
        doc = _load_article(a.article)
        name = a.name or S.slug(doc.get("title") or os.path.splitext(os.path.basename(a.article))[0])
        root = S.ensure_dir(S.WORK, name)
        shutil.copy(a.article, os.path.join(root, "article.txt"))
        _write_json(os.path.join(root, "article.json"), doc)
        if getattr(a, "plan", None):
            plan = _validated(_read_json(a.plan), doc)
        else:
            plan = _make_plan(doc, cfg, a.planner)
        _write_json(os.path.join(root, "plan.json"), plan)
        print(f"{len(doc['sentences'])} sentences, {len(plan['beats'])} beats -> {os.path.relpath(root)}/plan.json")
        if a.command == "create":
            _produce(name, doc, plan, cfg, fmt, quality)
    elif a.command == "render":
        root = os.path.join(S.WORK, a.name)
        doc = _read_json(os.path.join(root, "article.json"))
        plan = _validated(_read_json(a.plan or os.path.join(root, "plan.json")), doc)
        _produce(a.name, doc, plan, cfg, fmt, quality)


if __name__ == "__main__":
    sys.exit(main())
