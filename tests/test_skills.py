"""The Claude Code skill path: shared directing rules, plan lint, image picks and candidate sheets, the draft
voice, preview frame sheets, and the commands the skills call (no video rendering)."""
import json
import os
import re

import numpy as np
import pytest
from PIL import Image

from animate_studio import cli
from animate_studio import settings as S
from animate_studio.article import parse
from animate_studio.plan import directing, lint as L
from animate_studio.scene.templates import TEMPLATES

ARTICLE = """Çarşının yeni düzeni

Mahallenin eski çarşısı bir yılda değişti.

Esnaf kira artışından şikâyetçi, belediye ise yeni bir plan açıkladı.

Plana göre dükkânların yüzde kırkı yenilenecek. Belediye başkanı projeyi tanıttı.

Çarşının geleceği şimdilik belirsiz.
"""

TRANSCRIPT = """Kentin eski limanı ve yeni düzen.

Ayşe Demir imzalı köşe yazısı.

Liman yıllardır sessiz.

Eski iskelede artık gemi yok.
"""

SKILLS = os.path.join(os.path.dirname(__file__), "..", ".claude", "skills")


@pytest.fixture
def doc():
    return parse(ARTICLE)


def clean_plan(doc):
    n = len(doc["sentences"])
    assert n >= 4
    return {"beats": [
        {"sentences": [], "template": "title", "params": {"text": "Çarşının yeni düzeni"}, "duration": 2.5},
        {"sentences": [0], "template": "crowd", "label": "ESKİ ÇARŞI", "params": {"count": 6, "role": "shopkeeper",
                                                                               "name": "ESNAF"}},
        {"sentences": [1], "template": "two_figures", "params": {"left": {"role": "shopkeeper"},
                                                                 "right": {"role": "politician"},
                                                                 "relation": "conflict"}},
        {"sentences": list(range(2, n - 1)), "template": "number",
         "params": {"value": "%40", "unit": "dükkân", "icon": "building"}},
        {"sentences": [n - 1], "template": "object", "params": {"icon": "question", "name": "BELİRSİZ"}},
    ]}


def problems(plan, doc, level=None, **kw):
    found = L.lint(plan, doc, **kw)
    return [m for lv, _, m in found if level in (None, lv)]


# ---------------- directing rules ----------------
def test_api_planner_and_skills_share_the_directing_rules():
    from animate_studio.plan import llm
    rules = directing.rules()
    assert "Every sentence belongs to exactly one beat" in rules
    assert rules in llm.system_prompt()
    assert "Return ONLY JSON" in llm.system_prompt()
    assert directing.brief().startswith(rules)
    assert "### image" in directing.brief()


def test_catalog_prints_rules_and_templates(capsys):
    assert cli.main(["catalog"]) == 0
    out = capsys.readouterr().out
    assert "# Directing rules" in out and "### figure" in out


def test_sentences_are_numbered_with_their_section(doc):
    lines = directing.numbered(doc).splitlines()
    assert lines[0].startswith("[0] (-) Mahallenin")
    assert len(lines) == len(doc["sentences"])


# ---------------- lint ----------------
def test_lint_table_matches_the_catalog():
    import inspect
    assert set(L.PARAMS) == set(TEMPLATES)
    for name, params in L.PARAMS.items():
        text = inspect.getdoc(TEMPLATES[name])
        for p in params:
            assert re.search(rf"\b{p}\b", text), f"{name}: {p} is not in the docstring"


def test_object_catalog_names_every_icon():
    import inspect
    from animate_studio.scene.icons import ICONS
    text = inspect.getdoc(TEMPLATES["object"])
    assert all(name in text for name in ICONS)


def test_a_good_plan_is_clean(doc):
    assert L.lint(clean_plan(doc), doc) == []


def test_lost_repeated_and_misordered_sentences_are_errors(doc):
    plan = clean_plan(doc)
    plan["beats"][2]["sentences"] = [0]                   # 0 twice, 1 lost
    errs = problems(plan, doc, "error")
    assert any("already in" in m for m in errs) and any("in no beat" in m for m in errs)
    plan = clean_plan(doc)
    plan["beats"][1], plan["beats"][2] = plan["beats"][2], plan["beats"][1]
    assert any("out of order" in m for m in problems(plan, doc, "error"))
    plan = clean_plan(doc)
    plan["beats"][1]["sentences"] = [0, 2]
    plan["beats"][3]["sentences"] = [1] + plan["beats"][3]["sentences"][1:]
    assert any("consecutive" in m for m in problems(plan, doc, "error"))
    plan = clean_plan(doc)
    plan["beats"][1]["sentences"] = [0, 99]
    assert any("no sentence 99" in m for m in problems(plan, doc, "error"))


