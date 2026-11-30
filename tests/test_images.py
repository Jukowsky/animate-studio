"""Automatic images, offline: licenses, the source chain with mocked APIs, choosing, re-planning, credits."""
import json
import types

import pytest
from PIL import Image

from animate_studio import settings as S
from animate_studio.article import parse
from animate_studio.images import choose, licenses, process, sources
from animate_studio.plan import rules
from animate_studio.scene.video import credit_pages


@pytest.mark.parametrize("name, expected", [
    ("Public domain", "Public domain"), ("PD-old-70", "Public domain"), ("pd", "Public domain"),
    ("CC0", "CC0"), ("cc-zero", "CC0"),
    ("CC BY 4.0", "CC BY 4.0"), ("CC BY-SA 3.0", "CC BY-SA 3.0"), ("cc-by-sa-4.0", "CC BY-SA 4.0"),
    ("CC BY-SA 3.0 de", "CC BY-SA 3.0"), ("CC BY 2.0", "CC BY 2.0"),
    ("CC BY-NC 2.0", None), ("CC BY-ND 4.0", None), ("CC BY-NC-SA 3.0", None), ("Fair use", None),
    ("GFDL", None), ("All rights reserved", None), ("", None), ("Attribution", None), ("cc-by-sa-4.0-nc", None),
])
def test_license_classification(name, expected):
    assert licenses.classify(name) == expected


def test_commons_license_respects_nonfree_flag():
    assert licenses.commons({"LicenseShortName": {"value": "CC BY-SA 4.0"}}) == "CC BY-SA 4.0"
    assert licenses.commons({"LicenseShortName": {"value": "CC BY-SA 4.0"}, "NonFree": {"value": "true"}}) is None
    assert licenses.commons({"LicenseShortName": {"value": "GFDL"}, "License": {"value": "cc-by-sa-3.0"}}) \
        == "CC BY-SA 3.0"


def test_openverse_license():
    assert licenses.openverse("by-sa", "2.0") == "CC BY-SA 2.0"
    assert licenses.openverse("pdm") == "Public domain"
    assert licenses.openverse("by-nc", "2.0") is None


def commons_page(title, license_name="CC BY-SA 4.0", width=2000, height=1500, index=1, nonfree=False):
    meta = {"LicenseShortName": {"value": license_name}, "Artist": {"value": "<a href='x'>Jan Painter</a>"},
            "ImageDescription": {"value": f"<p>{title} description</p>"}}
    if nonfree:
        meta["NonFree"] = {"value": "true"}
    return {"title": f"File:{title}.jpg", "index": index,
            "imageinfo": [{"url": f"https://upload.example/{title}.jpg",
                           "thumburl": f"https://upload.example/thumb/{title}.jpg/1600px-{title}.jpg",
                           "descriptionurl": f"https://commons.example/{title}", "width": width, "height": height,
                           "extmetadata": meta}]}


@pytest.fixture
def fake_apis(monkeypatch, tmp_path):
    """Scripted image APIs; records every call."""
    monkeypatch.setattr(S, "CACHE", str(tmp_path / "cache"))
    calls = []

    def get_json(url, params):
        calls.append((url, dict(params)))
        if "wikipedia.org" in url:
            return {"query": {"pages": {"1": {"pageimage": "Fleet_painting.jpg"}}}}
        if "wikidata" in url:
            return {"entities": {"Q1": {"claims": {"P18": [{"mainsnak": {"datavalue": {"value": "Fleet painting.jpg"}}}]}}}}
        if "openverse" in url:
            return {"results": [{"title": "Harbour photo", "url": "https://ov.example/h.jpg", "thumbnail": "https://ov.example/t",
                                 "width": 3000, "height": 2000, "license": "by", "license_version": "2.0",
                                 "creator": "Someone", "source": "flickr", "foreign_landing_url": "https://f.example"},
                                {"title": "NC photo", "url": "https://ov.example/nc.jpg", "width": 3000, "height": 2000,
                                 "license": "by-nc", "license_version": "2.0"}]}
        if params.get("generator") == "search":
            return {"query": {"pages": {
                "1": commons_page("Ship model", index=1),
                "2": commons_page("Tiny", width=300, height=200, index=2),
                "3": commons_page("Secret", license_name="CC BY-NC 2.0", index=3),
                "4": commons_page("Logo", nonfree=True, index=4)}}}
        return {"query": {"pages": {"9": commons_page("Fleet painting", license_name="Public domain")}}}

    monkeypatch.setattr(sources, "get_json", get_json)

    def get_bytes(url, limit=0):
        from io import BytesIO
        buf = BytesIO()
        Image.new("RGB", (900, 800), (120, 90, 60)).save(buf, "JPEG")
        return buf.getvalue()

    monkeypatch.setattr(sources, "get_bytes", get_bytes)
    return calls


