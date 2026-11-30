"""
Plan check for hand-written plans: the Claude Code skills in .claude/skills/, or a person editing plan.json.

schema.validate repairs a plan without a word so an unattended run always finishes. This module says what is
wrong instead, so the writer can fix it. Each problem is (level, where, message):
  error    the video would not show what the plan says (a sentence lost or moved, an icon drawn as a box)
  warning  it would show it badly (text that wraps or overflows, repetition, a field that is ignored)
"where" names the beat by its position in the plan and its sentences, e.g. "beat 3 (sentences 5-6, figure)".
"""
from animate_studio.plan.schema import GROUNDS
from animate_studio.scene.figures import ROLES
from animate_studio.scene.icons import ICONS
from animate_studio.scene.templates import TEMPLATES

# Parameters each template reads. tests/test_lint.py checks that each one is documented in the template's
# docstring (the catalog), so this table cannot drift from what the writer is told.
PARAMS = {
    "title": {"text", "subtitle", "year"},
    "figure": {"figure", "pose", "sign", "icon", "desk"},
    "two_figures": {"left", "right", "relation", "item", "quote"},
    "crowd": {"count", "role", "name"},
    "map": {"countries", "highlight", "points", "arrows"},
    "image": {"queries", "entity", "caption", "frame", "cutout", "pick"},
    "timeline": {"events"},
    "number": {"value", "unit", "icon"},
    "list": {"items", "icons"},
    "object": {"icon", "name", "count"},
}
BEAT_KEYS = {"id", "sentences", "template", "params", "label", "ground", "duration"}
POSES = ("normal", "point", "arms_open", "wave", "thoughtful")
HAIR = ("short", "curly", "long", "bun", "bald")
HATS = ("cap", "top_hat", "fedora", "wide_brim", "beret")
RELATIONS = ("conflict", "trade", "talk", "none")
FIGURE_KEYS = ({"role", "name", "skin", "tag_color", "jacket", "trousers", "hair", "hair_color", "hat", "hat_color",
                "glasses", "moustache", "tie", "ruff", "skirt", "apron", "belly", "overalls"}
               | {k for preset in ROLES.values() for k in preset})
# Characters that fit before text wraps or shrinks, per format, measured with the bundled font at each
# template's size (2026-11-30): label band at 0.8 of the frame width, name pills, units and captions across
# about 0.8 of the circle. List items wrap at 18 characters in every format (templates._card).
MAX_CHARS = {
    "vertical": {"label": 18, "name": 22, "unit": 22, "caption": 26, "item": 18, "event": 24},
    "horizontal": {"label": 44, "name": 30, "unit": 26, "caption": 30, "item": 18, "event": 24},
    "square": {"label": 26, "name": 30, "unit": 26, "caption": 30, "item": 18, "event": 24},
}
MAX_WORDS = {"label": 4, "title": 6, "sign": 8, "quote": 10, "item": 4}


def search_key(params):
    """Identifies an image search, so a pick stays valid when beats are renumbered."""
    from animate_studio.images.process import queries_of
    return f"{params.get('entity') or ''} | {' / '.join(queries_of(params))}"


def lint(plan, doc, candidates=None, fmt="vertical"):
    """Problems in a plan as [(level, where, message)]. candidates: {search_key: [pick values]} from
    `animate-studio images`; without it, picks are not checked against the candidate list. fmt sets the text
    lengths that fit (vertical is the narrowest)."""
    out = []
    limits = MAX_CHARS.get(fmt, MAX_CHARS["vertical"])

    def err(where, msg):
        out.append(("error", where, msg))

    def warn(where, msg):
        out.append(("warning", where, msg))

    def text(where, kind, value):
        _text(warn, where, kind, value, limits)

    if not isinstance(plan, dict) or not isinstance(plan.get("beats"), list) or not plan["beats"]:
        err("plan", 'a plan is {"beats": [...]} with at least one beat')
        return out
    n = len(doc["sentences"])
    intro = set(doc.get("intro") or [])
    owner, firsts, templates = {}, [], []
    for pos, b in enumerate(plan["beats"]):
        if not isinstance(b, dict):
            err(f"beat {pos}", "a beat is an object")
            continue
        ids = b.get("sentences", [])
        where = _where(pos, b)
        if not isinstance(ids, list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids):
            err(where, "sentences must be a list of sentence numbers")
            ids = []
        for i in ids:
            if not 0 <= i < n:
                err(where, f"there is no sentence {i} (the article has 0 to {n - 1})")
            elif i in intro:
                warn(where, f"sentence {i} is the title or byline, narrated over the opening card; leave it out")
            elif i in owner:
                err(where, f"sentence {i} is already in {owner[i]}")
            else:
                owner[i] = where
        voiced = [i for i in ids if 0 <= i < n and i not in intro]
        if voiced:
            if voiced != list(range(voiced[0], voiced[0] + len(voiced))):
                err(where, "the sentences of a beat must be consecutive and in order")
            if firsts and voiced[0] < firsts[-1]:
                err(where, f"out of order: comes after a beat that starts at sentence {firsts[-1]}")
            firsts.append(voiced[0])
            if len(voiced) > 3:
                warn(where, f"{len(voiced)} sentences; a beat holds 1 to 3")
            if "duration" in b:
                warn(where, "duration is ignored on a narrated beat; the narration sets the length")
        elif not ids and "duration" not in b:
            warn(where, "a silent beat needs a duration (2.5 seconds is used)")
        for k in sorted(set(b) - BEAT_KEYS):
            warn(where, f"unknown field {k!r} is ignored")
        if b.get("ground") is not None and b["ground"] not in GROUNDS:
            warn(where, f"ground {b['ground']!r} is not one of {', '.join(GROUNDS)}; it is ignored")
        if b.get("label"):
            text(where, "label", b["label"])
        template = b.get("template")
        templates.append(template)
        if template not in TEMPLATES:
            err(where, f"unknown template {template!r}; one of {', '.join(TEMPLATES)}")
            continue
        params = b.get("params") or {}
        if not isinstance(params, dict):
            err(where, "params must be an object")
            continue
        for k in sorted(set(params) - PARAMS[template]):
            warn(where, f"{template} has no parameter {k!r}; it is ignored")
        _check_params(template, params, where, err, warn, text, candidates)
    missing = sorted(set(range(n)) - set(owner) - intro)
    if missing:
        err("plan", f"sentences {_ranges(missing)} are in no beat")
    _variety(plan["beats"], templates, warn)
    first = plan["beats"][0] if isinstance(plan["beats"][0], dict) else {}
    if not (first.get("template") == "title" and not first.get("sentences")) and not intro:
        warn("plan", "no silent opening title beat")
    return out


