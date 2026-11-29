"""
Rule-based planner: needs no API key and runs offline.
Groups sentences into beats and picks a template from date, money, place, person and object words.
Less inventive than the Claude planner, but it turns any article into a working video.
The keyword tables are keyed by Turkish words because they are matched against the article text.
"""
import re

from animate_studio.article import tr_lower, tr_upper

COUNTRY = {"hollanda": "Netherlands", "ispanya": "Spain", "italya": "Italy", "türkiye": "Turkey", "portekiz": "Portugal",
           "ingiltere": "United Kingdom", "fransa": "France", "almanya": "Germany", "hindistan": "India",
           "endonezya": "Indonesia", "çin": "China", "japonya": "Japan", "abd": "United States of America",
           "amerika": "United States of America", "rusya": "Russia", "yunanistan": "Greece", "mısır": "Egypt",
           "iran": "Iran", "irak": "Iraq", "suriye": "Syria", "belçika": "Belgium", "avusturya": "Austria",
           "polonya": "Poland", "isveç": "Sweden", "norveç": "Norway", "danimarka": "Denmark", "brezilya": "Brazil",
           "arjantin": "Argentina", "meksika": "Mexico", "kanada": "Canada", "güney afrika": "South Africa"}
CITY = {"amsterdam": (52.37, 4.90), "lizbon": (38.72, -9.14), "londra": (51.51, -0.13), "paris": (48.86, 2.35),
        "berlin": (52.52, 13.40), "madrid": (40.42, -3.70), "roma": (41.90, 12.50), "torino": (45.07, 7.69),
        "milano": (45.46, 9.19), "cenova": (44.41, 8.93), "napoli": (40.85, 14.27), "venedik": (45.44, 12.33),
        "istanbul": (41.01, 28.98), "ankara": (39.93, 32.86), "izmir": (38.42, 27.14), "new york": (40.71, -74.0),
        "brugge": (51.21, 3.22), "anvers": (51.22, 4.40), "batavya": (-6.2, 106.8), "cakarta": (-6.2, 106.8),
        "ümit burnu": (-34.36, 18.47), "moskova": (55.75, 37.62), "viyana": (48.21, 16.37)}
ICON = {"gemi": "ship", "filo": "ship", "sefer": "ship", "liman": "ship", "para": "coin", "florin": "coin_stack",
        "lira": "coin_stack", "dolar": "coin_stack", "kâr": "coin_stack", "sermaye": "coin_stack",
        "hisse": "share", "borsa": "building", "banka": "building", "fabrika": "factory", "tren": "train",
        "kale": "castle", "defter": "ledger", "yasa": "document", "yasak": "document", "karar": "document",
        "sözleşme": "document", "fon": "coin_stack", "kriz": "chart_down", "çöktü": "chart_down", "fiyat": "chart",
        "zaman": "clock", "bekl": "clock", "baharat": "box", "mal": "box", "ev": "house", "kira": "door",
        "kapı": "door", "araba": "car"}
ROLE = {"işçi": "worker", "tüccar": "merchant17", "esnaf": "shopkeeper", "patron": "boss", "sanayici": "boss",
        "yatırımcı": "investor", "hissedar": "investor", "tasarrufçu": "shopkeeper", "devlet": "politician",
        "yönetici": "boss", "komisyoncu": "investor", "asker": "soldier", "köylü": "peasant",
        "tarihçi": "intellectual", "yazar": "intellectual", "öğrenci": "student", "kadın": "woman",
        "spekülatör": "investor", "memur": "clerk", "bakan": "politician", "sekreter": "politician"}
NUMBER = re.compile(r"(%\s?\d+[.,]?\d*|\d+[.,]?\d*\s*(?:milyon|milyar|bin|trilyon)|yüzde\s?\d+)\s*(\w+)?", re.I)
YEAR = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})(?:['’]?\w*)?")


def _find(table, text):
    low = tr_lower(text)
    return [(k, v) for k, v in table.items() if re.search(r"(?<!\w)" + re.escape(k), low)]


def choose(text):
    """Returns (template, params) for the text of one beat."""
    low = tr_lower(text)
    m = NUMBER.search(text)
    if m:
        return "number", {"value": m.group(1).strip(), "unit": (m.group(2) or "").strip(),
                          "icon": "coin_stack" if re.search(r"florin|lira|dolar|para|sermaye", low) else "chart"}
    countries = [v for _, v in _find(COUNTRY, text)]
    cities = _find(CITY, text)
    if countries or cities:
        points = [{"name": tr_upper(k), "lat": v[0], "lon": v[1]} for k, v in cities]
        arrows = [[i, i + 1] for i in range(len(points) - 1)]
        return "map", {"countries": countries, "points": points, "arrows": arrows}
    years = [y.group(1) for y in YEAR.finditer(text)]
    if len(years) >= 2:
        return "timeline", {"events": [{"year": y, "text": ""} for y in years[:4]]}
    roles = [v for _, v in _find(ROLE, text)]
    if len(roles) >= 2 and roles[0] != roles[1]:
        conflict = bool(re.search(r"kavga|kız|karşı|çatış|suçla|rakip", low))
        return "two_figures", {"left": {"role": roles[0]}, "right": {"role": roles[1]},
                               "relation": "conflict" if conflict else "trade"}
    if roles:
        return "figure", {"figure": {"role": roles[0]}, "pose": "point"}
    icons = [v for _, v in _find(ICON, text)]
    if icons:
        return "object", {"icon": icons[0]}
    return "figure", {"figure": {"role": "generic"}, "pose": "thoughtful"}


def build_plan(doc):
    sentences = doc["sentences"]
    beats = []
    if doc.get("title"):
        beats.append({"sentences": [], "template": "title", "params": {"text": doc["title"]}, "duration": 2.5})
    group, prev_section, ground = [], object(), 0
    for s in sentences:
        if group and (s["paragraph"] != sentences[group[-1]]["paragraph"] or len(group) >= 2 or
                      sum(len(sentences[i]["text"].split()) for i in group) >= 14):
            beats.append({"sentences": group})
            group = []
        group.append(s["id"])
    if group:
        beats.append({"sentences": group})
    for b in beats:
        if not b["sentences"]:
            continue
        text = " ".join(sentences[i]["text"] for i in b["sentences"])
        b["template"], b["params"] = choose(text)
        section = sentences[b["sentences"][0]]["section"]
        if section != prev_section:
            if section:
                b["label"] = section
            ground += 1
            prev_section = section
        b["ground"] = ("green", "soil")[ground % 2]
        year = YEAR.search(text)
        if year and "label" not in b and b["template"] != "timeline":
            b["label"] = year.group(0)
    return {"title": doc.get("title"), "beats": beats}
