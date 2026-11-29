"""
What is written versus what is said.

Subtitles show the article's own words ("1602'de"), the voice says their spoken form ("bin altı yüz
ikide"), and the two token counts differ. For every sentence this module produces the spoken text that
goes to the TTS engine, and maps each written token to the spoken tokens that say it, so subtitle timing
can follow the voice while the screen keeps the original spelling.

The mapping aligns the two token sequences monotonically. Tokens that are unchanged after Turkish case
folding and apostrophe removal ("Cumhuriyet'in" / "Cumhuriyetin") are anchors; every changed stretch
between anchors maps as one block.
"""
import difflib
import re
from dataclasses import dataclass

from animate_studio.article import tr_lower
from animate_studio.tts.alignment import pause_weight, syllables
from animate_studio.tts.turkish.normalize import APOSTROPHES, normalize_for_tts

_EDGE_PUNCT = re.compile(r"^[\W_]+|[\W_]+$")
_APOSTROPHE = re.compile(f"[{APOSTROPHES}]")


@dataclass
class Token:
    word: str           # as written, shown in the subtitles
    weight: float       # speaking weight: syllables of its spoken form plus a pause for its punctuation
    spoken: tuple       # (first, last + 1) index range in the spoken tokens of its sentence; empty if silent


def speak(text, unknown=None):
    """Spoken form of one sentence, on one line. Unknown initialisms are added to the `unknown` set."""
    return " ".join(normalize_for_tts(text, unknown).split())


def key(token):
    """Comparison form: Turkish lower case, no apostrophes, no surrounding punctuation."""
    return _EDGE_PUNCT.sub("", _APOSTROPHE.sub("", tr_lower(token)))


def _blocks(written, spoken):
    """Monotonic (w0, w1, s0, s1) blocks covering both token lists."""
    matcher = difflib.SequenceMatcher(a=[key(w) for w in written], b=[key(s) for s in spoken], autojunk=False)
    blocks = []
    for op, i0, i1, j0, j1 in matcher.get_opcodes():
        if op == "equal":
            blocks += [(i0 + d, i0 + d + 1, j0 + d, j0 + d + 1) for d in range(i1 - i0)]
        else:
            blocks.append((i0, i1, j0, j1))
    return blocks


def tokens(written_text, spoken_text):
    """Written tokens of one sentence with their speaking weights and spoken ranges."""
    written, spoken = written_text.split(), spoken_text.split()
    if not written:
        return []
    weight = [0.0] * len(written)
    first, last = [None] * len(written), [None] * len(written)

    def cover(i, s0, s1):
        if s1 > s0:
            first[i] = s0 if first[i] is None else min(first[i], s0)
            last[i] = s1 if last[i] is None else max(last[i], s1)

    for w0, w1, s0, s1 in _blocks(written, spoken):
        said = sum(syllables(s) for s in spoken[s0:s1])
        if w0 == w1:
            # spoken words with no written counterpart belong to the token before them
            i = max(0, w0 - 1)
            weight[i] += said
            cover(i, s0, s1)
            continue
        own = [syllables(w) for w in written[w0:w1]]
        total = sum(own) or 1
        for k, i in enumerate(range(w0, w1)):
            weight[i] += said * own[k] / total
            cover(i, s0, s1)
    return [Token(w, weight[i] + pause_weight(w), (first[i], last[i]) if first[i] is not None else ())
            for i, w in enumerate(written)]
