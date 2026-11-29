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

The voice is Google Cloud Text-to-Speech, Chirp 3 HD (`tr-TR-Chirp3-HD-Charon` by default, or `Kore`;
`--voice` or `tts.voice`). It needs a service account: set `GOOGLE_APPLICATION_CREDENTIALS` to the path of
its JSON key file (Cloud Text-to-Speech does not accept API keys). If Chirp cannot be used, the run stops;
there is no fallback robot voice. `espeak` exists only for tests and offline development.

Before synthesis the text goes through Turkish reading rules (ported from newsTTS_Sol): apostrophes,
initialisms, numbers with suffixes, ordinals, decimals, times, ranges, fractions, money, percent, roman
numerals, abbreviations, links. Only the spoken text changes; subtitles keep the article's own words.
Initialisms the table does not know are listed in `work/<name>/unknown_initialisms.txt`.

Each beat is synthesised in one request and cached in `cache/tts/`, so unchanged text is never paid for
twice. Chirp returns no word timestamps; word times come from the pauses in the voice (sentence
boundaries) and the syllables of what is actually said. With `tts.alignment: whisper` (faster-whisper)
they are refined from the audio. Every beat is levelled to the same loudness; music plays only when
`look.music_file` points to a licensed file, ducked under the voice.

## Real images

Images are found automatically; nobody edits a plan. The planner marks the beats that name a real person,
place, building, artwork, object, document or event, with English search queries and, where there is one, the
English Wikipedia title. Candidates come from the Wikipedia lead image and Wikidata, then Wikimedia Commons
search, then Openverse. With `ANTHROPIC_API_KEY` set, Claude looks at the most promising thumbnails and
picks one or rejects them all; otherwise a heuristic score decides. A beat with no fitting image is drawn
with an illustration instead; no placeholder ever reaches a video. Results are cached in `cache/images/`.

Wikimedia allows 10 API requests per minute to clients without contact information and 200 per minute to
clients that identify themselves; the tool paces itself accordingly. To get the higher limit, set
`images.user_agent` in the config to something like `animate-studio/0.2 (you@example.org)`.

## Rights

Images are only taken from public domain or freely licensed (CC0, CC BY, CC BY-SA) files; unknown licenses
are rejected. Every credit goes on the closing card of the video (over several pages if needed) and into
`work/<name>/sources.txt`. Get permission from the author or publisher before voicing and publishing someone
else's article.
