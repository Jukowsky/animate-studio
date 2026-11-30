# animate-studio

Turns a Turkish article into a narrated explainer video whose picture is in sync with the voice. The only
input is the plain text of the article; nobody edits anything by hand.

The video has flat illustrated figures with name tags, maps, real photos and paintings (found automatically
in freely licensed archives, shown with a slow zoom), number and timeline highlights, red label bands and
word-by-word subtitles, set in Montserrat. Formats: horizontal (YouTube, the default), vertical (Shorts,
Reels) and square.

The code, configuration and docs are in English; the videos (narration, subtitles, on-screen text) are Turkish.

## Install

```
pip install -e ".[all]"
```
On Linux first: `sudo apt install libpango1.0-dev libcairo2-dev pkg-config`. LaTeX and FFmpeg are not needed.
Install the bundled fonts (`src/animate_studio/assets/fonts/*.ttf`) on any machine that renders often; on
Windows, double-click each file and choose Install. Server setup: [docs/DEPLOY.md](docs/DEPLOY.md).

## Use

```
animate-studio check                                   # credentials, libraries, fonts, directories
animate-studio create my_article.txt                   # article to video in one step
animate-studio create my_article.txt --name my-id --output videos/my-id.mp4 --voice tr-TR-Chirp3-HD-Kore
animate-studio create my_article.txt --format vertical --quality low
```

`create` prints the path of the video on stdout and exits with 0; on failure it exits with 1 and says why
on stderr. Preflight checks run before anything is synthesised. Folders `work/`, `output/` and `cache/` are
created in the current directory unless the config or `ANIMATE_STUDIO_WORK` / `_OUTPUT` / `_CACHE` say
otherwise.

Configuration: every key and its default is in `src/animate_studio/default_config.yaml`. Pass your own file
with `--config my.yaml` (or `ANIMATE_STUDIO_CONFIG`); it only needs the keys you change.

If the article was copied from a news site, photo captions and promo lines such as "takip edin" are skipped.
Short lines without final punctuation are section headings. Transcripts written by the newsTTS_Sol pipeline
are recognised: the title and the byline are narrated over the opening card and the closing card credits
the author and soL.

The scene plan comes from one of two planners:
- If `ANTHROPIC_API_KEY` is set, Claude reads the article and picks the best visual for every group of sentences.
- Otherwise the rule-based planner looks at place, date, money, person, object and well-known-name words.

The plan is written to `work/<name>/plan.json`. Change any scene there and produce the video again with
`animate-studio render <name>`. Available scenes: `animate-studio catalog`.

## With Claude Code

Open Claude Code in this repository and type `/article-video my_article.txt` (add `vertical` or `square` for
another format). Claude then directs the video itself instead of a one-shot plan:

1. reads the article and the directing rules, writes the plan;
2. checks it with `animate-studio lint` (lost sentences, unknown icons or roles, text too long for the format);
3. looks at the image candidates (`animate-studio images`, one sheet per image beat with the circle crop
   drawn on each picture) and picks one, or gives the beat an illustration;
4. renders a silent preview with a draft voice (`animate-studio preview`: realistic timing, nothing paid)
   and looks at a sheet with one frame per beat, then fixes the plan, up to three rounds;
5. renders the final video with Chirp 3 HD and reports what it made.

`/revise-video <what to change>` changes a video made before ("3. sahnede harita olsun") the same way. The
skills live in `.claude/skills/`; the directing rules they and the API planner share are in
`src/animate_studio/plan/directing.md`. No `ANTHROPIC_API_KEY` is needed for this path: Claude Code is the
planner. The final render still needs the Chirp credentials.

```
animate-studio start my_article.txt       # parse; print the run name and the numbered sentences
animate-studio lint <name> [--format F]   # problems in work/<name>/plan.json; exit 1 on errors
animate-studio images <name>              # candidate sheets and work/<name>/candidates.json ("pick" values)
animate-studio preview <name> [--format F]  # silent preview video and frame sheet in work/<name>/
```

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

The planner marks the beats that name a real person, place, building, artwork, object, document or event,
with English search queries and, where there is one, the English Wikipedia title. Candidates come from the
Wikipedia lead image and Wikidata, then Wikimedia Commons search, then Openverse. With `ANTHROPIC_API_KEY`
set, Claude looks at the most promising thumbnails and picks one or rejects them all; otherwise a heuristic
score decides. A beat with no fitting image is drawn with an illustration instead; no placeholder ever
reaches a video. Results are cached in `cache/images/`.

Wikimedia allows 10 API requests per minute to clients without contact information and 200 per minute to
clients that identify themselves; the tool paces itself accordingly. To get the higher limit, set
`images.user_agent` in your config to something like `animate-studio/0.2 (you@example.org)`.

## Text

All text is set in Montserrat (SIL Open Font License, bundled) and positioned by font metrics: labels,
pills and subtitles are centred on their baseline and cap height, so dotted capitals, cedillas and
descenders never push them off centre. Each subtitle chunk is one line; the word being spoken changes colour
and nothing moves.

## Rights

Images are only taken from public domain or freely licensed (CC0, CC BY, CC BY-SA) files; unknown licenses
are rejected. Every credit goes on the closing card of the video (over several pages if needed) and into
`work/<name>/sources.txt`. Get permission from the author or publisher before voicing and publishing someone
else's article. Montserrat is used under the SIL Open Font License (`src/animate_studio/assets/fonts/OFL.txt`).
