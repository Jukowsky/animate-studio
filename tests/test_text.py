"""Text is placed by font metrics: diacritics and descenders must not move a label (renders glyphs, no video)."""
import numpy as np
import pytest

from animate_studio.scene import theme as T


@pytest.mark.parametrize("plain, tricky", [("ISTANBUL", "İSTANBUL"), ("OSMAN", "ÖŞÇÜĞ"), ("aaaa", "yağış"),
                                            ("HAZIR", "HİSSEDAR, ŞİRKET")])
def test_centred_labels_share_the_baseline(plain, tricky):
    a, b = T.make_text(plain, 30, bold=True), T.make_text(tricky, 30, bold=True)
    T.center_on(a, [0, 1, 0])
    T.center_on(b, [0, 1, 0])
    assert abs(a.baseline() - b.baseline()) < 1e-3
    assert abs(a.cap_height() - b.cap_height()) < 1e-3


def test_metrics_follow_scaling():
    t = T.make_text("ŞÜKRAN", 30)
    T.center_on(t, [0, 0, 0])
    cap = t.cap_height()
    t.scale(2)
    assert abs(t.cap_height() - 2 * cap) < 1e-6
    T.center_on(t, [1, 2, 0])
    assert np.allclose(t.band_center(), [1, 2, 0])


def test_boxes_have_the_same_height_whatever_the_letters():
    a = T.pill("ESNAF")
    b = T.pill("İŞÇİ ÜYE, Ç")
    assert abs(a[0].height - b[0].height) < 1e-6


def test_stacked_lines_have_even_baselines():
    block = T.stack([T.make_text(s, 20) for s in ("Birinci satır", "yağmur gibi", "ÜÇÜNCÜ")])
    bases = [line.baseline() for line in block]
    assert abs((bases[0] - bases[1]) - (bases[1] - bases[2])) < 1e-6


def test_place_below_clears_multi_line_blocks():
    head = T.stack([T.make_text(s, 30, bold=True) for s in ("AMSTERDAM'DA", "İLK HİSSE")])
    T.center_on(head, [0, 1, 0])
    body = T.stack([T.make_text(s, 16) for s in ("400 yıl önce bir", "şirket doğuyor")])
    T.place_below(body, head, 0.2)
    assert abs(body.cap_top() - (head.baseline() - 0.2)) < 1e-6
    assert body.cap_top() < head[-1].baseline()          # below the last line of the title


def test_broken_text_cache_heals(tmp_path):
    from manim import config, tempconfig
    with tempconfig({"media_dir": str(tmp_path)}):
        first = T.make_text("Önbellek deneme", 20)
        svgs = list((tmp_path / "texts").glob("*.svg"))
        assert svgs
        for f in svgs:
            f.write_text("", encoding="utf-8")          # what a run killed mid-write leaves behind
        again = T.make_text("Önbellek deneme", 20)
        assert len(again) == len(first)
    assert config.media_dir != str(tmp_path)


def test_text_retries_until_the_svg_is_readable(monkeypatch):
    import xml.etree.ElementTree as ET
    real, calls = T.Text, []

    def flaky(content, **kw):
        calls.append(content)
        if len(calls) < 3:                      # an unfinished SVG twice, then a good one
            raise ET.ParseError("no element found: line 1, column 0")
        return real(content, **kw)

    monkeypatch.setattr(T, "Text", flaky)
    monkeypatch.setattr("time.sleep", lambda s: None)
    t = T.make_text("Gereken sermaye,", 20)
    assert len(calls) == 3 and len(t) == len("Gereken sermaye,")


def test_text_gives_up_after_a_few_attempts(monkeypatch):
    import xml.etree.ElementTree as ET

    def broken(content, **kw):
        raise ET.ParseError("no element found")

    monkeypatch.setattr(T, "Text", broken)
    monkeypatch.setattr("time.sleep", lambda s: None)
    with pytest.raises(ET.ParseError):
        T.make_text("Bozuk", 20)


def test_one_glyph_per_character_so_words_can_be_coloured():
    line = "Toprağı azdı ama"
    t = T.make_text(line, 24)
    assert len(t) == len(line)
    before = [g.get_center().copy() for g in t]
    t[8:12].set_color(T.GOLD)            # "azdı"
    assert all(np.allclose(g.get_center(), c) for g, c in zip(t, before))
