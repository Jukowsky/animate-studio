"""
Word timing: when each written word is spoken inside its beat audio.

Chirp 3 returns no timestamps, so timing is reconstructed:
1. Sentence boundaries inside the beat audio come from its pauses. The number of sentences is known and
   their lengths predict where each boundary should be; the most prominent pause near each prediction
   wins. If any boundary has no clear pause, the whole beat is treated as one span.
2. Inside a sentence, its duration is shared among the written words by their speaking weights
   (syllables of what is actually said, see spoken.py, plus pauses for punctuation).
3. Optionally, faster-whisper word times refine this; never required.
"""
import logging
import re

import numpy as np

from animate_studio.article import tr_lower

VOWELS = set("aeıioöuüâîû")
log = logging.getLogger(__name__)


def syllables(word):
    w = tr_lower(re.sub(r"[^\wâîûÂÎÛ]", "", word))
    if re.fullmatch(r"\d+", w):
        return max(2, len(w) * 2)          # digits take long to read
    return max(1, sum(1 for ch in w if ch in VOWELS)) if w else 0


def pause_weight(word):
    if re.search(r"[,;:]$", word):
        return 1.0
    if re.search(r"[.!?…][\"'”’»)]*$", word):
        return 1.4
    return 0.0


def estimate(words, duration):
    """Spreads plain words over a duration by syllables and punctuation (no spoken form known)."""
    return distribute([(w, syllables(w) + pause_weight(w)) for w in words], 0.0, duration)


def distribute(weighted, start, end):
    """[(word, weight)] spread over [start, end] in proportion to the weights."""
    total = sum(max(0.0, w) for _, w in weighted) or 1.0
    t, out = start, []
    for word, w in weighted:
        d = (end - start) * max(0.0, w) / total
        out.append({"w": word, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


def find_pauses(x, sr, frame=0.01, min_len=0.12, threshold=0.08):
    """Silent stretches inside speech audio: [(start, end)] in seconds, leading and trailing silence excluded."""
    n = max(1, int(sr * frame))
    count = len(x) // n
    if count < 3:
        return []
    energy = np.sqrt(np.mean(np.square(x[:count * n].reshape(count, n)), axis=1))
    ref = np.percentile(energy, 95)
    if ref <= 0:
        return []
    quiet = energy < threshold * ref
    pauses, i = [], 0
    while i < count:
        if not quiet[i]:
            i += 1
            continue
        j = i
        while j < count and quiet[j]:
            j += 1
        if i > 0 and j < count and (j - i) * frame >= min_len:
            pauses.append((i * frame, j * frame))
        i = j
    return pauses


def sentence_bounds(pauses, expected, duration, tolerance=0.4):
    """One pause (start, end) per expected boundary (seconds), in order, or None if a boundary has no
    clear pause. A pause qualifies within `tolerance` x the shorter neighbouring sentence of its
    prediction; longer and nearer pauses score higher."""
    bounds, last = [], 0.0
    for k, t in enumerate(expected):
        before = t - (expected[k - 1] if k else 0.0)
        after = (expected[k + 1] if k + 1 < len(expected) else duration) - t
        window = tolerance * min(before, after)
        best, best_score = None, 0.0
        for a, b in pauses:
            centre = (a + b) / 2
            if a < last or abs(centre - t) > window:
                continue
            score = (b - a) / (1.0 + abs(centre - t) / max(window, 1e-6))
            if score > best_score:
                best, best_score = (a, b), score
        if best is None:
            return None
        bounds.append(best)
        last = best[1]
    return bounds


def time_beat(x, sr, sentences, settings=None, wav_path=None):
    """Word times for one beat. sentences: per sentence, a list of spoken.Token.
    Returns [{"w", "start", "end"}] over the whole beat audio."""
    settings = settings or {}
    duration = len(x) / sr
    weights = [sum(t.weight for t in toks) or 1.0 for toks in sentences]
    spans = [(0.0, duration)]
    groups = [[t for toks in sentences for t in toks]]
    if len(sentences) > 1:
        total, acc, expected = sum(weights), 0.0, []
        for w in weights[:-1]:
            acc += w
            expected.append(duration * acc / total)
        bounds = sentence_bounds(find_pauses(x, sr), expected, duration)
        if bounds is None:
            log.debug("no clear sentence pauses, timing the beat as one span")
        else:
            # a sentence ends where its pause starts; the next one starts where the pause ends
            starts = [0.0] + [b for _, b in bounds]
            ends = [a for a, _ in bounds] + [duration]
            spans = list(zip(starts, ends))
            groups = sentences
    words = []
    for (start, end), toks in zip(spans, groups):
        # the silence after the last word of a span lies outside the span (a detected pause, or audio
        # trimmed at the end of the beat), so that word does not get a pause share
        weighted = [(t.word, t.weight) for t in toks]
        if weighted:
            weighted[-1] = (weighted[-1][0], max(0.0, weighted[-1][1] - pause_weight(weighted[-1][0])))
        words += distribute(weighted, start, end)
    if settings.get("alignment") == "whisper" and wav_path:
        refined = _whisper_refine(wav_path, sentences, settings)
        if refined:
            return refined
    return words


_whisper_models = {}


def _whisper_refine(path, sentences, settings):
    """Real word times from faster-whisper, mapped back to written words; None if unusable."""
    try:
        from faster_whisper import WhisperModel
        size = settings.get("whisper_model", "small")
        if size not in _whisper_models:
            _whisper_models[size] = WhisperModel(size, compute_type="int8")
        segments, _ = _whisper_models[size].transcribe(path, language="tr", word_timestamps=True)
        heard = [w for s in segments for w in (s.words or [])]
    except Exception as e:  # not installed, or the model could not be downloaded
        log.warning("whisper unavailable (%s), using the estimate", e.__class__.__name__)
        return None
    spoken_count = [max((t.spoken[1] for t in toks if t.spoken), default=0) for toks in sentences]
    if len(heard) != sum(spoken_count):
        return None
    words, offset, t_prev = [], 0, 0.0
    for toks, n in zip(sentences, spoken_count):
        for t in toks:
            if t.spoken:
                a, b = heard[offset + t.spoken[0]], heard[offset + t.spoken[1] - 1]
                t_prev = b.end
                words.append({"w": t.word, "start": round(a.start, 3), "end": round(b.end, 3)})
            else:
                words.append({"w": t.word, "start": round(t_prev, 3), "end": round(t_prev, 3)})
        offset += n
    return words


def chunks(words, max_words=3, max_chars=20):
    """Splits words into short subtitle chunks (what is on screen at the same time)."""
    result, cur = [], []
    for w in words:
        too_long = sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > max_chars
        if cur and (len(cur) >= max_words or too_long):
            result.append(cur)
            cur = []
        cur.append(w)
        # punctuation closes a chunk, except the full stop of an ordinal ("16. yüzyıl")
        if re.search(r"[,.;:!?…]$", w["w"]) and not re.fullmatch(r"\d+\.", w["w"]):
            result.append(cur)
            cur = []
    if cur:
        result.append(cur)
    return result
