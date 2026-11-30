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
# Well-known people, places and institutions that get a real image: Turkish keyword -> (English Wikipedia
# title, English search queries, Turkish caption). Keys are matched at the start of a word.
_E = {
    "atatürk": ("Mustafa Kemal Atatürk", ["Mustafa Kemal Ataturk portrait"], "Mustafa Kemal Atatürk"),
    "nazım hikmet": ("Nâzım Hikmet", ["Nazim Hikmet poet"], "Nâzım Hikmet"),
    "karl marx": ("Karl Marx", ["Karl Marx portrait photograph"], "Karl Marx"),
    "engels": ("Friedrich Engels", ["Friedrich Engels portrait"], "Friedrich Engels"),
    "lenin": ("Vladimir Lenin", ["Vladimir Lenin portrait photograph"], "Lenin"),
    "gramsci": ("Antonio Gramsci", ["Antonio Gramsci portrait"], "Antonio Gramsci"),
    "rosa luxemburg": ("Rosa Luxemburg", ["Rosa Luxemburg portrait"], "Rosa Luxemburg"),
    "che guevara": ("Che Guevara", ["Che Guevara photograph"], "Che Guevara"),
    "fidel castro": ("Fidel Castro", ["Fidel Castro photograph"], "Fidel Castro"),
    "mao zedong": ("Mao Zedong", ["Mao Zedong portrait"], "Mao Zedong"),
    "deniz gezmiş": ("Deniz Gezmiş", ["Deniz Gezmis"], "Deniz Gezmiş"),
    "erdoğan": ("Recep Tayyip Erdoğan", ["Recep Tayyip Erdogan"], "Recep Tayyip Erdoğan"),
    "putin": ("Vladimir Putin", ["Vladimir Putin"], "Vladimir Putin"),
    "trump": ("Donald Trump", ["Donald Trump"], "Donald Trump"),
    "tbmm": ("Grand National Assembly of Turkey", ["Grand National Assembly of Turkey building Ankara"], "TBMM"),
    "büyük millet meclisi": ("Grand National Assembly of Turkey",
                             ["Grand National Assembly of Turkey building Ankara"], "TBMM"),
    "ayasofya": ("Hagia Sophia", ["Hagia Sophia Istanbul"], "Ayasofya"),
    "galata kulesi": ("Galata Tower", ["Galata Tower Istanbul"], "Galata Kulesi"),
    "taksim": ("Taksim Square", ["Taksim Square Istanbul"], "Taksim Meydanı"),
    "dolmabahçe": ("Dolmabahçe Palace", ["Dolmabahce Palace Istanbul"], "Dolmabahçe Sarayı"),
    "anıtkabir": ("Anıtkabir", ["Anitkabir Ankara"], "Anıtkabir"),
    "kızıl meydan": ("Red Square", ["Red Square Moscow"], "Kızıl Meydan"),
    "kremlin": ("Moscow Kremlin", ["Moscow Kremlin"], "Kremlin"),
    "beyaz saray": ("White House", ["White House Washington"], "Beyaz Saray"),
    "birleşmiş milletler": ("United Nations", ["United Nations headquarters New York"], "Birleşmiş Milletler"),
    "nato": ("NATO", ["NATO headquarters Brussels"], "NATO"),
    "avrupa birliği": ("European Union", ["European Parliament building"], "Avrupa Birliği"),
    "dünya bankası": ("World Bank", ["World Bank headquarters Washington"], "Dünya Bankası"),
    "ımf": ("International Monetary Fund", ["IMF headquarters Washington"], "IMF"),
    "wall street": ("Wall Street", ["Wall Street New York Stock Exchange"], "Wall Street"),
    "merkez bankası": ("Central Bank of the Republic of Turkey",
                       ["Central Bank of the Republic of Turkey building"], "Merkez Bankası"),
    "voc": ("Dutch East India Company", ["Dutch East India Company ship painting"], "VOC"),
    "doğu hindistan şirketi": ("Dutch East India Company", ["Dutch East India Company ship painting"], "VOC"),
    "ekim devrimi": ("October Revolution", ["October Revolution 1917 photograph"], "Ekim Devrimi"),
    "paris komünü": ("Paris Commune", ["Paris Commune 1871 barricade"], "Paris Komünü"),
    "sanayi devrimi": ("Industrial Revolution", ["Industrial Revolution factory 19th century"], "Sanayi Devrimi"),
    "berlin duvarı": ("Berlin Wall", ["Berlin Wall"], "Berlin Duvarı"),
}
ENTITY = {k: {"entity": e, "queries": q, "caption": c} for k, (e, q, c) in _E.items()}
NUMBER = re.compile(r"(%\s?\d+[.,]?\d*|\d+[.,]?\d*\s*(?:milyon|milyar|bin|trilyon)|yüzde\s?\d+"
                    r"|\d{1,3}(?:\.\d{3})+(?:,\d+)?)\s*(\w+)?", re.I)
YEAR = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})(?:['’]?\w*)?")


def _find(table, text):
    low = tr_lower(text)
    return [(k, v) for k, v in table.items() if re.search(r"(?<!\w)" + re.escape(k), low)]


def choose(text, allow_image=True):
    """Returns (template, params) for the text of one beat. allow_image=False never picks a real image
    (used for variety, and when no fitting image was found for a beat)."""
    low = tr_lower(text)
    m = NUMBER.search(text)
    if m:
        return "number", {"value": m.group(1).strip(), "unit": (m.group(2) or "").strip(),
                          "icon": "coin_stack" if re.search(r"florin|lira|dolar|avro|euro|para|sermaye|\btl\b|₺|\$|€",
                                                            low) else "chart"}
    entities = _find(ENTITY, text)
    if allow_image and entities:
        e = entities[0][1]
        return "image", {"entity": e["entity"], "queries": list(e["queries"]), "caption": e["caption"]}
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
    prev = None
    for b in beats:
        if not b["sentences"]:
            continue
        text = " ".join(sentences[i]["text"] for i in b["sentences"])
        b["template"], b["params"] = choose(text, allow_image=prev != "image")   # no two images in a row
        prev = b["template"]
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
