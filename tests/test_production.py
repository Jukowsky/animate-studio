"""Production behaviour: newsTTS_Sol input, the narrated opening card, config and paths, CLI exit codes."""
import os

import pytest

from animate_studio import cli
from animate_studio import settings as S
from animate_studio.article import parse
from animate_studio.plan import rules
from animate_studio.plan.schema import validate

TRANSCRIPT = """Kentin eski limanı ve yeni düzen.

Ayşe Demir imzalı köşe yazısı.

Liman yıllardır sessiz.

Eski iskelede artık gemi yok. 1990'larda burada binlerce işçi çalışıyordu.

Bugün yalnızca birkaç balıkçı kaldı.
"""


def test_newstts_transcript_is_recognised():
    doc = parse(TRANSCRIPT)
    assert doc["title"] == "Kentin eski limanı ve yeni düzen"
    assert doc["author"] == "Ayşe Demir"
    assert doc["intro"] == [0, 1]
    texts = [s["text"] for s in doc["sentences"]]
    assert texts[:2] == ["Kentin eski limanı ve yeni düzen.", "Ayşe Demir imzalı köşe yazısı."]
    assert "Liman yıllardır sessiz." in texts
    assert texts[-1] == "Bugün yalnızca birkaç balıkçı kaldı."


def test_plain_article_is_not_mistaken_for_a_transcript():
    doc = parse("Bir başlık\n\nİlk paragraf burada bitti.\n\nİkinci paragraf da bitti.\n")
    assert doc["title"] == "Bir başlık" and "intro" not in doc


def test_title_and_byline_are_narrated_over_the_opening_card():
    doc = parse(TRANSCRIPT)
    plan = validate(rules.build_plan(doc), doc, fallback=rules.choose)
    first = plan["beats"][0]
    assert first["template"] == "title" and first["sentences"] == [0, 1]
    assert first["params"] == {"text": doc["title"], "subtitle": "Ayşe Demir"}
    assert not any(b["template"] == "title" and not b["sentences"] for b in plan["beats"])
    covered = sorted(i for b in plan["beats"] for i in b["sentences"])
    assert covered == list(range(len(doc["sentences"])))


def test_config_merges_over_defaults(tmp_path, monkeypatch):
    user = tmp_path / "my.yaml"
    user.write_text("tts:\n  voice: tr-TR-Chirp3-HD-Kore\nvideo:\n  quality: low\n", encoding="utf-8")
    cfg = S.load(str(user))
    assert cfg["tts"]["voice"] == "tr-TR-Chirp3-HD-Kore" and cfg["tts"]["engine"] == "chirp3"
    assert cfg["video"] == {"format": "horizontal", "quality": "low"}


def test_paths_come_from_config_then_environment_then_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ANIMATE_STUDIO_CACHE", str(tmp_path / "shared-cache"))
    work, output, cache = S.configure({"paths": {"work": str(tmp_path / "w")}})
    assert work == str(tmp_path / "w")
    assert output == str(tmp_path / "output")
    assert cache == str(tmp_path / "shared-cache")


def test_catalog_exits_zero(capsys):
    assert cli.main(["catalog"]) == 0
    assert "### image" in capsys.readouterr().out


def test_missing_article_exits_one(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert cli.main(["create", str(tmp_path / "nope.txt")]) == 1


def test_chirp_problem_fails_before_anything_is_synthesised(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    article = tmp_path / "a.txt"
    article.write_text(TRANSCRIPT, encoding="utf-8")
    called = []
    monkeypatch.setattr("animate_studio.tts.narrate.narrate", lambda *a, **k: called.append(1))
    assert cli.main(["create", str(article), "--name", "t"]) == 1
    assert not called
    assert not os.listdir(tmp_path / "output")          # the directory check may create it; no video in it


def test_check_reports_and_fails_without_credentials(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.setattr("animate_studio.checks.rendering", lambda: ("ok", "stubbed"))
    monkeypatch.setattr("animate_studio.checks.font", lambda: ("ok", "stubbed"))
    assert cli.main(["check"]) == 1
    out = capsys.readouterr().out
    assert "[FAIL] voice" in out and "GOOGLE_APPLICATION_CREDENTIALS" in out
    assert "[ok  ] directories" in out


@pytest.fixture(autouse=True)
def restore_paths():
    saved = (S.WORK, S.OUTPUT, S.CACHE)
    yield
    S.WORK, S.OUTPUT, S.CACHE = saved


def test_failed_render_stops_the_frame_writer_thread():
    """Manim's writer thread is not a daemon: if it kept waiting, a failed render would never exit."""
    import threading
    from queue import Queue
    from types import SimpleNamespace

    from animate_studio.scene.video import stop_writer

    q = Queue()

    def listen():
        while q.get()[1] is not None:
            pass

    thread = threading.Thread(target=listen)
    thread.start()
    closed = []
    writer = SimpleNamespace(queue=q, writer_thread=thread,
                             video_container=SimpleNamespace(close=lambda: closed.append(True)))
    stop_writer(SimpleNamespace(renderer=SimpleNamespace(file_writer=writer)))
    assert not thread.is_alive() and closed
    stop_writer(SimpleNamespace())                    # a scene that failed before rendering anything
