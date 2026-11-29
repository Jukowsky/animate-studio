# CLAUDE.md

Bu dosya, Claude Code'un bu projede nasıl çalışacağını anlatır.

## Ne yapar

`yazivideo`, girdi olarak yalnızca bir yazı (düz metin) alır ve seslendirmeli bir açıklayıcı video üretir:
düz illüstrasyon tarzı figürler, gerçek fotoğraf ve tablolar, haritalar, kelime kelime altyazı.
Seslendirme cümle cümle üretilir ve her görsel vuruş kendi cümlelerinin ses süresi kadar sürer;
görüntü ile ses bu yüzden kaymaz.

## Akış

```
yazi.txt
  -> metin.py           temizle (foto altı, tanıtım satırları), başlık/bölüm/cümle ayır   -> calisma/<ad>/metin.json
  -> plan/              vuruş planı: Claude (llm.py) ya da kural tabanlı (kural.py),
                        sema.py ile doğrulanır ve onarılır                                -> calisma/<ad>/plan.json
  -> tts/seslendir.py   cümle başına ses, sessizlik kırpma, kelime zamanları,
                        vuruş başına birleşik ses                                          -> calisma/<ad>/zaman.json
  -> gorsel/            Wikimedia Commons'tan serbest lisanslı görsel, işleme, atıf        -> calisma/<ad>/gorseller/
  -> sahne/video.py     Manim sahnesi: vuruşları şablonlarla çizer, altyazıyı sürer        -> cikti/<ad>_<format>_<kalite>.mp4
```

`plan.json` elle düzenlenebilir; `yazivideo render <ad>` düzenlenmiş planla yeniden üretir.

## Komutlar

```
pip install -e ".[hepsi]"                       # kurulum (Linux: önce libpango1.0-dev libcairo2-dev pkg-config)
make test                                       # birim testleri (render gerektirmez)
yazivideo olustur yazi.txt                      # tek adımda video
yazivideo olustur yazi.txt --format yatay --kalite dusuk --tts espeak
yazivideo planla yazi.txt                       # sadece plan
yazivideo render <ad>                           # mevcut planla yeniden render
yazivideo katalog                               # şablon kataloğu (LLM'e verilen metin)
make ornek                                      # örnek yazı + elle yazılmış örnek plan
```

## Klasörler

```
src/yazivideo/
  metin.py              yazı ayrıştırma
  plan/sema.py          plan biçimi, doğrulama ve onarım
  plan/kural.py         çevrimdışı planlayıcı (anahtar sözcükler: yer, tarih, para, rol, nesne)
  plan/llm.py           Claude planlayıcı (ANTHROPIC_API_KEY)
  tts/motorlar.py       piper | edge | espeak
  tts/hizalama.py       kelime zamanları (hece tahmini ya da faster-whisper), altyazı öbekleri
  tts/seslendir.py      cümle ve vuruş sesleri, zaman.json
  gorsel/kaynak.py      Wikimedia Commons arama, lisans süzgeci, önbellek
  gorsel/isle.py        kırpma, daire maskesi, sıcak ton, rembg ile kesit, yer tutucu
  sahne/tema.py         renkler, yazı, Yerlesim (dikey/yatay/kare konumları)
  sahne/figurler.py     figür üreteci (roller, saç, şapka, gözlük, kollar ve pozlar)
  sahne/ikonlar.py      nesne ikonları (IKONLAR sözlüğü)
  sahne/harita.py       Natural Earth haritası, daireye kırpma
  sahne/sablonlar.py    sahne şablonları (SABLONLAR); docstring'ler LLM kataloğudur
  sahne/efektler.py     kodla üretilen ses efektleri ve fon müziği
  sahne/video.py        YaziVideosu sahnesi ve render()
ornekler/               örnek yazı ve örnek plan
calisma/, cikti/, onbellek/   üretilen dosyalar (git'e girmez)
```

## Kurallar

1. **Zamanlama sesten gelir.** Bir şablon kendi süresini belirlemez. Animasyonları `s.oynat(..., rt=...)` ile
   oynat; `oynat` kalan süreye göre kısaltır. Bekleme için `s.bekle(t)`, kalan süre için `s.kalan()`.
   Doğrudan `self.play` ya da `self.wait` kullanma.
2. **Yeni şablon** `@sablon("ad")` ile kaydedilir, `f(s, p)` imzalıdır, oluşturduğu her şeyi bir `Group`
   olarak döndürür. Docstring'de amaç ve `params:` zorunlu; LLM yalnızca docstring'i görür. Kural tabanlı
   planlayıcıda da (`kural.sec`) uygun yerde seçilmesini sağla. Testler katalogun eksiksiz olduğunu kontrol eder.
3. **Güncelleyici (updater) ekleyen şablon**, nesneyi `s.guncelleyiciler` listesine ekler; sahne bir sonraki
   vuruşta temizler (bkz. gorsel şablonundaki yakınlaşma).
4. **Konumlar `s.Y` üzerinden.** Sabit koordinat yazma; `s.Y.dm` (daire merkezi), `s.Y.dr` (yarıçap), `s.Y.zy`
   (zemin), `s.Y.ay` (altyazı), `s.Y.ey` (etiket bandı), `s.Y.W`, `s.Y.H`, `s.Y.olcek`, `s.Y.yazi_olcek`.
   Her şablon dikey, yatay ve kare formatta çalışmalı.
5. **Renkler ve yazı `tema.py`'den.** `yazi()` fonksiyonunu kullan, Text'i doğrudan çağırma.
6. **Görseller yalnızca serbest lisanslı.** `gorsel/kaynak.py` kamu malı, CC0, CC BY ve CC BY-SA dışını reddeder;
   NC ve ND kabul edilmez. Atıf `kaynaklar` listesine ve videonun kapanış kartına girer. Bu süzgeci gevşetme.
7. **Yazının metni koda girmez.** Testlerde ve örneklerde özgün, kısa metinler kullan.
8. **Uzun çizgi ve orta çizgi kullanılmaz** (U+2014, U+2013): ekrandaki yazılarda, belgelerde, yorumlarda.
9. **Doğrulama.** Şablon ya da sahne değişikliğinden sonra: `make test`, ardından
   `yazivideo olustur ornekler/ornek_yazi.txt --plan ornekler/ornek_plan.json --kalite dusuk --tts espeak`
   ve çıktıdan kare alıp bak (taşan yazı, daire dışına çıkan öğe, üst üste binme, boş kare).
   Hem `--format dikey` hem `--format yatay` dene.

## Yapılabilecek iyileştirmeler

- Figürlere yeni roller ve pozlar, ikon kütüphanesini genişletmek
- Vuruşlar arası geçişte nesne dönüşümleri (şu an solarak geçiş)
- Rijksmuseum gibi API anahtarı isteyen ek görsel kaynakları
- Piper'ın hizalama çıktısı ya da whisper ile kelime zamanlarını varsayılan yapmak
