from animate_studio.tts.alignment import chunks, estimate, syllables


def test_syllables():
    assert syllables("Amsterdam'da") == 4
    assert syllables("1602") >= 4


def test_estimate_fills_duration_and_increases():
    times = estimate("Bir sefer iki yıl sürüyordu, gemiler dönmüyordu.".split(), 4.0)
    assert abs(times[-1]["end"] - 4.0) < 1e-6
    assert all(a["end"] <= b["start"] + 1e-9 for a, b in zip(times, times[1:]))


def test_chunks_split_on_punctuation_and_length():
    times = estimate("Bu düzeni koruyan, güneyliye kızdıkça patronunu sorgulamıyor.".split(), 3.0)
    parts = chunks(times, 3, 20)
    assert parts[0][-1]["w"] == "koruyan,"
    assert all(len(p) <= 3 for p in parts)
