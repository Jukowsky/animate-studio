"""
Contact sheets: many small pictures with labels in one PNG, so a reviewer (a person or Claude in the Claude Code
skills) can look at a whole video or a set of image candidates at once. Labels use the bundled Montserrat, which
has every Turkish letter.
"""
import os

from PIL import Image, ImageDraw, ImageFont

_FONTS = os.path.join(os.path.dirname(__file__), "assets", "fonts")


def font(size, bold=False):
    return ImageFont.truetype(os.path.join(_FONTS, "Montserrat-Bold.ttf" if bold else "Montserrat-Regular.ttf"), size)


def _fit(draw, text, f, width):
    """Text shortened with an ellipsis until it fits the width."""
    if draw.textlength(text, font=f) <= width:
        return text
    while text and draw.textlength(text + "...", font=f) > width:
        text = text[:-1]
    return text + "..."


def contact_sheet(tiles, out, cols=4, tile_width=440, tile_height=None):
    """tiles: [(PIL image, [label lines])]; the first line is bold. Every picture is fitted into the same box
    (tile_width x tile_height, by default the first picture's shape) without cropping. Writes a PNG and
    returns its path."""
    if not tiles:
        raise ValueError("no pictures for the contact sheet")
    cols = max(1, min(cols, len(tiles)))
    first = tiles[0][0]
    tile_h = tile_height or int(tile_width * first.height / first.width)
    size = 15
    bold, regular = font(size, True), font(size - 2)
    lines = max(len(label) for _, label in tiles)
    label_h = 6 + lines * (size + 5)
    gap = 10
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tile_width + gap) + gap, rows * (tile_h + label_h + gap) + gap), "white")
    d = ImageDraw.Draw(sheet)
    for k, (im, label) in enumerate(tiles):
        x = gap + (k % cols) * (tile_width + gap)
        y = gap + (k // cols) * (tile_h + label_h + gap)
        for j, line in enumerate(label):
            f = bold if j == 0 else regular
            d.text((x, y + 3 + j * (size + 5)), _fit(d, str(line), f, tile_width), fill="#222222", font=f)
        scale = min(tile_width / im.width, tile_h / im.height)
        w, h = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        ox, oy = x + (tile_width - w) // 2, y + label_h + (tile_h - h) // 2
        sheet.paste(im.convert("RGB").resize((w, h), Image.LANCZOS), (ox, oy))
        d.rectangle([ox - 1, oy - 1, ox + w, oy + h], outline="#bbbbbb")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    return out