def test_names_that_would_be_drawn_as_something_else_are_errors(doc):
    plan = clean_plan(doc)
    plan["beats"][4]["params"]["icon"] = "rocket"
    plan["beats"][1]["params"]["role"] = "astronaut"
    plan["beats"][2]["params"]["left"]["role"] = "pirate"
    plan["beats"].append({"sentences": [], "template": "figure", "duration": 2,
                          "params": {"figure": {"role": "worker"}, "pose": "dance"}})
    plan["beats"].append({"sentences": [], "template": "slideshow", "duration": 2})
    errs = " ".join(problems(plan, doc, "error"))
    for word in ("rocket", "astronaut", "pirate", "dance", "slideshow"):
        assert word in errs


def test_image_beats_need_a_search_and_a_listed_pick(doc):
    plan = clean_plan(doc)
    plan["beats"][4] = {"sentences": plan["beats"][4]["sentences"], "template": "image", "params": {}}
    assert any("queries or an entity" in m for m in problems(plan, doc, "error"))
    plan["beats"][4]["params"] = {"queries": ["old market hall"], "pick": "b.jpg"}
    key = L.search_key(plan["beats"][4]["params"])
    assert any("not one of the candidates" in m for m in problems(plan, doc, "error", candidates={key: ["a.jpg"]}))
    assert not problems(plan, doc, "error", candidates={key: ["a.jpg", "b.jpg"]})
    assert any("no candidate sheet" in m for m in problems(plan, doc, "warning", candidates={}))


def test_text_limits_depend_on_the_format(doc):
    plan = clean_plan(doc)
    plan["beats"][1]["label"] = "ÇARŞININ GELECEĞİ BELİRSİZ"            # 26 characters
    assert any("label" in m for m in problems(plan, doc, "warning", fmt="vertical"))
    assert not problems(plan, doc, "warning", fmt="horizontal")
    plan["beats"][4] = {"sentences": plan["beats"][4]["sentences"], "template": "list",
                        "params": {"items": ["Kira artışları ve vergiler", "Plan"]}}
    assert any("over 18" in m for m in problems(plan, doc, "warning", fmt="horizontal"))


def test_warnings_for_ignored_fields_dashes_and_repetition(doc):
    plan = clean_plan(doc)
    plan["beats"][1]["duration"] = 4
    plan["beats"][1]["params"]["colour"] = "red"
    plan["beats"][4]["params"]["name"] = "BELİRSİZ \N{EM DASH} YARIN"
    warns = " ".join(problems(plan, doc, "warning"))
    assert "duration is ignored" in warns and "'colour'" in warns and "long dash" in warns
    same = {"template": "figure", "params": {"figure": {"role": "worker"}, "pose": "point"}}
    n = len(doc["sentences"])
    plan = {"beats": [{"sentences": [], "template": "title", "params": {"text": "Çarşı"}, "duration": 2}]
            + [dict(same, sentences=[i]) for i in range(n)]}
    warns = " ".join(problems(plan, doc, "warning"))
    assert "frozen video" in warns and "four times in a row" in warns


def test_transcript_intro_sentences_are_left_to_the_opening_card():
    doc = parse(TRANSCRIPT)
    plan = {"beats": [{"sentences": [0, 1], "template": "title", "params": {"text": "Liman"}},
                      {"sentences": [2], "template": "object", "params": {"icon": "ship"}},
                      {"sentences": [3], "template": "object", "params": {"icon": "door"}}]}
    found = L.lint(plan, doc)
    assert all(level == "warning" for level, _, _ in found)
    assert any("title or byline" in m for _, _, m in found)
    plan["beats"] = plan["beats"][1:]
    assert L.lint(plan, doc) == []                      # no silent title needed: the card is narrated


# ---------------- draft voice ----------------
def test_draft_voice_follows_spoken_length(tmp_path):
    from animate_studio.tts import audio as A
    from animate_studio.tts.engines import draft
    short, long_ = str(tmp_path / "s.wav"), str(tmp_path / "l.wav")
    draft("Çarşı değişti.", short, {})
    draft("Mahallenin eski çarşısı bir yılda tamamen değişti, esnaf şikâyetçi.", long_, {})
    a, b = A.read(short), A.read(long_)
    assert 0.5 < len(a) / A.SR < len(b) / A.SR < 8
    assert np.abs(b).max() > 0.1                          # a signal for pause detection, not silence


