"""
LLM planlayıcı: yazıyı ve şablon kataloğunu Claude'a verir, vuruş planını JSON olarak alır.
ANTHROPIC_API_KEY ortam değişkeni gerekir. Hata olursa kural tabanlı plana düşülür.
"""
import json
import os
import re

from yazivideo.sahne.sablonlar import katalog

SISTEM = """Sen bir açıklayıcı video yönetmenisin. Sana numaralı cümlelerden oluşan bir yazı ve kullanabileceğin
sahne şablonlarının kataloğu verilecek. Görevin, yazıyı ekranda görsel fikirlere bölen bir plan çıkarmak.

Kurallar:
- Her cümle tam olarak bir vuruşa ait olmalı, sıra korunmalı. Bir vuruş 1-3 cümle içerir ve tek bir görsel fikir taşır.
- Görsel, cümlenin söylediğini somutlaştırmalı: kişi geçiyorsa figür, yer geçiyorsa harita, sayı geçiyorsa sayı,
  tarihi bir eser, yer ya da kişi geçiyorsa gerçek görsel (gorsel şablonu, İngilizce arama ifadesiyle).
- Çeşitlilik: aynı şablonu art arda üçten fazla kullanma. Gerçek görselleri yerinde ama ölçülü kullan (her 4-6 vuruşta bir).
- Bölüm başlıklarını ve çarpıcı kavramları "etiket" alanında BÜYÜK HARFLE kısa (en fazla 4 kelime) yaz.
- Figürlere anlamlı "ad" etiketleri ver (kişi adı ya da rol: "KUZEYLİ İŞÇİ", "HİSSEDAR").
- Ekrandaki metinler (tabela, etiket, liste maddeleri) kısa olmalı; anlatıyı ses taşır.
- "zemin": "yesil" ya da "toprak"; bölüm değiştikçe değiştir.
- Başta, yazının başlığıyla sessiz bir açılış vuruşu ekle: {"cumleler": [], "sablon": "baslik", "params": {...}, "sure": 2.5}
- Harita ülke adları Natural Earth İngilizce adlarıdır; şehir noktalarına doğru enlem/boylam ver.
- YALNIZCA JSON döndür: {"vuruslar": [{"cumleler": [...], "sablon": "...", "params": {...}, "etiket": "...", "zemin": "..."}]}"""


def planla(belge, ayar):
    import anthropic
    istemci = anthropic.Anthropic()
    cumleler = "\n".join(f"[{c['id']}] ({c['bolum'] or '-'}) {c['metin']}" for c in belge["cumleler"])
    mesaj = (f"BAŞLIK: {belge.get('baslik') or '-'}\n\nŞABLON KATALOĞU:\n{katalog()}\n\n"
             f"CÜMLELER (köşeli parantezde numara, parantezde bölüm):\n{cumleler}")
    yanit = istemci.messages.create(model=ayar.get("model", "claude-sonnet-5-5"), max_tokens=16000,
                                    system=SISTEM, messages=[{"role": "user", "content": mesaj}])
    metin = "".join(b.text for b in yanit.content if getattr(b, "type", "") == "text")
    metin = re.sub(r"^```(?:json)?|```$", "", metin.strip(), flags=re.M).strip()
    plan = json.loads(metin[metin.find("{"): metin.rfind("}") + 1])
    plan["baslik"] = belge.get("baslik")
    return plan


def kullanilabilir():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
        return True
    except ImportError:
        return False
