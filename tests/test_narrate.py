"""Beat narration end to end, with a fake engine that writes speech-like audio (no network)."""
import json

import numpy as np
import pytest

from animate_studio.article import parse
from animate_studio.tts import audio as A
from animate_studio.tts import engines
from animate_studio.tts.narrate import narrate

ARTICLE = """Başlık

Gemiler 1595’te yola çıktı. Dönüş iki yıl sürdü.

QXZ raporu 12.000 kişiyi saydı.
"""
PLAN = {"beats": [{"id": 0, "sentences": [], "template": "title", "params": {}, "duration": 2.0},
                  {"id": 1, "sentences": [0, 1], "template": "object", "params": {}},
                  {"id": 2, "sentences": [2], "template": "object", "params": {}}]}


@pytest.fixture
def fake_engine(monkeypatch):
    calls = []

    def synth(text, path, settings):
        calls.append(text)
        rng = np.random.default_rng(len(calls))
        parts = [np.zeros(int(A.SR * 0.2), np.float32)]
        for sentence in [s for s in text.split(".") if s.strip()]:
            parts.append(rng.normal(0, 0.05, int(A.SR * 0.06 * len(sentence))).astype(np.float32))
            parts.append(np.zeros(int(A.SR * 0.4), np.float32))
        A.write(path, np.concatenate(parts))

    monkeypatch.setitem(engines.ENGINES, "fake", synth)
    monkeypatch.setattr("animate_studio.tts.narrate.ENGINES", engines.ENGINES)
    return calls


def run(tmp_path, settings=None):
    doc = parse(ARTICLE)
    cfg = {"engine": "fake", "rate": 1.0, **(settings or {})}
    return narrate(doc, PLAN, cfg, str(tmp_path / "work"), cache_dir=str(tmp_path / "cache"))


def test_beats_get_audio_words_and_spoken_text(tmp_path, fake_engine):
    timing = run(tmp_path)
    silent, two, one = (timing["beats"][k] for k in ("0", "1", "2"))
    assert silent["audio"] is None and silent["duration"] == 2.0
    assert fake_engine == ["Gemiler bin beş yüz doksan beşte yola çıktı. Dönüş iki yıl sürdü.",
                           "QXZ raporu on iki bin kişiyi saydı."]
    assert [w["w"] for w in two["words"]] == "Gemiler 1595’te yola çıktı. Dönüş iki yıl sürdü.".split()
    assert two["duration"] > two["speech"] > 0
    assert abs(two["words"][-1]["end"] - two["speech"]) < 1e-2
    saved = json.loads((tmp_path / "work" / "timing.json").read_text(encoding="utf-8"))
    assert saved["beats"]["2"]["chunks"]


def test_unchanged_text_is_not_synthesised_again(tmp_path, fake_engine):
    run(tmp_path)
    run(tmp_path)
    assert len(fake_engine) == 2
    run(tmp_path, {"rate": 1.1})
    assert len(fake_engine) == 4


def test_unknown_initialisms_are_listed(tmp_path, fake_engine):
    run(tmp_path)
    assert (tmp_path / "work" / "unknown_initialisms.txt").read_text(encoding="utf-8").split() == ["QXZ"]


def test_every_beat_has_the_same_speech_level(tmp_path, fake_engine):
    timing = run(tmp_path)
    levels = [20 * np.log10(A.speech_rms(A.read(timing["beats"][k]["audio"]))) for k in ("1", "2")]
    assert abs(levels[0] - levels[1]) < 1.5
