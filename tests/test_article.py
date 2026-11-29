from animate_studio.article import clean, is_heading, parse, split_sentences

RAW = """Bir başlık

Birinci bölüm
17. yüzyılda kentte büyük bir liman vardı. Gemiler 1595'te yola çıktı.

1
Fotoğraf altı yazısı.

İkinci bölüm
Dr. Ahmet geldi. Sonra gitti.

Bizi takip edin.
Bu satır okunmamalı.
"""


def test_clean_drops_photo_captions_and_promo():
    lines = clean(RAW)
    assert "Fotoğraf altı yazısı." not in lines
    assert "Bu satır okunmamalı." not in lines
    assert "1" not in lines


def test_title_and_sections():
    doc = parse(RAW)
    assert doc["title"] == "Bir başlık"
    assert [s["section"] for s in doc["sentences"]] == ["Birinci bölüm"] * 2 + ["İkinci bölüm"] * 2


def test_ordinals_and_abbreviations_do_not_split():
    assert split_sentences("17. yüzyılda kent büyüdü. Sonra küçüldü.") == ["17. yüzyılda kent büyüdü.", "Sonra küçüldü."]
    assert split_sentences("Dr. Ahmet geldi. Sonra gitti.") == ["Dr. Ahmet geldi.", "Sonra gitti."]


def test_is_heading():
    assert is_heading("Devlet gibi şirket")
    assert is_heading("'Paramı geri istiyorum'")
    assert not is_heading("Bu sorular önemli.")
