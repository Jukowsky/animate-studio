"""
Plan format and validation.

plan.json:
{
  "title": "...",
  "beats": [
    {"id": 0, "sentences": [],     "template": "title", "params": {...}, "duration": 2.5},   # silent opening
    {"id": 1, "sentences": [0, 1], "template": "map",   "params": {...}, "label": "İÇ SÖMÜRGE", "ground": "green"},
    ...
  ]
}
A beat is one visual idea on screen plus the 1 to 3 sentences that narrate it. Every sentence belongs to
exactly one beat and the order is kept. Beats without audio (empty "sentences") need a "duration".
"""
from animate_studio.scene.templates import TEMPLATES

GROUNDS = ("green", "soil", "grey")


def _default():
    return "object", {"icon": "box"}


def validate(plan, doc, fallback=None):
    """Repairs a plan: unknown template, missing or repeated sentences, broken order.
    fallback(beat_text) -> (template, params) picks a rule-based template where one is needed."""
    pick = fallback or (lambda _text: _default())
    n = len(doc["sentences"])
    # newsTTS_Sol transcripts: title and byline are narrated over the opening title card
    intro = [i for i in doc.get("intro") or [] if 0 <= i < n]
    seen, kept = set(intro), []
    if intro:
        kept.append({"sentences": intro, "template": "title",
                     "params": {"text": doc.get("title") or "", "subtitle": doc.get("author") or ""}})
    for b in plan.get("beats", []):
        if intro and b.get("template") == "title" and not b.get("sentences"):
            continue        # the narrated opening card replaces a silent one
        ids = [i for i in dict.fromkeys(b.get("sentences", []))
               if isinstance(i, int) and 0 <= i < n and i not in seen]
        if b.get("sentences") and not ids:
            continue
        seen.update(ids)
        b = dict(b, sentences=sorted(ids))
        if b.get("template") not in TEMPLATES:
            b["template"], b["params"] = pick(_text(doc, ids))
        if not ids:
            b["duration"] = float(b.get("duration", 2.5))
        if b.get("ground") not in GROUNDS:
            b.pop("ground", None)
        kept.append(b)
    for i in sorted(set(range(n)) - seen):
        template, params = pick(_text(doc, [i]))
        kept.append({"sentences": [i], "template": template, "params": params})
    # order: voiced beats by their first sentence; silent beats stay where they are
    keys, last = [], -1.0
    for b in kept:
        last = float(b["sentences"][0]) if b["sentences"] else last + 0.001
        keys.append(last)
    order = [i for _, i in sorted(zip(keys, range(len(kept))), key=lambda x: x[0])]
    beats = [kept[i] for i in order]
    for i, b in enumerate(beats):
        b["id"] = i
    return {"title": plan.get("title") or doc.get("title"), "beats": beats}


def _text(doc, ids):
    return " ".join(doc["sentences"][i]["text"] for i in ids)
