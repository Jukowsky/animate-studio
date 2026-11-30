"""
Previews for checking a plan before the final render: the video is rendered at the preview quality with the
draft voice (no sound, no cost), the audio track is removed, and one frame of every beat goes into a contact
sheet labelled with the beat number, its sentences and its template.

A beat's frame is taken at 80% of its length: entry animations are done, the next beat has not started.
"""
import os

from animate_studio.sheets import contact_sheet

AT = 0.8


def beat_marks(plan, timing, beat_times=None):
    """[(time, label lines)] with one entry per beat and one for the closing card. beat_times holds where
    each beat really started in the rendered video ({"beats": {id: s}, "closing": s}, recorded by the scene);
    without it, start times are the sum of the timing durations, which runs a little late by the end."""
    starts, t = [], 0.0
    for b in plan["beats"]:
        starts.append(t)
        t += float(timing["beats"][str(b["id"])]["duration"])
    closing = t
    if beat_times:
        starts = [float(beat_times["beats"][str(b["id"])]) for b in plan["beats"]]
        closing = float(beat_times["closing"])
    marks = []
    for k, b in enumerate(plan["beats"]):
        start = starts[k]
        end = starts[k + 1] if k + 1 < len(starts) else closing
        ids = b.get("sentences") or []
        span = ("sentence " + str(ids[0]) if len(ids) == 1 else f"sentences {ids[0]}-{ids[-1]}") if ids else "silent"
        marks.append((start + AT * (end - start), [f"b{b['id']}  {b.get('template')}", f"{span}, {start:.1f}s"]))
    marks.append((closing + 1.5, ["closing card", f"{closing:.1f}s"]))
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


def frame_sheet(video, plan, timing, out, vertical=False, beat_times=None):
    marks = beat_marks(plan, timing, beat_times)
    images = frames_at(video, [t for t, _ in marks])
    tiles = list(zip(images, [label for _, label in marks]))
    return contact_sheet(tiles, out, cols=6 if vertical else 4, tile_width=260 if vertical else 440)


def finish(rendered, data, root, fmt):
    """Silent copy of a rendered preview plus its frame sheet: (video path, sheet path). data is what the
    scene rendered from (plan, timing and the beat start times it recorded)."""
    video = os.path.join(root, f"preview_{fmt}.mp4")
    strip_audio(rendered, video)
    os.remove(rendered)
    sheet = frame_sheet(video, data["plan"], data["timing"], os.path.join(root, f"preview_{fmt}.png"),
                        fmt == "vertical", data.get("beat_times"))
    return video, sheet
