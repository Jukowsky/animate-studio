"""
Narration, one TTS request per beat.

All sentences of a beat are spoken in one request, so intonation flows across the sentences of one visual
idea. What is sent is the spoken form (Turkish reading rules, see turkish/); subtitles keep the written
words and get their timing through the written to spoken mapping (spoken.py, alignment.py).

Synthesised audio is cached under cache/tts/ by spoken text, engine, voice and rate, so unchanged text is
never paid for twice. Unknown initialisms are logged and listed in work/<name>/unknown_initialisms.txt so
the reading table can be extended.

Output: work/<name>/timing.json
  {"beats": {"<id>": {"audio": path, "duration": s, "speech": s,
                      "words": [{"w", "start", "end"}], "chunks": [[...]]}}}
Times are seconds from the start of the beat; the scene advances by them, so picture and sound match exactly.
"""
import hashlib
import json
import logging
import os

import numpy as np

from animate_studio import settings as S
from animate_studio.tts import audio as A
from animate_studio.tts.alignment import chunks, time_beat
from animate_studio.tts.engines import ENGINES
from animate_studio.tts.spoken import speak, tokens

BEAT_TAIL = 0.35
log = logging.getLogger(__name__)


def signature(text, settings):
    engine = settings.get("engine")
    voice = settings.get("voice") if engine == "chirp3" else None
    payload = json.dumps([text, engine, voice, float(settings.get("rate", 1.0))], ensure_ascii=False)
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]


def synthesize_cached(text, settings, cache_dir):
    """WAV path of the narration of `text`, synthesising only if it is not cached yet."""
    target = S.ensure_dir(cache_dir, "tts")
    path = os.path.join(target, f"{settings['engine']}_{signature(text, settings)}.wav")
    if not os.path.exists(path):
        partial = path[:-4] + ".partial.wav"
        ENGINES[settings["engine"]](text, partial, settings)
        os.replace(partial, path)
    return path


def narrate(doc, plan, settings, root, subtitle_settings=None, cache_dir=None):
    subtitle_settings = subtitle_settings or {}
    cache_dir = cache_dir or S.CACHE
    target = S.ensure_dir(root, "audio")
    unknown = set()
    timing = {"beats": {}}
    for b in plan["beats"]:
        if not b["sentences"]:
            timing["beats"][str(b["id"])] = {"audio": None, "duration": float(b.get("duration", 2.5)),
                                             "speech": 0.0, "words": [], "chunks": []}
            continue
        written = [doc["sentences"][i]["text"] for i in b["sentences"]]
        spoken = [speak(t, unknown) for t in written]
        raw = synthesize_cached(" ".join(spoken), settings, cache_dir)
        x = A.normalize(A.trim(A.read(raw)), float(settings.get("loudness_db", -18.0)))
        speech = len(x) / A.SR
        voiced = os.path.join(target, f"b{b['id']:03d}_voice.wav")
        A.write(voiced, x)
        words = time_beat(x, A.SR, [tokens(w, s) for w, s in zip(written, spoken)], settings, voiced)
        path = os.path.join(target, f"b{b['id']:03d}.wav")
        A.write(path, np.concatenate([x, A.silence(BEAT_TAIL)]))
        timing["beats"][str(b["id"])] = {
            "audio": path, "duration": round(speech + BEAT_TAIL, 3), "speech": round(speech, 3), "words": words,
            "chunks": chunks(words, subtitle_settings.get("max_words", 3), subtitle_settings.get("max_chars", 20)),
        }
    report = os.path.join(root, "unknown_initialisms.txt")
    if unknown:
        log.warning("unknown initialisms (read as written, add them to tts/turkish/readings.py): %s",
                    ", ".join(sorted(unknown)))
        with open(report, "w", encoding="utf-8") as f:
            f.write("\n".join(sorted(unknown)) + "\n")
    elif os.path.exists(report):
        os.remove(report)
    with open(os.path.join(root, "timing.json"), "w", encoding="utf-8") as f:
        json.dump(timing, f, ensure_ascii=False, indent=1)
    return timing
