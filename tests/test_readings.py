"""Spoken-form tests for the Turkish reading rules (ported from newsTTS_Sol/tests/test_readings.py)."""
import unittest

from animate_studio.tts.turkish import readings as tr_readings
from animate_studio.tts.turkish.normalize import normalize_for_tts as say


class SharedRules(unittest.TestCase):
    def check(self, cases):
        for source, spoken in cases:
            with self.subTest(source=source):
                self.assertEqual(say(source), spoken)

    def test_existing_behaviour_kept(self):
        self.check([
            ("Cumhuriyet’in 1920’de kurulan TKP’nin %40’ı.",
             "Cumhuriyetin bin dokuz yüz yirmide kurulan Te Ka Penin yüzde kırkı."),
            ("XX. yüzyıl, 3. kez, Dr. Ahmet vb. kişiler.",
             "Yirminci yüzyıl, üçüncü kez, Doktor Ahmet ve benzeri kişiler."),
            ("2,5’i", "iki virgül beşi"),
        ])

    def test_space_before_punctuation_keeps_the_mark(self):
        # Regression: a literal \x01 replaced the mark instead of keeping it.
        out = say("Bu iş , böyle .")
        self.assertEqual(out, "Bu iş, böyle.")
        self.assertNotIn("\x01", out)

    def test_dash_leaves_no_orphan_comma(self):
        self.check([
            ("“Halk” dedi \u2014 ama gitti.", '"Halk" dedi, ama gitti.'),
            ("\u2014 Ama neden?", "Ama neden?"),
            ("Bitti \u2014.", "Bitti."),
        ])

    def test_times(self):
        self.check([
            ("Saat 14.30’da başladı.", "Saat on dört otuzda başladı."),
            ("Toplantı 09.00’da.", "Toplantı dokuzda."),
            ("9:05’te çıktı.", "dokuz sıfır beşte çıktı."),
        ])

    def test_time_does_not_eat_thousands(self):
        self.check([("12.000 kişi", "on iki bin kişi")])

    def test_ranges(self):
        self.check([
            ("2019-2023 arasında", "2019 ila 2023 arasında"),
            ("10\u201315 Ekim", "10 ila 15 Ekim"),
        ])

    def test_not_ranges(self):
        self.check([
            ("Maç 3-0 bitti.", "Maç 3-0 bitti."),
            ("COVID-19 salgını", "COVID-19 salgını"),
            ("0212-555", "0212-555"),
        ])

    def test_grouped_and_decimal_numbers(self):
        self.check([
            ("1.250.000 kişi", "bir milyon iki yüz elli bin kişi"),
            ("2,5 milyar", "iki buçuk milyar"),
            ("0,5 puan", "sıfır virgül beş puan"),
            ("3,75 oranında", "üç virgül yetmiş beş oranında"),
        ])

    def test_money(self):
        self.check([
            ("1.250.000 TL ödendi.", "bir milyon iki yüz elli bin lira ödendi."),
            ("2,5 milyar $ borç", "iki buçuk milyar dolar borç"),
            ("$5 ve €300", "5 dolar ve 300 avro"),
            ("10 milyon € harcandı", "10 milyon avro harcandı"),
            ("500 TL’lik zam", "500 liralık zam"),
            ("1.000 TL’ye varan", "bin liraya varan"),
            ("milyon TL’nin", "milyon liranın"),
            ("TL’nin değeri", "Te Lenin değeri"),
        ])

    def test_fractions(self):
        self.check([
            ("3/4 oranı", "dörtte üç oranı"),
            ("1/2 asırlık", "yarım asırlık"),
            ("1/2’si", "yarısı"),
            ("3/4’ü", "dörtte üçü"),
            ("2/5 kadarı", "beşte iki kadarı"),
            ("2/5’i", "beşte ikisi"),
            ("2/5’e", "beşte ikiye"),
            ("24/7 açık", "24/7 açık"),
            ("15/7 gecesi", "15/7 gecesi"),
        ])

    def test_reference_marks(self):
        self.check([
            ("Bkz. s. 45", "Bakınız sayfa 45"),
            ("M.Ö. 500’de", "Milattan önce beş yüzde"),
            ("No. 5", "numara 5"),
            ("Örn. bu.", "Örneğin bu."),
        ])

    def test_links_and_handles(self):
        self.check([
            ("https://haber.sol.org.tr/yazarlar/x adresinde.",
             "haber nokta sol nokta org nokta tr adresinde."),
            ("Bkz. www.sol.org.tr.", "Bakınız sol nokta org nokta tr."),
            ("@solhaber ve #grev", "solhaber ve grev"),
            ("Ali & Veli", "Ali ve Veli"),
        ])

    def test_locative(self):
        for word, expected in [("dört", "dörtte"), ("altı", "altıda"),
                               ("on", "onda"), ("üç", "üçte"), ("yüz", "yüzde")]:
            self.assertEqual(tr_readings.locative(word), expected)

    def test_engine_table_override(self):
        table = {**tr_readings.SPELLED, 'TKP': None, 'CHP': 'Cehape'}
        self.assertEqual(say("TKP ve CHP", spelled=table), "TKP ve Cehape")


class SurveyNames(unittest.TestCase):
    def test_oecd_is_spelled_and_pisa_is_a_word(self):
        unknown = set()
        out = tr_readings.expand_initialisms("OECD ve PISA verileri", unknown=unknown)
        self.assertIn("O E Ce De", out)
        self.assertIn("PISA", out)
        self.assertEqual(unknown, set())

    def test_party_and_university_initialisms(self):
        unknown = set()
        out = tr_readings.expand_initialisms("ÇKP ve İTÜ", unknown=unknown)
        self.assertIn("Çe Ka Pe", out)
        self.assertIn("İ Te Ü", out)
        self.assertEqual(unknown, set())
