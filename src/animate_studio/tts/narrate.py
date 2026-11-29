"""
Narration: each sentence is synthesised on its own, its silence trimmed and its words timed;
then the sentences of every beat in the plan are joined into one audio file.

Output: work/<name>/timing.json
  {"beats": {"<id>": {"audio": path, "duration": s, "words": [{"w", "start", "end"}], "chunks": [[...]]}}}
Times are seconds from the start of the beat; the scene advances by them, so picture and sound match exactly.
"""
import hashlib
import json
import os

import numpy as np

from animate_studio.settings import ensure_dir
from animate_studio.tts import audio as A
from animate_studio.tts.alignment import chunks, word_times
from animate_studio.tts.engines import ENGINES

SENTENCE_GAP = 0.22
BEAT_TAIL = 0.35


def _signature(text, settings):
    return hashlib.sha1(json.dumps([text, settings.get("engine"), settings.get("piper_voice"),
                                    settings.get("edge_voice"), settings.get("rate")]).encode()).hexdigest()[:16]


def sentence_audio(doc, settings, root):
    """Trimmed audio and word times for every sentence. Unchanged sentences are not synthesised again."""
    target = ensure_dir(root, "audio", "sentence")
    synth, ext = ENGINES[settings["engine"]]
    result = {}
    for s in doc["sentences"]:
        sig = _signature(s["text"], settings)
        raw = os.path.join(target, f"s{s['id']:03d}_{sig}.{ext}")
        if not os.path.exists(raw):
            synth(s["text"], raw, settings)
        x = A.trim(A.read(raw))
        trimmed = os.path.join(target, f"s{s['id']:03d}_{sig}_t.wav")
        A.write(trimmed, x)
        result[s["id"]] = (x, word_times(s["text"], len(x) / A.SR, trimmed, settings))
    return result


def narrate(doc, plan, settings, root, subtitle_settings=None):
    subtitle_settings = subtitle_settings or {}
    per_sentence = sentence_audio(doc, settings, root)
    target = ensure_dir(root, "audio", "beat")
    timing = {"beats": {}}
    for b in plan["beats"]:
        parts, words, t = [], [], 0.0
        for i, sid in enumerate(b["sentences"]):
            x, times = per_sentence[sid]
            if i:
                parts.append(A.silence(SENTENCE_GAP))
                t += SENTENCE_GAP
            parts.append(x)
            words += [{"w": w["w"], "start": round(t + w["start"], 3), "end": round(t + w["end"], 3)} for w in times]
            t += len(x) / A.SR
        if parts:
            parts.append(A.silence(BEAT_TAIL))
            path = os.path.join(target, f"b{b['id']:03d}.wav")
            A.write(path, np.concatenate(parts))
            duration = t + BEAT_TAIL
        else:
            path, duration = None, float(b.get("duration", 2.5))
        timing["beats"][str(b["id"])] = {
            "audio": path, "duration": round(duration, 3), "words": words,
            "chunks": chunks(words, subtitle_settings.get("max_words", 3), subtitle_settings.get("max_chars", 20)),
        }
    with open(os.path.join(root, "timing.json"), "w", encoding="utf-8") as f:
        json.dump(timing, f, ensure_ascii=False, indent=1)
    return timing
