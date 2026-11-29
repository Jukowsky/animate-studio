from yazivideo.metin import baslik_mi, coz, cumlelere_bol, temizle

HAM = """Bir başlık

Birinci bölüm
17. yüzyılda kentte büyük bir liman vardı. Gemiler 1595'te yola çıktı.

1
Fotoğraf altı yazısı.

İkinci bölüm
Dr. Ahmet geldi. Sonra gitti.

Bizi takip edin.
Bu satır okunmamalı.
"""


def test_temizle_fotograf_alti_ve_tanitim():
    t = temizle(HAM)
    assert "Fotoğraf altı yazısı." not in t
    assert "Bu satır okunmamalı." not in t
    assert "1" not in t


def test_baslik_ve_bolumler():
    b = coz(HAM)
    assert b["baslik"] == "Bir başlık"
    assert [c["bolum"] for c in b["cumleler"]] == ["Birinci bölüm"] * 2 + ["İkinci bölüm"] * 2


def test_sira_sayisi_ve_kisaltmada_bolmez():
    assert cumlelere_bol("17. yüzyılda kent büyüdü. Sonra küçüldü.") == ["17. yüzyılda kent büyüdü.", "Sonra küçüldü."]
    assert cumlelere_bol("Dr. Ahmet geldi. Sonra gitti.") == ["Dr. Ahmet geldi.", "Sonra gitti."]


def test_baslik_mi():
    assert baslik_mi("Devlet gibi şirket")
    assert baslik_mi("'Paramı geri istiyorum'")
    assert not baslik_mi("Bu sorular önemli.")