def test_chain_filters_licenses_and_sizes(fake_apis):
    found = sources.candidates(["dutch ship"], entity="Dutch East India Company")
    titles = [c["title"] for c in found]
    assert titles[0] == "Fleet painting.jpg" and found[0]["via"] == "entity"
    assert "Ship model.jpg" in titles and "Harbour photo" in titles
    assert not {"Tiny.jpg", "Secret.jpg", "Logo.jpg", "NC photo"} & set(titles)
    ship = next(c for c in found if c["title"] == "Ship model.jpg")
    assert ship["thumb"].endswith("400px-Ship model.jpg") and ship["author"] == "Jan Painter"


def test_chain_stops_when_enough(fake_apis):
    sources.candidates(["q1", "q2", "q3"], entity="X", enough=1)
    assert not any("openverse" in url for url, _ in fake_apis)
    assert sum(1 for _, p in fake_apis if p.get("generator") == "search") == 0


def test_results_are_cached(fake_apis):
    sources.candidates(["dutch ship"])
    n = len(fake_apis)
    sources.candidates(["dutch ship"])
    assert len(fake_apis) == n


def test_failing_source_gives_no_candidates_not_a_crash(monkeypatch, tmp_path):
    monkeypatch.setattr(S, "CACHE", str(tmp_path / "cache"))

    def boom(url, params):
        raise OSError("network down")
    monkeypatch.setattr(sources, "get_json", boom)
    assert sources.candidates(["anything"], entity="X") == []


