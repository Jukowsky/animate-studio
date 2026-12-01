"""Long videos must not run out of memory: sounds are mixed once at the end instead of overlaid one by one onto
a growing track, and subtitle mobjects of chunks already shown are dropped (no video rendering)."""
from types import SimpleNamespace

import numpy as np

from animate_studio.scene import sfx
from animate_studio.scene import theme as T
from animate_studio.scene.video import ArticleVideo
from animate_studio.tts import audio as A


def test_sounds_are_mixed_at_their_times_with_their_gains(tmp_path, monkeypatch):
    sr = 1000
    one, two = str(tmp_path / "one.wav"), str(tmp_path / "two.wav")
    A.write(one, np.full(100, 0.5, dtype=np.float32), sr)
    A.write(two, np.full(50, 0.25, dtype=np.float32), sr)
    reads = []
    real_read = A.read
    monkeypatch.setattr(A, "read", lambda path, rate=A.SR: reads.append(path) or real_read(path, rate))
    out = str(tmp_path / "mix.wav")
    length = sfx.mix_sounds([(one, 0.0, None), (two, 0.05, -6.0), (two, 0.5, None), (one, 0.9, 0)], out, sr)
    assert abs(length - 1.0) < 1e-6
    x = A.read(out, sr)
    assert abs(x[10] - 0.5) < 0.01                              # first sound alone
    assert abs(x[70] - (0.5 + 0.25 * A.db(-6))) < 0.01         # second sound added on top, 6 dB down
    assert abs(x[520] - 0.25) < 0.01 and abs(x[300]) < 0.01    # placed at 0.5 s, silence before it
    assert reads.count(two) == 1                                # a sound used twice is read once


def test_mixed_track_is_clipped_like_an_overlay(tmp_path):
    sr = 1000
    loud = str(tmp_path / "loud.wav")
    A.write(loud, np.full(100, 0.8, dtype=np.float32), sr)
    out = str(tmp_path / "mix.wav")
    sfx.mix_sounds([(loud, 0.0, None), (loud, 0.0, None)], out, sr)
    assert np.abs(A.read(out, sr)).max() <= 1.0


def _scene(time=0.0):
    s = ArticleVideo.__new__(ArticleVideo)           # no Manim setup: only the bookkeeping is tested
    s.renderer = SimpleNamespace(skip_animations=False, time=time)
    s._sounds = []
    return s


def test_scene_records_sounds_instead_of_overlaying_them():
    s = _scene(3.0)
    s.add_sound("beat.wav")
    s.add_sound("pop.wav", time_offset=0.5, gain=-6)
    assert s._sounds == [("beat.wav", 3.0, None), ("pop.wav", 3.5, -6)]
    s.renderer.skip_animations = True
    s.add_sound("skipped.wav")
    assert len(s._sounds) == 2


def test_subtitles_already_shown_are_dropped_from_the_cache():
    s = _scene()
    s.L = T.Layout(14.2222, 8.0)
    s._sub_cache = {}
    s._sub_chunk = [[{"w": w}] for w in ("Bir", "iki", "üç")]
    s._subtitle_base(0)
    s._subtitle_base(0)
    s._subtitle_base(1)
    assert set(s._sub_cache) == {1}
    s._subtitle_base(2)
    assert set(s._sub_cache) == {2}


def test_waits_are_rendered_frame_by_frame_so_subtitles_move_on():
    """Manim freezes a wait into one frame unless the scene asks to update every frame; the subtitle
    updater has no dt parameter, so without the flag the subtitle stopped for the rest of each beat."""
    s = ArticleVideo.__new__(ArticleVideo)
    s.setup()
    assert s.always_update_mobjects is True
