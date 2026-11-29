"""Görseli sahneye hazırlar: kare kırpma, daire maskesi, sıcak ton, isteğe bağlı arka plan silme."""
import os
import textwrap

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from yazivideo.sahne.tema import DAIRE


def _yazi_tipi(boy):
    for ad in ("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(ad, boy)
        except OSError:
            continue
    return ImageFont.load_default()


def yer_tutucu(arama, yol, boy=1200):
    im = Image.new("RGB", (boy, boy), "#d6c6a6")
    d = ImageDraw.Draw(im)
    for i in range(0, boy, 40):
        d.line([(i, 0), (0, i)], fill="#cdbb98", width=3)
        d.line([(boy, i), (i, boy)], fill="#cdbb98", width=3)
    d.rectangle([60, 60, boy - 60, boy - 60], outline="#8a7a5c", width=8)
    f = _yazi_tipi(52)
    metin = "GÖRSEL\n\n" + "\n".join(textwrap.wrap(arama, 22))
    d.multiline_text((boy / 2, boy / 2), metin, fill="#5a4a32", font=f, anchor="mm", align="center", spacing=14)
    im.save(yol)
    return yol


def hazirla(kaynak, cikis, cerceve="daire", kesit=False, ton=True, boy=1400):
    im = Image.open(kaynak).convert("RGB")
    im = ImageOps.exif_transpose(im)
    if kesit:
        try:
            from rembg import remove
            im = remove(im)
        except Exception as e:
            print(f"  arka plan silinemedi ({e.__class__.__name__}), tam görsel kullanılıyor")
    if ton and im.mode == "RGB":
        a = np.asarray(im).astype(np.float32)
        gri = a.mean(axis=2, keepdims=True)
        sicak = np.concatenate([gri * 1.07 + 12, gri * 0.98 + 6, gri * 0.82], axis=2)
        a = np.clip(a * 0.55 + sicak * 0.45, 0, 255).astype(np.uint8)
        im = Image.fromarray(a)
    if cerceve == "daire":
        k = min(im.size)
        sol, ust = (im.width - k) // 2, max(0, (im.height - k) // 3)
        im = im.crop((sol, ust, sol + k, ust + k)).resize((boy, boy), Image.LANCZOS).convert("RGBA")
        maske = Image.new("L", (boy * 2, boy * 2), 0)
        ImageDraw.Draw(maske).ellipse([0, 0, boy * 2, boy * 2], fill=255)
        maske = maske.resize((boy, boy), Image.LANCZOS)
        if im.mode == "RGBA":
            maske = Image.fromarray(np.minimum(np.asarray(maske), np.asarray(im.split()[3])))
        im.putalpha(maske)
    else:
        im.thumbnail((boy, boy))
        im = ImageOps.expand(im.convert("RGB"), border=max(8, boy // 70), fill="#f6f0e2").convert("RGBA")
    im.save(cikis)
    return cikis


def gorselleri_hazirla(plan, kok, ayar):
    """Plandaki gorsel vuruşları için dosyaları hazırlar. {vurus_id: {...}} ve kaynak listesi döndürür."""
    from yazivideo.gorsel.kaynak import bul
    hedef = os.path.join(kok, "gorseller")
    os.makedirs(hedef, exist_ok=True)
    sonuc, kaynaklar = {}, []
    for v in plan["vuruslar"]:
        if v.get("sablon") != "gorsel":
            continue
        p = v.get("params") or {}
        arama = p.get("arama") or p.get("aciklama") or "painting"
        b = bul(arama) if ayar.get("indir", True) else None
        ham = b["yol"] if b else yer_tutucu(arama, os.path.join(hedef, f"yt_{v['id']}.png"))
        cikis = os.path.join(hedef, f"v{v['id']:03d}.png")
        hazirla(ham, cikis, p.get("cerceve", "daire"), bool(p.get("kesit")), ayar.get("sicak_ton", True))
        bilgi = {"yol": cikis}
        if b:
            atif = f"{b['baslik']} | {b['yazar'] or 'bilinmiyor'} | {b['lisans']} | Wikimedia Commons"
            bilgi.update(b, yol=cikis, kisa_atif=f"{b['yazar'][:40] or 'Wikimedia Commons'}, {b['lisans']}")
            kaynaklar.append(atif)
        sonuc[str(v["id"])] = bilgi
    return sonuc, kaynaklar
