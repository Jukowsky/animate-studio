import numpy as np

from animate_studio.tts import audio as A
from animate_studio.tts.alignment import chunks, estimate, find_pauses, sentence_bounds, syllables, time_beat
from animate_studio.tts.spoken import speak, tokens

SR = 24000


def speechlike(*parts):
    """Noise for (True, seconds) speech parts and silence for (False, seconds) pauses."""
    rng = np.random.default_rng(0)
    out = [rng.normal(0, 0.2, int(SR * s)).astype(np.float32) if voiced else np.zeros(int(SR * s), np.float32)
           for voiced, s in parts]
    return np.concatenate(out)


def test_syllables():
    assert syllables("Amsterdam'da") == 4
    assert syllables("1602") >= 4
    assert syllables("\N{EM DASH}") == 0


def test_estimate_fills_duration_and_increases():
    times = estimate("Bir sefer iki yıl sürüyordu, gemiler dönmüyordu.".split(), 4.0)
    assert abs(times[-1]["end"] - 4.0) < 1e-6
    assert all(a["end"] <= b["start"] + 1e-9 for a, b in zip(times, times[1:]))


def test_chunks_split_on_punctuation_and_length():
    times = estimate("Bu düzeni koruyan, güneyliye kızdıkça patronunu sorgulamıyor.".split(), 3.0)
    parts = chunks(times, 3, 20)
    assert parts[0][-1]["w"] == "koruyan,"
    assert all(len(p) <= 3 for p in parts)


def test_ordinal_does_not_close_a_chunk():
    parts = chunks(estimate("16. yüzyılın sonunda".split(), 2.0), 3, 20)
    assert [w["w"] for w in parts[0]][:2] == ["16.", "yüzyılın"]


def test_find_pauses_ignores_edges_and_short_gaps():
    x = speechlike((False, 0.3), (True, 1.0), (False, 0.05), (True, 0.5), (False, 0.4), (True, 1.0), (False, 0.3))
    pauses = find_pauses(x, SR)
    assert len(pauses) == 1
    start, end = pauses[0]
    assert abs(start - 1.85) < 0.03 and abs(end - 2.25) < 0.03


def test_sentence_bounds_pick_the_pause_near_the_prediction():
    pauses = [(1.0, 1.15), (2.0, 2.45), (3.4, 3.5)]
    assert sentence_bounds(pauses, [2.1], 5.0) == [(2.0, 2.45)]
    assert sentence_bounds(pauses, [4.6], 5.0) is None


def test_beat_timing_follows_the_sentence_pause():
    a, b = "Gemiler 1595’te yola çıktı.", "Dönüş iki yıl sürdü."
    # the first sentence is spoken longer than its weight share predicts; the pause shows where it ends
    x = speechlike((True, 2.6), (False, 0.45), (True, 1.2))
    words = time_beat(x, SR, [tokens(a, speak(a)), tokens(b, speak(b))])
    assert [w["w"] for w in words] == (a + " " + b).split()
    last_of_first, second = words[len(a.split()) - 1], words[len(a.split())]
    assert abs(last_of_first["end"] - 2.6) < 0.03       # the first sentence ends where the pause starts
    assert abs(second["start"] - 3.05) < 0.03           # the second starts where the pause ends
    assert abs(words[-1]["end"] - len(x) / SR) < 1e-3
    assert all(p["end"] <= q["start"] + 1e-6 for p, q in zip(words, words[1:]))


def test_beat_without_clear_pause_is_one_span():
    a, b = "Bir iki üç.", "Dört beş altı."
    x = speechlike((True, 3.0))
    words = time_beat(x, SR, [tokens(a, speak(a)), tokens(b, speak(b))])
    assert words[0]["start"] == 0 and abs(words[-1]["end"] - 3.0) < 1e-3


def test_normalize_levels_speech_and_limits_peaks():
    quiet = speechlike((True, 1.0)) * 0.1
    loud = speechlike((True, 1.0)) * 3
    for x in (quiet, loud):
        y = A.normalize(x, -18)
        assert abs(20 * np.log10(A.speech_rms(y)) + 18) < 1.5
        assert np.max(np.abs(y)) <= A.db(-1.0) + 1e-6
