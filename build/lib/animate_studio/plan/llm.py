"""
Claude planner: gives Claude the article and the template catalog and gets the beat plan back as JSON.
Needs the ANTHROPIC_API_KEY environment variable. On any error the caller falls back to the rule-based plan.
"""
import json
import os
import re

from animate_studio.images.choose import FALLBACK_MODELS
from animate_studio.scene.templates import catalog

SYSTEM = """You direct explainer videos. You get an article as numbered Turkish sentences and a catalog of
scene templates. Your job is a plan that splits the article into visual ideas on screen.

Rules:
- Every sentence belongs to exactly one beat, in order. A beat holds 1 to 3 sentences and carries one visual idea.
- The visual makes concrete what the sentences say: a role or an anonymous person gets a figure, a place a map,
  a number the number template.
- Use the image template wherever a real, specific person, place, building, artwork, object, document or event
  is named or clearly evoked. Give it 2 to 4 English "queries" (most specific first) and, when there is one,
  the English Wikipedia title as "entity". Images are found and checked automatically; if none fits, the beat
  is drawn with an illustration instead, so do not hold back on real subjects.
- Variety: never use the same template more than three times in a row, and no more than two image beats in a row.
- Everything that appears on screen is Turkish: labels, figure names, signs, list items, captions, units.
  Only image queries and entity titles are English.
- Put section headings and striking ideas in the beat's "label" field, in CAPITALS, short (at most 4 words).
- Give figures meaningful "name" tags (a person's name or a role, for example "KUZEYLİ İŞÇİ", "HİSSEDAR").
- On-screen text (signs, labels, list items) is short; the narration carries the story.
- "ground": "green" or "soil"; switch it when the section changes.
- Start with a silent opening beat showing the article title:
  {"sentences": [], "template": "title", "params": {...}, "duration": 2.5}
- Map country names are Natural Earth English names; give correct latitude and longitude for city points.
- Return ONLY JSON: {"beats": [{"sentences": [...], "template": "...", "params": {...}, "label": "...", "ground": "..."}]}"""


def build_plan(doc, settings):
    import anthropic
    client = anthropic.Anthropic()
    lines = "\n".join(f"[{s['id']}] ({s['section'] or '-'}) {s['text']}" for s in doc["sentences"])
    message = (f"TITLE: {doc.get('title') or '-'}\n\nTEMPLATE CATALOG:\n{catalog()}\n\n"
               f"SENTENCES (number in square brackets, section in parentheses):\n{lines}")
    model = settings.get("model", "claude-sonnet-5-5")
    request = dict(model=model, max_tokens=16000, system=SYSTEM, messages=[{"role": "user", "content": message}])
    if model in FALLBACK_MODELS:   # server-side fallback model if the request is declined
        reply = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request)
    else:
        reply = client.messages.create(**request)
    if reply.stop_reason == "refusal":
        raise RuntimeError("Claude declined to plan this article")
    text = "".join(b.text for b in reply.content if getattr(b, "type", "") == "text")
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    plan = json.loads(text[text.find("{"): text.rfind("}") + 1])
    plan["title"] = doc.get("title")
    return plan


def available():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
        return True
    except ImportError:
        return False
