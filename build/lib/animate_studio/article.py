"""
Cleans an article and splits it into sections, paragraphs and sentences.

Input is plain text (a copy from a news site works too):
- lines that are only a number, and the photo caption right after them, are skipped,
- everything after a promo line ("takip edin", "WhatsApp", "İlgili haber", ...) is cut,
- short lines that do not end in punctuation are section headings (not narrated, shown as labels).

The transcripts of the newsTTS_Sol pipeline are recognised: blocks separated by blank lines, the title with a
full stop added, then "<author> imzalı köşe yazısı.", an optional spot and the column. Title and byline become
the first two sentences ("intro"): they are narrated over the opening title card, as in the podcast.
"""
import re
from dataclasses import asdict, dataclass

# Turkish promo lines, matched against the lower-cased article text
PROMO = [r"takip ed", r"whatsapp", r"telegram", r"ilgili haber", r"arşivi için tıklayınız",
         r"^kaydet$", r"abone ol", r"bizi izleyin"]
# Turkish abbreviations that end in a full stop without ending the sentence
ABBREVIATIONS = ("dr", "prof", "doç", "st", "vb", "vs", "bkz", "yy", "örn", "no", "s")
QUOTES = "'\"“”‘’ "
BYLINE = re.compile(r"^(.+?) imzalı köşe yazısı\.?$")


def tr_lower(s):
    """Lower case with Turkish dotted and dotless i."""
    return s.replace("I", "ı").replace("İ", "i").lower()


def tr_upper(s):
    """Upper case with Turkish dotted and dotless i."""
    return s.replace("i", "İ").replace("ı", "I").upper()


@dataclass
class Sentence:
    id: int
    text: str
    paragraph: int
    section: str | None


def clean(raw, extra_skip=()):
    lines = [s.strip() for s in raw.replace("\r", "").split("\n")]
    kept, skip_next = [], False
    for s in lines:
        if not s:
            continue
        low = tr_lower(s)
        if any(re.search(p, low) for p in PROMO):
            break
        if re.fullmatch(r"\d{1,2}", s):
            skip_next = True
            continue
        if skip_next:
            skip_next = False
            continue
        if any(re.search(p, s) for p in extra_skip):
            continue
        kept.append(s)
    return kept


def is_heading(s):
    inner = s.strip(QUOTES)
    if not inner:
        return False
    return (len(inner.split()) <= 7 and not re.search(r"[.!?…:;,]$", inner)
            and (inner[0].isupper() or inner[0].isdigit()))


def split_sentences(paragraph):
    parts = re.split(r"(?<=[.!?…])\s+(?=[\"“‘'(]?[A-ZÇĞİÖŞÜ0-9])", paragraph.strip())
    result = []
    for p in parts:
        if result and re.search(r"(?:^|\s)(%s)\.$" % "|".join(ABBREVIATIONS), tr_lower(result[-1])):
            result[-1] += " " + p
        else:
            result.append(p)
    return [s for s in result if s.strip()]


def _sentences(lines, first_id=0, first_paragraph=0):
    sentences, section, para = [], None, first_paragraph
    for s in lines:
        if is_heading(s):
            section = s.strip(QUOTES)
            continue
        for text in split_sentences(s):
            sentences.append(Sentence(first_id + len(sentences), text, para, section))
        para += 1
    return sentences


def parse_newstts(blocks, extra_skip=()):
    """newsTTS_Sol transcript: title block, byline block, optional spot, column."""
    spoken_title, byline = blocks[0], blocks[1]
    title = spoken_title[:-1] if spoken_title.endswith(".") and not spoken_title.endswith("..") else spoken_title
    intro = [Sentence(0, spoken_title, 0, None), Sentence(1, byline, 0, None)]
    body = _sentences(clean("\n".join(blocks[2:]), extra_skip), first_id=2, first_paragraph=1)
    return {"title": title.strip(QUOTES), "author": BYLINE.match(byline).group(1).strip(), "intro": [0, 1],
            "sentences": [asdict(s) for s in intro + body]}


def parse(raw, extra_skip=()):
    """Turns an article into {"title", "sentences": [...]} (plus "author" and "intro" for newsTTS_Sol)."""
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw.replace("\r", "").strip()) if b.strip()]
    if len(blocks) >= 3 and "\n" not in blocks[0] and BYLINE.match(blocks[1]):
        return parse_newstts(blocks, extra_skip)
    lines = clean(raw, extra_skip)
    title = None
    if lines and is_heading(lines[0]):
        title = lines.pop(0).strip(QUOTES)
    return {"title": title, "sentences": [asdict(c) for c in _sentences(lines)]}
