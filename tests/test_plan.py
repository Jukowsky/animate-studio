from yazivideo.metin import coz
from yazivideo.plan import kural
from yazivideo.plan.sema import dogrula
from yazivideo.sahne.sablonlar import SABLONLAR, katalog

YAZI = """Başlık

Bölüm bir
Hollanda küçük bir ülkeydi. Amsterdam'dan gemiler çıktı. Sermaye 6,4 milyon florin oldu.
Tüccar ile esnaf kavga etti. 1602'de ve 1610'da yasalar çıktı.
"""


def test_kural_plani_tum_cumleleri_kapsar():
    b = coz(YAZI)
    p = dogrula(kural.planla(b), b, yedek=kural.sec)
    kapsanan = [c for v in p["vuruslar"] for c in v["cumleler"]]
    assert kapsanan == list(range(len(b["cumleler"])))
    assert all(v["sablon"] in SABLONLAR for v in p["vuruslar"])


def test_kural_secimleri():
    assert kural.sec("Sermaye 6,4 milyon florin oldu.")[0] == "sayi"
    assert kural.sec("Hollanda küçük bir ülkeydi.")[0] == "harita"
    assert kural.sec("1602'de ve 1610'da yasalar çıktı.")[0] == "zaman"
    assert kural.sec("Tüccar ile esnaf kavga etti.")[0] == "iki_figur"


def test_dogrula_onarir():
    b = coz(YAZI)
    bozuk = {"vuruslar": [{"cumleler": [], "sablon": "baslik", "params": {}, "sure": 2},
                          {"cumleler": [1, 1, 99], "sablon": "yok_boyle", "params": {}}]}
    p = dogrula(bozuk, b, yedek=kural.sec)
    assert p["vuruslar"][0]["sablon"] == "baslik"
    assert sorted(c for v in p["vuruslar"] for c in v["cumleler"]) == list(range(len(b["cumleler"])))
    assert [v["id"] for v in p["vuruslar"]] == list(range(len(p["vuruslar"])))


def test_katalog_her_sablonu_belgeler():
    k = katalog()
    for ad, f in SABLONLAR.items():
        assert f"### {ad}" in k and "params" in (f.__doc__ or "")
