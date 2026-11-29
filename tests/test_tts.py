from yazivideo.tts.hizalama import gruplar, hece, tahmin


def test_hece():
    assert hece("Amsterdam'da") == 4
    assert hece("1602") >= 4


def test_tahmin_sureyi_doldurur_ve_artar():
    z = tahmin("Bir sefer iki yıl sürüyordu, gemiler dönmüyordu.".split(), 4.0)
    assert abs(z[-1]["son"] - 4.0) < 1e-6
    assert all(a["son"] <= b["bas"] + 1e-9 for a, b in zip(z, z[1:]))


def test_gruplar_noktalamada_ve_uzunlukta_boler():
    z = tahmin("Bu düzeni koruyan, güneyliye kızdıkça patronunu sorgulamıyor.".split(), 3.0)
    g = gruplar(z, 3, 20)
    assert g[0][-1]["k"] == "koruyan,"
    assert all(len(x) <= 3 for x in g)
