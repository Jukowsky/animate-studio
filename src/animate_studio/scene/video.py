"""
Manim scene that reads the plan and the timing and builds the video.

For every beat:
  1. the beat's audio is added; the target duration is the audio duration,
  2. the previous beat's objects leave and the ground colour changes if needed,
  3. the template runs (animations are shortened to fit the remaining time),
  4. the label band is stamped if there is one,
  5. the remaining time is waited out.
Subtitles update themselves on every frame from the word times, so picture and sound cannot drift.
"""
import bisect
import os
import shutil
import traceback

import numpy as np
from manim import DOWN, Circle, FadeIn, FadeOut, Rectangle, RoundedRectangle, Scene, VGroup, config, tempconfig

from animate_studio import ui_strings as UI
from animate_studio.scene import templates as TP
from animate_studio.scene import theme as T
from animate_studio.scene.sfx import music_bed, sfx_path


def credit_pages(sources, vertical, per_page=None):
    """Closing card lines: every credit wrapped to a legible width, split into pages. Never drops a credit."""
    width = 44 if vertical else 92
    per_page = per_page or (12 if vertical else 9)
    lines = []
    for src in sources:
        words, line = src.split(), ""
        for w in words:
            if line and len(line) + 1 + len(w) > width:
                lines.append(line)
                line = "   " + w          # indent the continuation of a credit
            else:
                line = f"{line} {w}" if line else w
        if line:
            lines.append(line)
    return [lines[i:i + per_page] for i in range(0, len(lines), per_page)] or [[]]


def closing_duration(pages):
    return max(5.0, 4.0 * pages)


