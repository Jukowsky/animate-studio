"""
Previews for checking a plan before the final render: the video is rendered at the preview quality with the
draft voice (no sound, no cost), the audio track is removed, and one frame of every beat goes into a contact
sheet labelled with the beat number, its sentences and its template.

A beat's frame is taken at 80% of its length: entry animations are done, the next beat has not started.
"""
import os

from animate_studio.sheets import contact_sheet

AT = 0.8


def beat_marks(plan, timing):
    """[(time, label lines)] with one entry per beat and one for the closing card. Beats follow each other
    without gaps and each lasts exactly its timing duration (rule 1 of CLAUDE.md), so start times add up."""
    marks, t = [], 0.0
    for b in plan["beats"]:
        d = float(timing["beats"][str(b["id"])]["duration"])
        ids = b.get("sentences") or []
        span = ("sentence " + str(ids[0]) if len(ids) == 1 else f"sentences {ids[0]}-{ids[-1]}") if ids else "silent"
        marks.append((t + AT * d, [f"b{b['id']}  {b.get('template')}", f"{span}, {t:.1f}s"]))
        t += d
    marks.append((t + 1.5, ["closing card", f"{t:.1f}s"]))
    return marks


def frames_at(video, times):
    """PIL images of the first frame at or after each time (seconds, ascending). The last frame stands in
    for times past the end."""
    import av
    want, frames, last = sorted(times), [], None
    with av.open(video) as c:
        stream = c.streams.video[0]
        for frame in c.decode(video=0):
            last = frame
            t = float(frame.pts * stream.time_base)
            while want and t >= want[0] - 1e-6:
                frames.append(frame.to_image())
                want.pop(0)
            if not want:
                break
    while want and last is not None:
        frames.append(last.to_image())
        want.pop(0)
    return frames


def strip_audio(src, dst):
    """Copies the video stream into a new file without audio (no re-encoding)."""
    import av
    with av.open(src) as inp, av.open(dst, "w") as out:
        vin = inp.streams.video[0]
        vout = out.add_stream(template=vin)
        for packet in inp.demux(vin):
            if packet.dts is None:
                continue
            packet.stream = vout
            out.mux(packet)
    return dst


def frame_sheet(video, plan, timing, out, vertical=False):
    marks = beat_marks(plan, timing)
    images = frames_at(video, [t for t, _ in marks])
    tiles = list(zip(images, [label for _, label in marks]))
    return contact_sheet(tiles, out, cols=6 if vertical else 4, tile_width=260 if vertical else 440)


def finish(rendered, plan, timing, root, fmt):
    """Silent copy of a rendered preview plus its frame sheet: (video path, sheet path)."""
    video = os.path.join(root, f"preview_{fmt}.mp4")
    strip_audio(rendered, video)
    os.remove(rendered)
    sheet = frame_sheet(video, plan, timing, os.path.join(root, f"preview_{fmt}.png"), fmt == "vertical")
    return video, sheet
