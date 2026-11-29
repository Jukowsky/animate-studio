"""
Word timing: when each word is spoken inside its sentence audio.

The default method is syllable-weighted: sentence audio is trimmed, so sentence boundaries are exact;
inside a sentence the duration is shared by syllable count plus pauses for punctuation.
If faster-whisper is installed and enabled in the config, real word times are taken from the audio.
"""
import re

from animate_studio.article import tr_lower

VOWELS = set("aeıioöuüâîû")


def syllables(word):
    w = tr_lower(re.sub(r"[^\wâîûÂÎÛ]", "", word))
    if re.fullmatch(r"\d+", w):
        return max(2, len(w) * 2)          # digits take long to read
    return max(1, sum(1 for ch in w if ch in VOWELS))


def estimate(words, duration):
    weights = []
    for w in words:
        a = syllables(w)
        if re.search(r"[,;:]$", w):
            a += 1.0
        elif re.search(r"[.!?…]$", w):
            a += 1.4
        weights.append(a)
    total = sum(weights) or 1
    t, result = 0.0, []
    for w, a in zip(words, weights):
        d = duration * a / total
        result.append({"w": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return result


_whisper_models = {}


def whisper(path, words, settings):
    from faster_whisper import WhisperModel
    size = settings.get("whisper_model", "small")
    if size not in _whisper_models:
        _whisper_models[size] = WhisperModel(size, compute_type="int8")
    segments, _ = _whisper_models[size].transcribe(path, language="tr", word_timestamps=True)
    found = [w for s in segments for w in (s.words or [])]
    if len(found) != len(words):
        return None
    return [{"w": w, "start": round(f.start, 3), "end": round(f.end, 3)} for w, f in zip(words, found)]


def word_times(text, duration, wav_path, settings):
    words = text.split()
    if settings.get("alignment") == "whisper":
        try:
            times = whisper(wav_path, words, settings)
            if times:
                return times
        except Exception as e:  # not installed, or the model could not be downloaded
            print(f"  whisper unavailable ({e.__class__.__name__}), using the syllable estimate")
    return estimate(words, duration)


def chunks(words, max_words=3, max_chars=20):
    """Splits words into short subtitle chunks (what is on screen at the same time)."""
    result, cur = [], []
    for w in words:
        too_long = sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > max_chars
        if cur and (len(cur) >= max_words or too_long):
            result.append(cur)
            cur = []
        cur.append(w)
        if re.search(r"[,.;:!?…]$", w["w"]):
            result.append(cur)
            cur = []
    if cur:
        result.append(cur)
    return result