def _where(pos, b):
    ids = b.get("sentences") if isinstance(b.get("sentences"), list) else []
    ids = [i for i in ids if isinstance(i, int)]
    span = ("sentence " + str(ids[0]) if len(ids) == 1 else f"sentences {ids[0]}-{ids[-1]}") if ids else "silent"
    return f"beat {pos} ({span}, {b.get('template')})"


def _ranges(ids):
    parts, start = [], None
    for i, x in enumerate(ids):
        if start is None:
            start = x
        if i == len(ids) - 1 or ids[i + 1] != x + 1:
            parts.append(str(start) if start == x else f"{start}-{x}")
            start = None
    return ", ".join(parts)


def _text(warn, where, kind, value, limits):
    if not isinstance(value, str):
        warn(where, f"{kind} should be text")
        return
    if kind in MAX_WORDS and len(value.split()) > MAX_WORDS[kind]:
        warn(where, f"{kind} {value!r} has {len(value.split())} words; at most {MAX_WORDS[kind]}")
    if "\N{EN DASH}" in value or "\N{EM DASH}" in value:
        warn(where, f"{kind} {value!r} contains a long dash; use a comma, a colon or a hyphen")
    if kind in limits and len(value) > limits[kind]:
        warn(where, f"{kind} {value!r} is {len(value)} characters; over {limits[kind]} it wraps or shrinks")


def _icon(err, where, name, field="icon"):
    if name is not None and name not in ICONS:
        err(where, f"{field} {name!r} does not exist (it would be drawn as a box); one of {', '.join(sorted(ICONS))}")


def _figure(d, where, err, warn, text, field="figure"):
    if d is None:
        return
    if not isinstance(d, dict):
        err(where, f"{field} must be an object like {{\"role\": \"worker\", \"name\": \"...\"}}")
        return
    if d.get("role") is not None and d["role"] not in ROLES:
        err(where, f"{field} role {d['role']!r} does not exist; one of {', '.join(sorted(ROLES))}")
    if d.get("hair") is not None and d["hair"] not in HAIR:
        warn(where, f"{field} hair {d['hair']!r} is not one of {', '.join(HAIR)}")
    if d.get("hat") is not None and d["hat"] not in HATS:
        warn(where, f"{field} hat {d['hat']!r} is not one of {', '.join(HATS)}")
    for k in sorted(set(d) - FIGURE_KEYS):
        warn(where, f"{field} has no setting {k!r}; it is ignored")
    if d.get("name"):
        text(where, "name", d["name"])


