# animate-studio

Turns a Turkish article into a narrated explainer video whose picture is in sync with the voice. The only
input is the plain text of the article.

The video has flat illustrated figures with name tags, maps, real photos and paintings (found automatically in
freely licensed archives, shown with a slow zoom), number and timeline highlights, red label bands and
word-by-word subtitles. Formats: vertical (Shorts, Reels), horizontal (YouTube) and square.

The code, configuration and docs are in English; the videos (narration, subtitles, on-screen text) are Turkish.

## Install

```
pip install -e ".[all]"
```
On Linux first: `sudo apt install libpango1.0-dev libcairo2-dev pkg-config`. LaTeX is not needed.
Everything is free; planning with Claude is optional and uses your own API key.

## Use

```
animate-studio create my_article.txt
```
The result is in `output/`. If the article was copied from a news site, photo captions and promo lines such as
"takip edin" are skipped automatically. Short lines without final punctuation are section headings.

The scene plan comes from one of two planners:
- If `ANTHROPIC_API_KEY` is set, Claude reads the article and picks the best visual for every group of sentences.
- Otherwise the rule-based planner looks at place, date, money, person and object words.

The plan is written to `work/<name>/plan.json`. Change any scene you do not like there and produce the video
again with `animate-studio render <name>`. Available scenes: `animate-studio catalog`.

## Narration

`tts.engine` in `config.yaml`:
- `piper`: default, offline, open source. The Turkish voice model is downloaded on the first run.
- `edge`: more natural, needs internet (`pip install edge-tts`); not an official Microsoft API.
- `espeak`: robotic, for testing only.

Word times are estimated from syllable counts by default; with `tts.alignment: whisper` (faster-whisper)
real times are taken from the audio.

## Rights

Images are only taken from public domain or freely licensed (CC0, CC BY, CC BY-SA) files; credits go on the
closing card of the video and into `work/<name>/sources.txt`. Get permission from the author or publisher
before voicing and publishing someone else's article.
