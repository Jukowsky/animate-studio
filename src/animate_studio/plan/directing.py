"""
What a plan writer reads: the directing rules (directing.md, one copy shared by the Claude API planner and the
Claude Code skills) and the article as numbered sentences.
"""
import os

_RULES_FILE = os.path.join(os.path.dirname(__file__), "directing.md")


def rules():
    with open(_RULES_FILE, encoding="utf-8") as f:
        return f.read().strip()


def numbered(doc):
    """One line per sentence: [id] (section) text."""
    return "\n".join(f"[{s['id']}] ({s['section'] or '-'}) {s['text']}" for s in doc["sentences"])


def brief():
    """The text a plan writer needs next to the sentences: the rules, then the template catalog."""
    from animate_studio.scene.templates import catalog
    return f"{rules()}\n\n# Template catalog\n\n{catalog()}"