def _check_params(template, p, where, err, warn, text, candidates):
    if template == "title":
        if not p.get("text"):
            err(where, "title needs text")
        else:
            text(where, "title", p["text"])
    elif template == "figure":
        _figure(p.get("figure"), where, err, warn, text)
        if p.get("pose") is not None and p["pose"] not in POSES:
            err(where, f"pose {p['pose']!r} does not exist; one of {', '.join(POSES)}")
        _icon(err, where, p.get("icon"))
        if p.get("sign"):
            text(where, "sign", p["sign"])
    elif template == "two_figures":
        _figure(p.get("left"), where, err, warn, text, "left")
        _figure(p.get("right"), where, err, warn, text, "right")
        if p.get("relation") is not None and p["relation"] not in RELATIONS:
            warn(where, f"relation {p['relation']!r} is not one of {', '.join(RELATIONS)}")
        _icon(err, where, p.get("item"), "item")
        if p.get("quote"):
            text(where, "quote", p["quote"])
    elif template == "crowd":
        if p.get("role") is not None and p["role"] not in ROLES:
            err(where, f"role {p['role']!r} does not exist; one of {', '.join(sorted(ROLES))}")
        _count(p, where, err, warn, 3, 18)
        if p.get("name"):
            text(where, "name", p["name"])
    elif template == "map":
        _map(p, where, err, warn)
    elif template == "image":
        _image(p, where, err, warn, text, candidates)
    elif template == "timeline":
        events = p.get("events")
        if not isinstance(events, list) or not events:
            err(where, 'timeline needs events [{"year": "...", "text": "..."}]')
            return
        if len(events) > 4:
            warn(where, f"{len(events)} events; only the first 4 are shown")
        for e in events:
            if isinstance(e, dict) and e.get("text"):
                text(where, "event", e["text"])
    elif template == "number":
        if p.get("value") in (None, ""):
            err(where, "number needs a value")
        _icon(err, where, p.get("icon"))
        if p.get("unit"):
            text(where, "unit", p["unit"])
    elif template == "list":
        items = p.get("items")
        if not isinstance(items, list) or not items:
            err(where, "list needs items")
            return
        if not 2 <= len(items) <= 4:
            warn(where, f"{len(items)} items; a list shows 2 to 4" + (" (the rest are dropped)" if len(items) > 4 else ""))
        for item in items:
            text(where, "item", item)
        for name in p.get("icons") or []:
            _icon(err, where, name, "icons entry")
    elif template == "object":
        _icon(err, where, p.get("icon"))
        _count(p, where, err, warn, 1, 5)
        if p.get("name"):
            text(where, "name", p["name"])


def _count(p, where, err, warn, low, high):
    if p.get("count") is None:
        return
    if not isinstance(p["count"], int) or isinstance(p["count"], bool):
        err(where, "count must be a whole number")
    elif not low <= p["count"] <= high:
        warn(where, f"count {p['count']} is outside {low}-{high}; it is clamped")


def _map(p, where, err, warn):
    if not (p.get("countries") or p.get("highlight") or p.get("points")):
        warn(where, "map without countries or points shows a default view of Europe")
    for c in (p.get("highlight") or {}).values():
        if c not in ("orange", "blue", "red"):
            warn(where, f"highlight colour {c!r} is not orange, blue or red")
    points = p.get("points") or []
    for q in points:
        if not isinstance(q, dict) or not all(isinstance(q.get(k), (int, float)) for k in ("lat", "lon")):
            err(where, f"map point {q!r} needs numeric lat and lon")
    for a in p.get("arrows") or []:
        if not (isinstance(a, list) and len(a) == 2 and all(isinstance(i, int) and 0 <= i < len(points) for i in a)):
            err(where, f"arrow {a!r} must be [i, j] with indexes into the {len(points)} points")


def _image(p, where, err, warn, text, candidates):
    if not (p.get("queries") or p.get("entity")):
        if p.get("caption"):
            warn(where, "image without queries or entity is searched by its Turkish caption; give English queries")
        else:
            err(where, "image needs English queries or an entity")
    if p.get("frame") is not None and p["frame"] not in ("circle", "rectangle"):
        warn(where, f"frame {p['frame']!r} is not circle or rectangle")
    if p.get("caption"):
        text(where, "caption", p["caption"])
    if p.get("pick") is not None and candidates is not None:
        found = candidates.get(search_key(p))
        if found is None:
            warn(where, "pick is set but this search has no candidate sheet; run `animate-studio images` again")
        elif p["pick"] not in found:
            err(where, f"pick {p['pick']!r} is not one of the candidates of this search")


def _variety(beats, templates, warn):
    run = 1
    for i in range(1, len(templates)):
        run = run + 1 if templates[i] == templates[i - 1] else 1
        if run == 4:
            warn(_where(i, beats[i]), f"{templates[i]} four times in a row; vary the picture")
        if templates[i] == "image" and i >= 2 and templates[i - 1] == templates[i - 2] == "image":
            warn(_where(i, beats[i]), "three image beats in a row")
        a, b = beats[i - 1], beats[i]
        if templates[i] == templates[i - 1] == "figure" and isinstance(a, dict) and isinstance(b, dict):
            pa, pb = a.get("params") or {}, b.get("params") or {}
            fa, fb = pa.get("figure") or {}, pb.get("figure") or {}
            if (isinstance(fa, dict) and isinstance(fb, dict) and fa.get("role") == fb.get("role")
                    and pa.get("pose", "normal") == pb.get("pose", "normal")
                    and not (pb.get("sign") or pb.get("icon") or b.get("label"))):
                warn(_where(i, b), "same figure in the same pose as the beat before; it reads as a frozen video")


def report(problems):
    """Text for the terminal, errors first; empty when the plan is clean."""
    order = {"error": 0, "warning": 1}
    return "\n".join(f"{level.upper():<7} {where}: {msg}"
                     for level, where, msg in sorted(problems, key=lambda x: order[x[0]]))