def test_create_and_render_refuse_the_draft_voice(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    article = tmp_path / "a.txt"
    article.write_text(ARTICLE, encoding="utf-8")
    config = tmp_path / "c.yaml"
    config.write_text("tts:\n  engine: draft\n", encoding="utf-8")
    called = []
    monkeypatch.setattr(cli, "_produce", lambda *a, **k: called.append(1))
    assert cli.main(["create", str(article), "--config", str(config)]) == 1
    assert not called
    with pytest.raises(SystemExit):
        cli.main(["render", "x", "--tts", "draft"])


# ---------------- commands the skills call ----------------
@pytest.fixture
def run(tmp_path, monkeypatch):
    saved = (S.WORK, S.OUTPUT, S.CACHE)
    monkeypatch.chdir(tmp_path)
    article = tmp_path / "a.txt"
    article.write_text(ARTICLE, encoding="utf-8")
    yield article
    S.WORK, S.OUTPUT, S.CACHE = saved


def test_start_prints_the_sentences_and_leaves_the_plan_alone(run, capsys):
    assert cli.main(["start", str(run), "--name", "t"]) == 0
    out = capsys.readouterr().out
    assert "name: t" in out and "[0] (-) Mahallenin eski" in out
    root = os.path.join(S.WORK, "t")
    assert os.path.exists(os.path.join(root, "article.json"))
    assert not os.path.exists(os.path.join(root, "plan.json"))


def test_lint_exit_code_follows_errors(run, capsys):
    assert cli.main(["start", str(run), "--name", "t"]) == 0
    doc = json.load(open(os.path.join(S.WORK, "t", "article.json"), encoding="utf-8"))
    path = os.path.join(S.WORK, "t", "plan.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(clean_plan(doc), f, ensure_ascii=False)
    assert cli.main(["lint", "t"]) == 0
    assert "plan is clean" in capsys.readouterr().out
    plan = clean_plan(doc)
    plan["beats"][4]["params"]["icon"] = "rocket"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False)
    assert cli.main(["lint", "t"]) == 1
    assert "ERROR" in capsys.readouterr().out
    assert cli.main(["lint", "nope"]) == 1


def _skill_files():
    out = []
    for root, _, files in os.walk(SKILLS):
        out += [os.path.join(root, f) for f in files if f.endswith(".md")]
    return out


def test_skills_exist_with_frontmatter():
    names = []
    for path in _skill_files():
        if os.path.basename(path) != "SKILL.md":
            continue
        text = open(path, encoding="utf-8").read()
        meta = re.match(r"---\n(.*?)\n---\n", text, re.S)
        assert meta, path
        name = re.search(r"^name: (\S+)$", meta.group(1), re.M).group(1)
        assert name == os.path.basename(os.path.dirname(path))
        assert re.search(r"^description: .{40,}", meta.group(1), re.M)
        names.append(name)
    assert {"article-video", "revise-video"} <= set(names)


def test_skills_only_call_commands_that_exist():
    parser = cli.build_parser()
    commands = set(next(a for a in parser._actions if a.dest == "command").choices)
    used = set()
    for path in _skill_files():
        used |= set(re.findall(r"`AS (\w+)", open(path, encoding="utf-8").read()))
    assert used and used <= commands, used - commands


def test_skill_files_have_no_long_dashes():
    for path in _skill_files():
        text = open(path, encoding="utf-8").read()
        assert "\N{EN DASH}" not in text and "\N{EM DASH}" not in text, path


# ---------------- image picks and candidate sheets ----------------
def _candidates(tmp_path):
    out = []
    for i, colour in enumerate(("red", "green", "blue")):
        thumb = tmp_path / f"t{i}.png"
        Image.new("RGB", (400, 300), colour).save(thumb)
        out.append({"source": "commons", "via": "search", "rank": i, "title": f"Market {i}.jpg",
                    "url": f"https://example.org/m{i}.jpg", "thumb": str(thumb), "license": "CC BY 4.0",
                    "author": "A", "description": "old market", "width": 2000, "height": 1500,
                    "provider": "Wikimedia Commons"})
    return out


def test_a_pick_wins_while_it_is_still_a_candidate(tmp_path, monkeypatch):
    from animate_studio.images import choose, process, sources
    cands = _candidates(tmp_path)
    monkeypatch.setattr(sources, "candidates", lambda q, e=None: cands)
    monkeypatch.setattr(sources, "download", lambda url: url)
    monkeypatch.setattr(choose, "claude_available", lambda: False)
    chosen, _ = process.find_image("eski çarşı", {"queries": ["old market"], "pick": "Market 2.jpg"}, {})
    assert chosen["title"] == "Market 2.jpg"
    chosen, _ = process.find_image("eski çarşı", {"queries": ["old market"], "pick": "https://example.org/m1.jpg"}, {})
    assert chosen["title"] == "Market 1.jpg"
    chosen, _ = process.find_image("eski çarşı", {"queries": ["old market"], "pick": "Gone.jpg"}, {})
    assert chosen is not None                              # falls back to the normal choice


def test_candidate_sheets_list_picks_that_lint_accepts(tmp_path, monkeypatch, doc):
    from animate_studio.images import process, sources
    cands = _candidates(tmp_path)
    monkeypatch.setattr(sources, "candidates", lambda q, e=None: cands)
    monkeypatch.setattr(sources, "download", lambda url: url)
    plan = clean_plan(doc)
    plan["beats"][4] = {"id": 4, "sentences": plan["beats"][4]["sentences"], "template": "image",
                        "params": {"queries": ["old market"], "caption": "Eski çarşı"}}
    for i, b in enumerate(plan["beats"]):
        b["id"] = i
    searches = process.candidate_sheets(plan, doc, str(tmp_path), {})
    assert len(searches) == 1 and len(searches[0]["candidates"]) == 3
    assert os.path.exists(searches[0]["sheet"])
    picks = process.picks_by_search(str(tmp_path))
    plan["beats"][4]["params"]["pick"] = searches[0]["candidates"][1]["pick"]
    assert not problems(plan, doc, "error", candidates=picks)


def test_circle_crop_is_drawn_where_prepare_cuts():
    from animate_studio.images.process import show_circle_crop
    im = show_circle_crop(Image.new("RGB", (400, 200), "white"))
    px = im.load()
    assert px[100, 100] != (255, 255, 255)                  # left edge of the centred 200 px circle
    assert px[20, 100] == (255, 255, 255)


# ---------------- preview ----------------
def test_beat_marks_follow_the_timing():
    from animate_studio.preview import AT, beat_marks
    plan = {"beats": [{"id": 0, "sentences": [], "template": "title"},
                      {"id": 1, "sentences": [0, 1], "template": "figure"},
                      {"id": 2, "sentences": [2], "template": "map"}]}
    timing = {"beats": {"0": {"duration": 2.0}, "1": {"duration": 5.0}, "2": {"duration": 3.0}}}
    marks = beat_marks(plan, timing)
    assert [round(t, 3) for t, _ in marks] == [round(AT * 2, 3), round(2 + AT * 5, 3), round(7 + AT * 3, 3), 11.5]
    assert marks[1][1][0] == "b1  figure" and "sentences 0-1" in marks[1][1][1]
    assert marks[-1][1][0] == "closing card"
    # where the scene says the beats really started (each ends a little before its audio)
    real = {"beats": {"0": 0.0, "1": 1.9, "2": 6.8}, "closing": 9.7}
    marks = beat_marks(plan, timing, real)
    assert [round(t, 3) for t, _ in marks] == [round(AT * 1.9, 3), round(1.9 + AT * 4.9, 3),
                                               round(6.8 + AT * 2.9, 3), 11.2]
    assert "6.8s" in marks[2][1][1]


def test_contact_sheet_fits_any_shape_and_turkish_labels(tmp_path):
    from animate_studio.sheets import contact_sheet
    tiles = [(Image.new("RGB", (160, 90), "red"), ["b0  title", "silent, 0.0s"]),
             (Image.new("RGB", (90, 160), "blue"), ["b1  figure", "İŞÇİ ĞÜŞÖÇ"])]
    out = contact_sheet(tiles, str(tmp_path / "s.png"), cols=2, tile_width=200)
    with Image.open(out) as im:
        assert im.size[0] == 2 * 210 + 10


def test_preview_video_loses_its_audio_and_gives_frames(tmp_path):
    import av
    from animate_studio.preview import frames_at, strip_audio
    src = str(tmp_path / "in.mp4")
    with av.open(src, "w") as c:
        v = c.add_stream("libx264", rate=10)
        v.width, v.height, v.pix_fmt = 64, 48, "yuv420p"
        a = c.add_stream("aac", rate=24000)
        for i in range(20):
            frame = av.VideoFrame.from_ndarray(np.full((48, 64, 3), i * 12, np.uint8), format="rgb24")
            for p in v.encode(frame):
                c.mux(p)
        for p in v.encode():
            c.mux(p)
        for k in range(24):
            af = av.AudioFrame.from_ndarray(np.zeros((2, 1024), np.float32), format="fltp", layout="stereo")
            af.sample_rate, af.pts = 24000, k * 1024
            for p in a.encode(af):
                c.mux(p)
        for p in a.encode():
            c.mux(p)
    dst = strip_audio(src, str(tmp_path / "out.mp4"))
    with av.open(dst) as c:
        assert len(c.streams.video) == 1 and len(c.streams.audio) == 0
    frames = frames_at(dst, [0.0, 1.0, 5.0])
    assert len(frames) == 3 and frames[0].size == (64, 48)
