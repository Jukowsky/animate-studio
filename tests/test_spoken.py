"""Written words versus what the voice says."""
from animate_studio.tts.spoken import key, speak, tokens


def test_speak_applies_the_reading_rules():
    assert speak("Cumhuriyet’in 1920’de kurulan TKP’nin %40’ı.") == \
        "Cumhuriyetin bin dokuz yüz yirmide kurulan Te Ka Penin yüzde kırkı."


def test_unknown_initialisms_are_reported():
    unknown = set()
    speak("QXZ bugün açıklama yaptı.", unknown)
    assert unknown == {"QXZ"}


def test_key_folds_case_apostrophes_and_punctuation():
    assert key("Cumhuriyet’in,") == key("cumhuriyetin") == "cumhuriyetin"
    assert key("İSTANBUL") == "istanbul"


def test_number_maps_to_its_spoken_words():
    written = "Şirket 1602’de kuruldu."
    toks = tokens(written, speak(written))
    assert [t.word for t in toks] == ["Şirket", "1602’de", "kuruldu."]
    assert toks[1].spoken == (1, 5)                    # "bin altı yüz ikide"
    assert toks[1].weight > toks[0].weight             # 7 syllables against 2


def test_initialism_maps_to_its_spelled_form():
    written = "TKP’nin üyeleri geldi."
    toks = tokens(written, speak(written))
    assert toks[0].spoken == (0, 3)                    # "Te Ka Penin"
    assert [t.word for t in toks] == written.split()


def test_silent_token_has_no_spoken_range():
    written = "Halk dedi \N{EM DASH} ama gitti."
    toks = tokens(written, speak(written))
    dash = toks[2]
    assert dash.spoken == () and dash.weight == 0
    assert [t.word for t in toks] == written.split()


def test_weights_include_punctuation_pauses():
    toks = tokens("Bir, iki.", speak("Bir, iki."))
    assert toks[0].weight == 1 + 1.0 and toks[1].weight == 2 + 1.4
