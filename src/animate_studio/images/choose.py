"""
Picks one image among the candidates for a beat, or decides that none fits.

With ANTHROPIC_API_KEY, Claude looks at the candidate thumbnails next to the beat's narration and answers
with an index or "none". Without it (or if that call fails), a heuristic score decides: the entity's own
lead image first, then search rank, words of the query in the title and description, resolution and shape.
"""
import base64
import io
import json
import logging
import os
import re

from animate_studio.article import tr_lower

log = logging.getLogger(__name__)
MAX_SHOWN = 6           # candidates shown to Claude per beat
FALLBACK_MODELS = ("claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5")
UNWANTED = ("map", "logo", "flag", "coat of arms", "diagram", "signature", "chart", "seal", "icon", "stamp",
            "screenshot", "text", "plan of")
# Shots that show part of the subject rather than the subject people picture; a smaller penalty
PARTIAL = ("ceiling", "interior", "inside", "detail", "plaque", "staircase", "stairs", "entrance", "door",
           "window", "close-up", "closeup", "model of", "miniature")

PROMPT = """You pick the picture for one beat of a Turkish explainer video. The picture fills a circle while
the narration plays, so it must show what the narration is about: the named person, place, building, object,
document, artwork or event, recognisably and in decent quality.

Narration (Turkish): {text}
On-screen caption (Turkish): {caption}
Search queries used: {queries}

Reject a candidate if it shows something else (another person, another place, a different era), is mostly
text, a map, a logo, a flag or a diagram (unless the narration is about exactly that), is too dark, blurry or
cluttered to read in a small circle, or could mislead the viewer. Picking none is a good answer when nothing
fits; the beat then gets an illustration instead.

Answer with JSON only, no other text: {{"choice": <candidate number or null>, "reason": "<one short sentence>"}}"""


def _words(*texts):
    out = set()
    for t in texts:
        out |= {w for w in re.findall(r"\w+", tr_lower(t or "")) if len(w) > 3}
    return out


def score(c, queries, entity=None):
    s = 3.0 if c.get("via") == "entity" else 0.0
    s += 1.5 / (1 + c.get("rank", 9))
    text = tr_lower(f"{c.get('title', '')} {c.get('description', '')}")
    wanted = _words(*queries, entity or "")
    s += 1.2 * sum(1 for w in wanted if w in text)
    w, h = c.get("width", 0), c.get("height", 0)
    if min(w, h):
        s += min(1.0, min(w, h) / 1600)
        if max(w, h) / min(w, h) > 2.2:
            s -= 2.0                      # panoramas and strips crop badly into a circle
    asked = " ".join(tr_lower(q) for q in queries)
    s -= sum(1.5 for u in UNWANTED if u in text and u not in asked)
    s -= sum(1.0 for u in PARTIAL if u in text and u not in asked)
    return s


def heuristic(cands, queries, entity=None):
    """Index of the best convincing candidate (the entity's own image, or a query word in its title or
    description), or None if no candidate is convincing."""
    wanted = _words(*queries, entity or "")

    def convincing(c):
        text = tr_lower(f"{c.get('title', '')} {c.get('description', '')}")
        return c.get("via") == "entity" or any(w in text for w in wanted)

    ok = [i for i, c in enumerate(cands) if convincing(c)]
    return max(ok, key=lambda i: score(cands[i], queries, entity)) if ok else None


def _thumbnail_b64(path, size=512):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    im.thumbnail((size, size))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return base64.standard_b64encode(buf.getvalue()).decode("ascii")


def claude_available():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
        return True
    except ImportError:
        return False


def ask_claude(text, caption, queries, cands, thumbs, model, client=None):
    """Index chosen by Claude, None for "none fits"; raises on API or format problems."""
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    content = [{"type": "text", "text": PROMPT.format(text=text, caption=caption or "-",
                                                      queries="; ".join(queries) or "-")}]
    for i, (c, path) in enumerate(zip(cands, thumbs)):
        content.append({"type": "text", "text": f"Candidate {i}: {c.get('title', '')}"})
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                    "data": _thumbnail_b64(path)}})
    request = dict(model=model, max_tokens=1024, output_config={"effort": "low"},
                   messages=[{"role": "user", "content": content}])
    if model in FALLBACK_MODELS:
        reply = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request)
    else:
        reply = client.messages.create(**request)
    if reply.stop_reason == "refusal":
        raise RuntimeError("Claude declined the image choice")
    answer = "".join(b.text for b in reply.content if getattr(b, "type", "") == "text")
    data = json.loads(answer[answer.find("{"): answer.rfind("}") + 1])
    choice = data.get("choice")
    if choice is None:
        log.info("Claude: no candidate fits (%s)", data.get("reason", ""))
        return None
    choice = int(choice)
    if not 0 <= choice < len(cands):
        raise ValueError(f"choice {choice} out of range")
    return choice


def pick(text, caption, queries, entity, cands, thumbs, settings):
    """Chosen index or None. Claude when available, the heuristic otherwise or on any Claude failure."""
    if not cands:
        return None
    if settings.get("chooser", "auto") != "heuristic" and claude_available() and len(thumbs) == len(cands):
        try:
            return ask_claude(text, caption, queries, cands, thumbs, settings.get("model", "claude-sonnet-5-5"))
        except Exception as e:
            log.warning("Claude image choice failed (%s), using the heuristic", e.__class__.__name__)
    return heuristic(cands, queries, entity)