def test_wikimedia_requests_are_paced(monkeypatch):
    clock, sleeps = [100.0], []
    monkeypatch.setattr(sources.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(sources.time, "sleep", lambda s: (sleeps.append(s), clock.__setitem__(0, clock[0] + s)))
    monkeypatch.setattr(sources, "_last_request", {})
    monkeypatch.setattr(sources, "USER_AGENT", "animate-studio/0.2 (automatic explainer video tool)")
    sources._throttle("https://commons.wikimedia.org/w/api.php")
    sources._throttle("https://en.wikipedia.org/w/api.php")         # same bucket: waits for the 10/min pace
    assert sleeps and abs(sleeps[-1] - 6.2) < 1e-6
    sources.set_user_agent("animate-studio/0.2 (https://example.org; ops@example.org)")
    sources._throttle("https://www.wikidata.org/w/api.php")         # identified: 200/min pace
    assert abs(sleeps[-1] - 0.35) < 1e-6


def cand(title, via="search", rank=0, w=2000, h=1500, desc=""):
    return {"title": title, "via": via, "rank": rank, "width": w, "height": h, "description": desc}


def test_heuristic_prefers_entity_and_matching_words():
    cands = [cand("Random street", rank=0), cand("Galata Tower at dusk", rank=3), cand("Lead image", via="entity", rank=5)]
    assert choose.heuristic(cands, ["Galata Tower Istanbul"], "Galata Tower") == 2
    assert choose.heuristic(cands[:2], ["Galata Tower Istanbul"]) == 1


def test_heuristic_rejects_unrelated_and_penalises_maps():
    assert choose.heuristic([cand("Random street")], ["Galata Tower"]) is None
    cands = [cand("Galata Tower map", rank=0), cand("Galata Tower photo", rank=1)]
    assert choose.heuristic(cands, ["Galata Tower"]) == 1


def test_claude_choice_and_none(monkeypatch, tmp_path):
    thumb = tmp_path / "t.jpg"
    Image.new("RGB", (600, 400)).save(thumb)
    sent = {}

    def reply(text):
        return types.SimpleNamespace(stop_reason="end_turn", content=[types.SimpleNamespace(type="text", text=text)])

    class Messages:
        def __init__(self, answer):
            self.answer = answer

        def create(self, **kw):
            sent.update(kw)
            return reply(self.answer)

    def client(answer):
        c = types.SimpleNamespace(messages=Messages(answer))
        c.beta = types.SimpleNamespace(messages=c.messages)
        return c

    cands = [cand("A"), cand("B")]
    assert choose.ask_claude("metin", "alt", ["q"], cands, [thumb, thumb], "claude-sonnet-5-5",
                             client('{"choice": 1, "reason": "ok"}')) == 1
    blocks = sent["messages"][0]["content"]
    assert [b["type"] for b in blocks].count("image") == 2
    assert blocks[2]["source"]["media_type"] == "image/jpeg"
    assert sent["fallbacks"] == "default" and sent["betas"] == ["server-side-fallback-2026-07-01"]
    assert choose.ask_claude("m", "", [], cands, [thumb, thumb], "claude-sonnet-5-5",
                             client('{"choice": null, "reason": "no"}')) is None
    with pytest.raises(ValueError):
        choose.ask_claude("m", "", [], cands, [thumb, thumb], "claude-sonnet-5-5", client('{"choice": 7}'))


def test_pick_falls_back_to_heuristic_when_claude_fails(monkeypatch):
    monkeypatch.setattr(choose, "claude_available", lambda: True)

    def broken(*a, **k):
        raise RuntimeError("api down")
    monkeypatch.setattr(choose, "ask_claude", broken)
    cands = [cand("Galata Tower", via="entity")]
    assert choose.pick("metin", "", ["Galata Tower"], "Galata Tower", cands, ["t"], {}) == 0


ARTICLE = """Başlık

Ayasofya bin beş yüz yıllık bir yapıdır. Kentin en bilinen simgesidir.
"""


def test_prepare_images_finds_and_credits(fake_apis, tmp_path):
    doc = parse(ARTICLE)
    plan = {"beats": [{"id": 0, "sentences": [0], "template": "image",
                       "params": {"queries": ["dutch ship"], "entity": "Dutch East India Company", "caption": "Gemi"}}]}
    images, credits, new_plan = process.prepare_images(plan, doc, str(tmp_path / "work"), {"chooser": "heuristic"})
    assert new_plan["beats"][0]["template"] == "image"
    info = images["0"]
    assert info["path"].endswith("b000.png") and info["license"] == "Public domain"
    assert credits == ["Fleet painting.jpg | Jan Painter | Public domain | Wikimedia Commons"]


def test_beat_without_fitting_image_is_replanned(monkeypatch, tmp_path):
    monkeypatch.setattr(S, "CACHE", str(tmp_path / "cache"))
    monkeypatch.setattr(sources, "get_json", lambda url, params: {})
    doc = parse(ARTICLE)
    plan = {"beats": [{"id": 0, "sentences": [0], "template": "image", "params": {"queries": ["nothing"]}}]}
    images, credits, new_plan = process.prepare_images(plan, doc, str(tmp_path / "work"), {})
    assert images == {} and credits == []
    assert new_plan["beats"][0]["template"] not in ("image", None)


def test_rules_plan_images_for_known_entities_without_two_in_a_row():
    assert rules.choose("IMF yeni bir rapor yayımladı.")[0] == "image"
    template, params = rules.choose("Ayasofya yeniden açıldı.")
    assert template == "image" and params["entity"] == "Hagia Sophia" and params["queries"]
    assert rules.choose("Ayasofya yeniden açıldı.", allow_image=False)[0] != "image"
    doc = parse("Başlık\n\nAyasofya açıldı. Taksim kalabalıktı.\n\nAnıtkabir ziyaret edildi.\n")
    templates = [b.get("template") for b in rules.build_plan(doc)["beats"] if b["sentences"]]
    assert all(not (a == b == "image") for a, b in zip(templates, templates[1:]))


def test_credit_pages_keep_every_credit():
    credits = [f"Görsel {i} | Yazar {i} | CC BY-SA 4.0 | Wikimedia Commons" for i in range(30)]
    pages = credit_pages(credits, vertical=True)
    assert len(pages) > 1 and all(len(p) <= 12 for p in pages)
    text = " ".join(line.strip() for p in pages for line in p)
    assert all(f"Görsel {i} |" in text for i in range(30))
    assert all(len(line) <= 43 for p in pages for line in p)


def test_credit_lines_never_start_with_a_separator():
    credits = ["Vereenigde Oostindische Compagnie spiegelretourschip Amsterdam replica.jpg | McKarri | CC BY-SA 3.0 "
               "| Wikimedia Commons", "Harita: Natural Earth (kamu malı)"]
    for vertical in (True, False):
        lines = [line for p in credit_pages(credits, vertical) for line in p]
        assert not any(line.startswith("|") for line in lines)
        assert "replica.jpg |" in " ".join(lines)