class ArticleVideo(Scene):
    video_data = None   # filled by render(): plan, timing, images, look, sources

    # ---------- time budget ----------
    def elapsed(self):
        return self.renderer.time - self._t0

    def time_left(self):
        return self._target - self.elapsed()

    def timed_play(self, *anims, rt=0.6):
        k = self.time_left() - 0.08
        rt = max(0.06, min(rt, k * 0.7)) if k > 0.15 else 0.06
        self.play(*anims, run_time=rt)

    def timed_wait(self, t):
        t = min(t, self.time_left() - 0.1)
        if t > 0.04:
            self.wait(t)

    def sfx(self, name, gain=-8):
        if self.look.get("sfx", True):
            self.add_sound(sfx_path(name), gain=gain)

    # ---------- subtitles ----------
    def _subtitle_mob(self, chunk, active):
        words = VGroup(*[T.make_text(w["w"], 22 * self.L.text_scale,
                                     T.GOLD if (i == active and self.highlight_word) else "#ffffff", bold=True)
                         for i, w in enumerate(chunk)])
        words.arrange(np.array([1.0, 0, 0]), buff=0.09)
        for w in words:   # align the baseline
            w.align_to(words[0], DOWN)
        if words.width > self.L.W * 0.86:
            words.scale_to_fit_width(self.L.W * 0.86)
        box = RoundedRectangle(width=words.width + 0.26, height=words.height + 0.2, corner_radius=0.14,
                               fill_color=T.SUBTITLE_BOX, fill_opacity=0.88, stroke_width=0)
        return VGroup(box, words.move_to(box)).move_to([0, self.L.subtitle_y, 0])

    def _update_subtitle(self, m):
        t = self.renderer.time
        i = bisect.bisect_right(self._sub_start, t) - 1
        if i < 0 or t > self._sub_end[i] + 0.5:
            key = None
        else:
            chunk = self._sub_chunk[i]
            active = max(0, bisect.bisect_right([w["start"] for w in chunk], t - self._sub_offset[i]) - 1)
            key = (i, active)
        if key == m.sub_key:
            return
        m.sub_key = key
        if key is None:
            m.become(VGroup())
        else:
            m.become(self._subtitle_mob(self._sub_chunk[key[0]], key[1]))

    def _register_subtitles(self, beat_timing, t0):
        for chunk in beat_timing.get("chunks", []):
            self._sub_start.append(t0 + chunk[0]["start"])
            self._sub_end.append(t0 + chunk[-1]["end"])
            self._sub_chunk.append(chunk)
            self._sub_offset.append(t0)

    # ---------- scene ----------
    def construct(self):
        d = self.video_data
        self.plan, self.beat_timing, self.look = d["plan"], d["timing"]["beats"], d["look"]
        self.L = T.Layout(config.frame_width, config.frame_height)
        self.highlight_word = self.look.get("subtitle_highlight", True)
        self.beat_updaters = []
        self._sub_start, self._sub_end, self._sub_chunk, self._sub_offset = [], [], [], []
        self.camera.background_color = T.BACKGROUND

        circle = Circle(radius=self.L.circle_r, fill_color=T.CIRCLE, fill_opacity=1,
                        stroke_width=0).move_to(self.L.circle_center).set_z_index(-2)
        ground_h = self.L.ground_y + self.L.H / 2
        self.ground_top = Rectangle(width=self.L.W + 0.4, height=0.5, fill_opacity=1, stroke_width=0)
        self.ground_bottom = Rectangle(width=self.L.W + 0.4, height=ground_h, fill_opacity=1, stroke_width=0)
        self.ground_bottom.move_to([0, -self.L.H / 2 + ground_h / 2, 0])
        self.ground_top.move_to([0, self.L.ground_y - 0.25, 0])
        self._set_ground("green")
        self.add(circle, self.ground_bottom, self.ground_top)
        subtitle = VGroup()
        subtitle.sub_key = None
        subtitle.add_updater(self._update_subtitle)
        self.add_foreground_mobject(subtitle)

        if self.look.get("music_file"):
            self._add_music(d.get("work"))

        prev = None
        for beat in self.plan["beats"]:
            bt = self.beat_timing[str(beat["id"])]
            self._t0, self._target = self.renderer.time, bt["duration"]
            if bt.get("audio"):
                self.add_sound(bt["audio"])
            self._register_subtitles(bt, self._t0)
            transition = []
            if prev is not None:
                for m in self.beat_updaters:
                    m.clear_updaters()
                self.beat_updaters = []
                transition.append(FadeOut(prev))
            if beat.get("ground") and beat["ground"] != self._ground:
                transition += self._set_ground(beat["ground"], animate=True)
            if transition:
                self.timed_play(*transition, rt=0.3)
            params = dict(beat.get("params") or {})
            params["_image"] = d["images"].get(str(beat["id"]))
            draw = TP.TEMPLATES.get(beat.get("template"), TP.TEMPLATES["object"])
            try:
                group = draw(self, params)
            except Exception:
                print(f"  beat {beat['id']} ({beat.get('template')}) could not be drawn, showing a plain title")
                traceback.print_exc()
                group = TP.TEMPLATES["title"](self, {"text": params.get("text", "")})
            if beat.get("label"):
                band = TP.label_band(self, beat["label"])
                self.sfx("stamp", -6)
                self.timed_play(FadeIn(band, scale=1.4), rt=0.25)
                group.add(band)
            self.timed_wait(self.time_left())
            prev = group

        # closing card: every credit, over as many pages as needed
        for m in self.beat_updaters:
            m.clear_updaters()
        pages = credit_pages(d.get("sources", []), self.L.vertical)
        self._t0, self._target = self.renderer.time, closing_duration(len(pages))
        if prev is not None:
            self.timed_play(FadeOut(prev), rt=0.4)
        for i, lines in enumerate(pages):
            rows = [T.make_text(UI.SOURCES_HEADING, 18 * self.L.text_scale, T.INK, bold=True)]
            rows += [T.make_text(line, 10 * self.L.text_scale, "#5a5048") for line in lines]
            card = VGroup(*rows).arrange(DOWN, buff=0.12)
            if card.width > self.L.W * 0.88:
                card.scale_to_fit_width(self.L.W * 0.88)
            card.move_to(self.L.circle_center)
            self.timed_play(FadeIn(card, lag_ratio=0.1), rt=0.6)
            last = i == len(pages) - 1
            self.timed_wait(self.time_left() / (len(pages) - i) - (0 if last else 0.35))
            if not last:
                self.timed_play(FadeOut(card), rt=0.3)

    def _add_music(self, work):
        """Licensed music bed from the config, ducked under every stretch of narration."""
        t, speech = 0.0, []
        for b in self.plan["beats"]:
            bt = self.beat_timing[str(b["id"])]
            if bt.get("speech"):
                speech.append((t, t + bt["speech"]))
            t += bt["duration"]
        pages = credit_pages(self.video_data.get("sources", []), self.L.vertical)
        total = t + closing_duration(len(pages)) + 0.7          # closing card plus transitions
        out = os.path.join(work or ".", "music_bed.wav")
        self.add_sound(music_bed(self.look["music_file"], speech, total, out), gain=0)

    def _set_ground(self, name, animate=False):
        self._ground = name
        top, bottom = T.GROUND.get(name, T.GROUND["green"])
        if animate:
            return [self.ground_top.animate.set_fill(top), self.ground_bottom.animate.set_fill(bottom)]
        self.ground_top.set_fill(top)
        self.ground_bottom.set_fill(bottom)
        return []


def render(data, fmt, quality, work, out):
    from animate_studio.settings import FORMATS, QUALITY
    f = FORMATS[fmt]
    scale, fps = QUALITY[quality]
    pw, ph = int(f["pixels"][0] * scale) // 2 * 2, int(f["pixels"][1] * scale) // 2 * 2
    opts = {"pixel_width": pw, "pixel_height": ph, "frame_width": f["frame"][0], "frame_height": f["frame"][1],
            "frame_rate": fps, "media_dir": work + "/media", "output_file": "video",
            "disable_caching": True, "verbosity": "WARNING", "progress_bar": "none"}
    with tempconfig(opts):
        ArticleVideo.video_data = data
        scene = ArticleVideo()
        scene.render()
        path = scene.renderer.file_writer.movie_file_path
    shutil.copy(str(path), out)
    return out
