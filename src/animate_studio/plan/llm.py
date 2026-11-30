"""
Claude planner: gives Claude the article and the template catalog and gets the beat plan back as JSON.
Needs the ANTHROPIC_API_KEY environment variable. On any error the caller falls back to the rule-based plan.
The directing rules live in directing.md, shared with the Claude Code skills in .claude/skills/.
"""
import json
import os
import re

from animate_studio.images.choose import FALLBACK_MODELS
from animate_studio.plan import directing
from animate_studio.scene.templates import catalog

OUTPUT = ('Return ONLY JSON: {"beats": [{"sentences": [...], "template": "...", "params": {...}, '
          '"label": "...", "ground": "..."}]}')


def system_prompt():
    return f"{directing.rules()}\n\n{OUTPUT}"


def build_plan(doc, settings):
    import anthropic
    client = anthropic.Anthropic()
    message = (f"TITLE: {doc.get('title') or '-'}\n\nTEMPLATE CATALOG:\n{catalog()}\n\n"
               f"SENTENCES (number in square brackets, section in parentheses):\n{directing.numbered(doc)}")
    model = settings.get("model", "claude-sonnet-5-5")
    request = dict(model=model, max_tokens=16000, system=system_prompt(),
                   messages=[{"role": "user", "content": message}])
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
