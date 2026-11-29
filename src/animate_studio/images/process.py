"""Prepares an image for the scene: square crop, circle mask, warm tone, optional background removal."""
import os
import textwrap

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from animate_studio import ui_strings as UI


def _font(size):
    for name in ("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def placeholder(query, path, size=1200):
    im = Image.new("RGB", (size, size), "#d6c6a6")
    d = ImageDraw.Draw(im)
    for i in range(0, size, 40):
        d.line([(i, 0), (0, i)], fill="#cdbb98", width=3)
        d.line([(size, i), (i, size)], fill="#cdbb98", width=3)
    d.rectangle([60, 60, size - 60, size - 60], outline="#8a7a5c", width=8)
    text = UI.IMAGE_PLACEHOLDER + "\n\n" + "\n".join(textwrap.wrap(query, 22))
    d.multiline_text((size / 2, size / 2), text, fill="#5a4a32", font=_font(52), anchor="mm", align="center",
                     spacing=14)
    im.save(path)
    return path


def prepare(src, out, frame="circle", cutout=False, warm=True, size=1400):
    im = Image.open(src).convert("RGB")
    im = ImageOps.exif_transpose(im)
    if cutout:
        try:
            from rembg import remove
            im = remove(im)
        except Exception as e:
            print(f"  background removal failed ({e.__class__.__name__}), using the full image")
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


def prepare_images(plan, root, settings):
    """Prepares files for the image beats of a plan. Returns {beat_id: {...}} and the list of credits."""
    from animate_studio.images.sources import find
    target = os.path.join(root, "images")
    os.makedirs(target, exist_ok=True)
    result, credits = {}, []
    for b in plan["beats"]:
        if b.get("template") != "image":
            continue
        p = b.get("params") or {}
        query = p.get("query") or p.get("caption") or "painting"
        hit = find(query) if settings.get("download", True) else None
        raw = hit["path"] if hit else placeholder(query, os.path.join(target, f"ph_{b['id']}.png"))
        out = os.path.join(target, f"b{b['id']:03d}.png")
        prepare(raw, out, p.get("frame", "circle"), bool(p.get("cutout")), settings.get("warm_tone", True))
        info = {"path": out}
        if hit:
            credits.append(f"{hit['title']} | {hit['author'] or UI.UNKNOWN_AUTHOR} | {hit['license']} | {UI.COMMONS}")
            info.update(hit, path=out, short_credit=f"{hit['author'][:40] or UI.COMMONS}, {hit['license']}")
        result[str(b["id"])] = info
    return result, credits
