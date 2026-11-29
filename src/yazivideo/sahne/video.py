"""
Planı ve zamanlamayı okuyup videoyu oluşturan Manim sahnesi.

Her vuruşta:
  1. vuruşun ses dosyası eklenir, hedef süre = ses süresi,
  2. önceki vuruşun nesneleri kalkar, zemin rengi gerekirse değişir,
  3. şablon çalışır (animasyonlar kalan süreye sığacak şekilde kısaltılır),
  4. etiket bandı varsa basılır,
  5. kalan süre beklenir.
Altyazı, kelime zamanlarına göre her karede kendini günceller; bu yüzden görüntü ve ses kayamaz.
"""
import bisect
import shutil
import traceback

import numpy as np
from manim import (DOWN, UP, Circle, FadeIn, FadeOut, Group, Rectangle, RoundedRectangle, Scene, VGroup,
                   config, tempconfig)

from yazivideo.sahne import sablonlar as SB
from yazivideo.sahne import tema as T
from yazivideo.sahne.efektler import efekt_yolu, muzik_yolu


class YaziVideosu(Scene):
    veri = None   # render() doldurur: plan, zaman, gorseller, ayar, kaynaklar

    # ---------- zaman yönetimi ----------
    def gecen(self):
        return self.renderer.time - self._t0

    def kalan(self):
        return self._hedef - self.gecen()

    def oynat(self, *anims, rt=0.6):
        k = self.kalan() - 0.08
        rt = max(0.06, min(rt, k * 0.7)) if k > 0.15 else 0.06
        self.play(*anims, run_time=rt)

    def bekle(self, t):
        t = min(t, self.kalan() - 0.1)
        if t > 0.04:
            self.wait(t)

    def efekt(self, ad, gain=-8):
        if self.ayar.get("efektler", True):
            self.add_sound(efekt_yolu(ad), gain=gain)

    # ---------- altyazı ----------
    def _altyazi_mob(self, grup, aktif):
        kel = VGroup(*[T.yazi(k["k"], 22 * self.Y.yazi_olcek, T.ALTIN if (i == aktif and self.vurgulu) else "#ffffff",
                              kalin=True) for i, k in enumerate(grup)])
        kel.arrange(np.array([1.0, 0, 0]), buff=0.09)
        for k in kel:   # taban çizgisini hizala
            k.align_to(kel[0], DOWN)
        if kel.width > self.Y.W * 0.86:
            kel.scale_to_fit_width(self.Y.W * 0.86)
        kutu = RoundedRectangle(width=kel.width + 0.26, height=kel.height + 0.2, corner_radius=0.14,
                                fill_color=T.ALTYAZI_KUTU, fill_opacity=0.88, stroke_width=0)
        return VGroup(kutu, kel.move_to(kutu)).move_to([0, self.Y.ay, 0])

    def _altyazi_guncelle(self, m):
        t = self.renderer.time
        i = bisect.bisect_right(self._ab, t) - 1
        if i < 0 or t > self._as[i] + 0.5:
            anahtar = None
        else:
            g = self._ag[i]
            aktif = max(0, bisect.bisect_right([k["bas"] for k in g], t - self._ao[i]) - 1)
            anahtar = (i, aktif)
        if anahtar == m.anahtar:
            return
        m.anahtar = anahtar
        if anahtar is None:
            m.become(VGroup())
        else:
            m.become(self._altyazi_mob(self._ag[anahtar[0]], anahtar[1]))

    def _altyazi_kaydet(self, z, t0):
        for g in z.get("gruplar", []):
            self._ab.append(t0 + g[0]["bas"])
            self._as.append(t0 + g[-1]["son"])
            self._ag.append(g)
            self._ao.append(t0)

    # ---------- sahne ----------
    def construct(self):
        v = self.veri
        self.plan, self.zaman, self.ayar = v["plan"], v["zaman"]["vuruslar"], v["ayar"]
        self.Y = T.Yerlesim(config.frame_width, config.frame_height)
        self.vurgulu = self.ayar.get("altyazi_vurgu", True)
        self.guncelleyiciler = []
        self._ab, self._as, self._ag, self._ao = [], [], [], []
        self.camera.background_color = T.ARKA

        daire = Circle(radius=self.Y.dr, fill_color=T.DAIRE, fill_opacity=1, stroke_width=0).move_to(self.Y.dm)
        zemin_y = self.Y.zy + self.Y.H / 2
        self.zemin_ust = Rectangle(width=self.Y.W + 0.4, height=0.5, fill_opacity=1, stroke_width=0)
        self.zemin_alt = Rectangle(width=self.Y.W + 0.4, height=zemin_y, fill_opacity=1, stroke_width=0)
        self.zemin_alt.move_to([0, -self.Y.H / 2 + zemin_y / 2, 0])
        self.zemin_ust.move_to([0, self.Y.zy - 0.25, 0])
        self._zemin_renk("yesil")
        self.add(daire, self.zemin_alt, self.zemin_ust)
        alt = VGroup()
        alt.anahtar = None
        alt.add_updater(self._altyazi_guncelle)
        self.add_foreground_mobject(alt)

        toplam = sum(self.zaman[str(x["id"])]["sure"] for x in self.plan["vuruslar"]) + 5
        if self.ayar.get("muzik", True):
            self.add_sound(muzik_yolu(toplam), gain=-22)

        onceki = None
        for vurus in self.plan["vuruslar"]:
            z = self.zaman[str(vurus["id"])]
            self._t0, self._hedef = self.renderer.time, z["sure"]
            if z.get("ses"):
                self.add_sound(z["ses"])
            self._altyazi_kaydet(z, self._t0)
            gecis = []
            if onceki is not None:
                for m in self.guncelleyiciler:
                    m.clear_updaters()
                self.guncelleyiciler = []
                gecis.append(FadeOut(onceki))
            if vurus.get("zemin") and vurus["zemin"] != self._zemin:
                gecis += self._zemin_renk(vurus["zemin"], anim=True)
            if gecis:
                self.oynat(*gecis, rt=0.3)
            params = dict(vurus.get("params") or {})
            params["_gorsel"] = v["gorseller"].get(str(vurus["id"]))
            fonk = SB.SABLONLAR.get(vurus.get("sablon"), SB.SABLONLAR["nesne"])
            try:
                grup = fonk(self, params)
            except Exception:
                print(f"  vuruş {vurus['id']} ({vurus.get('sablon')}) çizilemedi, sade başlıkla geçiliyor")
                traceback.print_exc()
                grup = SB.SABLONLAR["baslik"](self, {"metin": params.get("metin", "")})
            if vurus.get("etiket"):
                b = SB.etiket_bandi(self, vurus["etiket"])
                self.efekt("damga", -6)
                self.oynat(FadeIn(b, scale=1.4), rt=0.25)
                grup.add(b)
            self.bekle(self.kalan())
            onceki = grup

        # kapanış: kaynaklar
        for m in self.guncelleyiciler:
            m.clear_updaters()
        self._t0, self._hedef = self.renderer.time, 5.0
        satirlar = [T.yazi("KAYNAKLAR", 18 * self.Y.yazi_olcek, T.MUREKKEP, kalin=True)]
        for k in v.get("kaynaklar", [])[:10]:
            satirlar.append(T.yazi(k, 10 * self.Y.yazi_olcek, "#5a5048"))
        kap = VGroup(*satirlar).arrange(DOWN, buff=0.12)
        if kap.width > self.Y.W * 0.85:
            kap.scale_to_fit_width(self.Y.W * 0.85)
        kap.move_to(self.Y.dm)
        self.oynat(*( [FadeOut(onceki)] if onceki is not None else []), rt=0.4)
        self.oynat(FadeIn(kap, lag_ratio=0.1), rt=0.8)
        self.bekle(self.kalan())

    def _zemin_renk(self, ad, anim=False):
        self._zemin = ad
        ust, alt = T.ZEMIN.get(ad, T.ZEMIN["yesil"])
        if anim:
            return [self.zemin_ust.animate.set_fill(ust), self.zemin_alt.animate.set_fill(alt)]
        self.zemin_ust.set_fill(ust)
        self.zemin_alt.set_fill(alt)
        return []


def render(veri, bicim, kalite, calisma, cikis):
    from yazivideo.ayarlar import FORMATLAR, KALITE
    f = FORMATLAR[bicim]
    oran, fps = KALITE[kalite]
    pw, ph = int(f["piksel"][0] * oran) // 2 * 2, int(f["piksel"][1] * oran) // 2 * 2
    ayarlar = {"pixel_width": pw, "pixel_height": ph, "frame_width": f["kare"][0], "frame_height": f["kare"][1],
               "frame_rate": fps, "media_dir": calisma + "/media", "output_file": "video",
               "disable_caching": True, "verbosity": "WARNING", "progress_bar": "none"}
    with tempconfig(ayarlar):
        YaziVideosu.veri = veri
        sahne = YaziVideosu()
        sahne.render()
        yol = sahne.renderer.file_writer.movie_file_path
    shutil.copy(str(yol), cikis)
    return cikis
