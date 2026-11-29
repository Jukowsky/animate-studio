"""
License filter for real images. Only public domain, CC0, CC BY and CC BY-SA are accepted (CLAUDE.md rule 6).
NC, ND, fair use, non-free and anything not recognised are rejected: an unknown license is a no.
Never loosen this.
"""
import re

_FORBIDDEN = re.compile(r"\b(nc|nd|non ?free|fair use|all rights reserved|copyrighted|noncommercial|noderiv\w*)\b")
_CC = re.compile(r"^cc (by(?: sa)?)(?: (\d+(?:\.\d+)?))?(?: (?:[a-z]{2,3}|international|generic|unported))*$")


def classify(name):
    """Canonical license name ("Public domain", "CC0", "CC BY 4.0", "CC BY-SA 3.0") or None if not allowed."""
    if not name:
        return None
    s = re.sub(r"[\s_]+", " ", str(name).strip().lower())
    if _FORBIDDEN.search(s.replace("-", " ")):
        return None
    if s in ("pd", "pdm", "public domain", "public domain mark") or s.startswith(("pd-", "pd ", "public domain ")):
        return "Public domain"
    if s in ("cc0", "cc zero", "cc-zero") or s.startswith(("cc0 ", "cc0-", "cc zero ")):
        return "CC0"
    m = _CC.match(re.sub(r"[ -]+", " ", s))
    if m:
        kind = "CC BY-SA" if m.group(1) == "by sa" else "CC BY"
        return f"{kind} {m.group(2)}" if m.group(2) else kind
    return None


def commons(meta):
    """License of a Wikimedia Commons file from its extmetadata, or None."""
    def value(key):
        return str((meta.get(key) or {}).get("value", "")).strip()

    if value("NonFree").lower() in ("true", "1", "yes"):
        return None
    for key in ("LicenseShortName", "License"):
        found = classify(re.sub(r"<[^>]+>", "", value(key)))
        if found:
            return found
    return None


def openverse(code, version=None):
    """License of an Openverse result ("by-sa", "4.0"), or None."""
    code = (code or "").lower()
    if code in ("cc0", "pdm"):
        return classify(code)
    if code in ("by", "by-sa"):
        return classify(f"cc {code} {version or ''}".strip())
    return None
