"""
Real images for the image beats of a plan: find candidates, pick one, download and prepare it
(square crop, circle mask, warm tone, optional background removal), and collect the credits.

When no candidate fits, the beat is re-planned with the rule-based template for its text, so it shows a
figure, icon, map or number instead. A placeholder never reaches a video.
"""
import logging
import os

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from animate_studio import ui_strings as UI

log = logging.getLogger(__name__)


def prepare(src, out, frame="circle", cutout=False, warm=True, size=1400):
    im = Image.open(src).convert("RGB")
    im = ImageOps.exif_transpose(im)
    if cutout:
        try:
            from rembg import remove
            im = remove(im)
        except Exception as e:
            log.warning("background removal failed (%s), using the full image", e.__class__.__name__)
    if warm and im.mode == "RGB":
        a = np.asarray(im).astype(np.float32)
        grey = a.mean(axis=2, keepdims=True)
        tone = np.concatenate([grey * 1.07 + 12, grey * 0.98 + 6, grey * 0.82], axis=2)
        a = np.clip(a * 0.55 + tone * 0.45, 0, 255).astype(np.uint8)
        im = Image.fromarray(a)
    if frame == "circle":
        k = min(im.size)
        left, top = (im.width - k) // 2, max(0, (im.height - k) // 3)
        im = im.crop((left, top, left + k, top + k)).resize((size, size), Image.LANCZOS).convert("RGBA")
        mask = Image.new("L", (size * 2, size * 2), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, size * 2, size * 2], fill=255)
        mask = mask.resize((size, size), Image.LANCZOS)
        if im.mode == "RGBA":
            mask = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(im.split()[3])))
        im.putalpha(mask)
    else:
        im.thumbnail((size, size))
        im = ImageOps.expand(im.convert("RGB"), border=max(8, size // 70), fill="#f6f0e2").convert("RGBA")
    im.save(out)
    return out


def credit(c):
    """Line for the closing card and sources.txt."""
    return f"{c['title']} | {c.get('author') or UI.UNKNOWN_AUTHOR} | {c['license']} | {c['provider']}"


def short_credit(c):
    """Small credit under the image."""
    return f"{(c.get('author') or c['provider'])[:40]}, {c['license']}"


def queries_of(params):
    queries = [q for q in (params.get("queries") or []) if isinstance(q, str) and q.strip()]
    if params.get("query"):
        queries.insert(0, params["query"])
    if not queries and not params.get("entity") and params.get("caption"):
        queries = [params["caption"]]
    return queries[:4]


def find_image(text, params, settings):
    """(candidate, local path) for an image beat, or (None, None)."""
    from animate_studio.images import choose, sources
    queries, entity = queries_of(params), params.get("entity")
    cands = sources.candidates(queries, entity)
    usable, thumbs = cands, []
    if cands and settings.get("chooser", "auto") != "heuristic" and choose.claude_available():
        # Claude looks at thumbnails: only the most promising few are downloaded and shown
        best = sorted(cands, key=lambda c: choose.score(c, queries, entity), reverse=True)[:choose.MAX_SHOWN]
        usable = []
        for c in best:
            try:
                thumbs.append(sources.download(c["thumb"]))
                usable.append(c)
            except Exception as e:
                log.debug("thumbnail failed for %s (%s)", c["title"], e.__class__.__name__)
    i = choose.pick(text, params.get("caption"), queries, entity, usable, thumbs, settings)
    if i is None:
        return None, None
    chosen = usable[i]
    try:
        return chosen, sources.download(chosen["url"])
    except Exception as e:
        log.warning("download failed for %s (%s)", chosen["title"], e.__class__.__name__)
        return None, None


def prepare_images(plan, doc, root, settings, planner_settings=None):
    """Finds and prepares the images of a plan. Returns (images {beat_id: info}, credits, plan); beats without
    a fitting image come back re-planned with the rule-based template."""
    from animate_studio.images import sources
    from animate_studio.plan import rules
    sources.set_user_agent(settings.get("user_agent"))
    choose_settings = {"chooser": settings.get("chooser", "auto"),
                       "model": (planner_settings or {}).get("model", "claude-sonnet-5-5")}
    target = os.path.join(root, "images")
    os.makedirs(target, exist_ok=True)
    images, credits, beats = {}, [], []
    for b in plan["beats"]:
        if b.get("template") != "image":
            beats.append(b)
            continue
        p = b.get("params") or {}
        text = " ".join(doc["sentences"][i]["text"] for i in b["sentences"])
        chosen, path = find_image(text, p, settings) if settings.get("download", True) else (None, None)
        if not chosen:
            template, params = rules.choose(text or p.get("caption", ""), allow_image=False)
            log.info("beat %s: no fitting image, using the %s template instead", b["id"], template)
            beats.append(dict(b, template=template, params=params))
            continue
        out = os.path.join(target, f"b{b['id']:03d}.png")
        prepare(path, out, p.get("frame", "circle"), bool(p.get("cutout")), settings.get("warm_tone", True))
        images[str(b["id"])] = {**chosen, "path": out, "short_credit": short_credit(chosen)}
        credits.append(credit(chosen))
        beats.append(b)
    return images, credits, dict(plan, beats=beats)
