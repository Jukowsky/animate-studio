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
import logging
import os
import shutil

from manim import Circle, FadeIn, FadeOut, Rectangle, RoundedRectangle, Scene, VGroup, config, tempconfig

from animate_studio import ui_strings as UI
from animate_studio.scene import templates as TP
from animate_studio.scene import theme as T
from animate_studio.scene.sfx import mix_sounds, music_bed, sfx_path

log = logging.getLogger(__name__)


def credit_pages(sources, vertical, per_page=None):
    """Closing card lines: every credit wrapped to a legible width, split into pages. Never drops a credit."""
    width = 40 if vertical else 80
    per_page = per_page or (12 if vertical else 8)
    lines = []
    for src in sources:
        # break at the " | " separators first, inside a part only when the part itself is too long;
        # a separator stays at the end of its line, never starts the next one
        line, parts = "", src.split(" | ")
        for i, part in enumerate(parts):
            words = part.split()
            if words and i < len(parts) - 1:
                words[-1] += " |"
            piece = " ".join(words)
            if line and len(line) + 1 + len(piece) > width:
                lines.append(line)
                line = ""
            for w in words:
                if line and len(line) + 1 + len(w) > width:
                    lines.append(line)
                    line = ""
                line = f"{line} {w}" if line else w
        if line:
            lines.append(line)
    return [lines[i:i + per_page] for i in range(0, len(lines), per_page)] or [[]]


def closing_duration(pages):
    return max(5.0, 4.0 * pages)


class ArticleVideo(Scene):
    video_data = None   # filled by render(): plan, timing, images, look, sources

    def setup(self):
        # The subtitle updater moves from word to word during waits too. Manim writes a wait as one frozen
        # frame unless something has a time-based updater, so without this the subtitle stopped on one
        # chunk for the rest of every beat once its animations were over (seen 2026-12-01).
        self.always_update_mobjects = True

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

    # ---------- sound ----------
    def add_sound(self, sound_file, time_offset=0, gain=None, **kwargs):
        """Records a sound at the current time instead of handing it to Manim. Manim overlays each sound onto
        one growing track and copies the whole track every time, which on a long video costs hundreds of MB
        per sound and runs out of memory; the scene mixes everything once at the end (_mix_soundtrack)."""
        if self.renderer.skip_animations:
            return
        self._sounds.append((str(sound_file), self.renderer.time + time_offset, gain))

    def _mix_soundtrack(self, work):
        if not self._sounds:
            return
        out = os.path.join(work or ".", "soundtrack.wav")
        mix_sounds(self._sounds, out)
        self.renderer.file_writer.add_sound(out, 0, None)

    # ---------- subtitles ----------
    def _subtitle_base(self, i):
        """The chunk as one line of text in a box, built once per chunk. Each word's glyph range is kept,
        so highlighting changes only colours and nothing moves from word to word."""
        if i not in self._sub_cache:
            # subtitles only move forward: earlier chunks never come back, so their mobjects are dropped
            # (a long video has well over a thousand chunks; kept, they hold hundreds of MB)
            for k in [k for k in self._sub_cache if k < i]:
                del self._sub_cache[k]
            chunk = self._sub_chunk[i]
            line = " ".join(w["w"] for w in chunk)
            label = T.make_text(line, 23 * self.L.text_scale, "#ffffff", weight="BOLD")
            if label.width > self.L.W * 0.86:
                label.scale_to_fit_width(self.L.W * 0.86)
            c = label.cap_height()
            box = T.boxed(label, T.SUBTITLE_BOX, pad_x=0.9 * c, pad_y=0.85 * c, radius=0.6 * c, opacity=0.9)
            box.move_to([0, self.L.subtitle_y, 0])
            ranges, pos = [], 0
            for w in chunk:
                ranges.append((pos, pos + len(w["w"])))
                pos += len(w["w"]) + 1
            self._sub_cache[i] = (box, ranges)
        return self._sub_cache[i]

    def _subtitle_mob(self, i, active):
        box, ranges = self._subtitle_base(i)
        m = box.copy()
        if self.highlight_word and 0 <= active < len(ranges):
            start, end = ranges[active]
            m[1][start:end].set_color(T.GOLD)
        return m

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
            m.become(self._subtitle_mob(*key))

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
        self._sounds = []
        self._sub_start, self._sub_end, self._sub_chunk, self._sub_offset = [], [], [], []
        self._sub_cache = {}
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
        starts = {}
        for beat in self.plan["beats"]:
            bt = self.beat_timing[str(beat["id"])]
            self._t0, self._target = self.renderer.time, bt["duration"]
            starts[str(beat["id"])] = self._t0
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
                log.warning("beat %s (%s) could not be drawn, showing a plain title", beat["id"],
                            beat.get("template"), exc_info=True)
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
        # where each beat really starts in the video (frame rounding and the small safety margin of
        # timed_wait make beats end a little before their audio does); previews take their frames from here
        d["beat_times"] = {"beats": starts, "closing": self._t0}
        if prev is not None:
            self.timed_play(FadeOut(prev), rt=0.4)
        for i, lines in enumerate(pages):
            heading = T.make_text(UI.SOURCES_HEADING, 20 * self.L.text_scale, T.INK, weight="ULTRABOLD")
            text, bottom = VGroup(heading), heading
            if lines:
                body = T.stack([T.make_text(line, 13 * self.L.text_scale, "#5a5048") for line in lines], leading=1.9)
                text.add(T.place_below(body, heading, 1.3 * heading.cap_height()))
                bottom = body
            # a paper panel behind the credits, sized from the text metrics, so the circle edge never
            # runs through the lines
            pad = 1.6 * heading.cap_height()
            top, base = heading.cap_top(), bottom.baseline()
            panel = RoundedRectangle(width=text.width + 2 * pad, height=top - base + 2 * pad, corner_radius=0.5 * pad,
                                     fill_color=T.PAPER, fill_opacity=1, stroke_width=0)
            panel.move_to([text.get_center()[0], (top + base) / 2, 0])
            card = VGroup(panel, text)
            if card.width > self.L.W * 0.9:
                card.scale_to_fit_width(self.L.W * 0.9)
            if card.height > self.L.H * 0.8:
                card.scale_to_fit_height(self.L.H * 0.8)
            card.shift([0, self.L.circle_center[1], 0] - panel.get_center())
            self.timed_play(FadeIn(card, lag_ratio=0.1), rt=0.6)
            last = i == len(pages) - 1
            self.timed_wait(self.time_left() / (len(pages) - i) - (0 if last else 0.35))
            if not last:
                self.timed_play(FadeOut(card), rt=0.3)
        self._mix_soundtrack(d.get("work"))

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


def stop_writer(scene):
    """Stops Manim's frame writer thread after a failed render. It is not a daemon thread: left waiting on
    its queue, it keeps the process alive after the error, so the CLI would never exit."""
    writer = getattr(getattr(scene, "renderer", None), "file_writer", None)
    thread = getattr(writer, "writer_thread", None)
    if thread is None or not thread.is_alive():
        return
    writer.queue.put((-1, None))
    thread.join(timeout=30)
    try:
        writer.video_container.close()
    except Exception:                       # a half-written partial file is discarded anyway
        pass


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
        try:
            scene.render()
        except BaseException:
            stop_writer(scene)
            raise
        path = scene.renderer.file_writer.movie_file_path
    shutil.copy(str(path), out)
    return out
