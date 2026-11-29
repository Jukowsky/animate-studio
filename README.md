# yazivideo

Bir yazıdan, seslendirmesi görüntüyle senkron açıklayıcı video üretir. Girdi yalnızca yazının düz metni.

Videoda: düz illüstrasyon tarzı figürler (isim etiketli), haritalar, gerçek fotoğraf ve tablolar (serbest
lisanslı arşivlerden otomatik, yavaş yakınlaşmayla), sayı ve zaman çizgisi vurguları, kırmızı etiket bantları
ve kelime kelime altyazı. Dikey (Shorts, Reels), yatay (YouTube) ve kare format.

## Kurulum

```
pip install -e ".[hepsi]"
```
Linux'ta önce: `sudo apt install libpango1.0-dev libcairo2-dev pkg-config`. LaTeX gerekmez.
Hepsi ücretsiz; Claude ile planlama isteğe bağlıdır ve kendi API anahtarınla çalışır.

## Kullanım

```
yazivideo olustur yazim.txt
```
Sonuç `cikti/` klasöründe. Yazıyı bir haber sitesinden kopyaladıysan fotoğraf altı yazıları ve
"takip edin" gibi tanıtım satırları otomatik atlanır. Kısa ve noktalamasız satırlar bölüm başlığı sayılır.

Sahne planı iki yoldan biriyle çıkar:
- `ANTHROPIC_API_KEY` tanımlıysa Claude yazıyı okuyup her cümle grubu için en uygun görseli seçer.
- Değilse kural tabanlı planlayıcı yer, tarih, para, kişi ve nesne sözcüklerine bakarak seçer.

Plan `calisma/<ad>/plan.json` dosyasına yazılır. Beğenmediğin bir sahneyi orada değiştirip
`yazivideo render <ad>` ile yeniden üretebilirsin. Kullanılabilecek sahneler: `yazivideo katalog`.

## Seslendirme

`config.yaml` içinde `tts.motor`:
- `piper`: varsayılan, çevrimdışı, açık kaynak. Türkçe ses modeli ilk çalıştırmada iner.
- `edge`: daha doğal, internet ister (`pip install edge-tts`), Microsoft'un resmi bir API'si değildir.
- `espeak`: robotik, yalnızca deneme için.

Kelime zamanları varsayılan olarak hece sayısından tahmin edilir; `tts.hizalama: whisper` ile
(faster-whisper) gerçek zamanlar sesten çıkarılır.

## Haklar

Görseller yalnızca kamu malı ya da serbest lisanslı (CC0, CC BY, CC BY-SA) dosyalardan seçilir; atıflar
videonun kapanış kartına ve `calisma/<ad>/kaynaklar.txt` dosyasına yazılır. Başkasına ait bir yazıyı
seslendirip yayınlamadan önce yazardan ya da yayın kuruluşundan izin al.
