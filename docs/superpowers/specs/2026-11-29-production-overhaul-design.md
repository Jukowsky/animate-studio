# Production overhaul: English codebase, Chirp 3 voice, automatic images, text alignment

Date: 2026-11-29
Status: approved (owner: "do everything, don't ask", 2026-11-30); phases 0 to 5 implemented, phase 6 waits for credentials

## 1. Intent

`yazivideo` turns a Turkish article (plain text) into a narrated explainer video: flat illustrated
figures, maps, real photos, word-by-word subtitles, with every visual beat timed to its own narration.

The owner also runs `newsTTS_Sol` (sibling repo at `C:\Users\tcana\newsTTS_Sol`), a daily unattended
pipeline on a small Linux VPS that scrapes soL columns, voices them, turns each MP3 into a video with a
static title card (`mp3_to_video.py`) and uploads it to YouTube. The goal of this work is to make this
repo good enough to replace that static title card with a real explainer video, produced on the server
with no human in the loop.

What blocks that today, in the owner's words: the voice is very bad, the visuals are weak (subtitle
words and highlighted items are misaligned, the font looks old-school), real images are left to the
user instead of being found by the app, and the whole repo is in Turkish. The owner wants the repo in
English.

## 2. Goals

1. **English codebase.** Package, modules, identifiers, CLI, config keys, plan JSON schema, template
   and parameter names, comments, docstrings, log messages, tests, README and CLAUDE.md are English.
   The videos stay Turkish: narration, subtitles and on-screen text.
2. **Good Turkish voice.** Google Cloud TTS, Chirp 3: HD, the same voices `newsTTS_Sol` uses, with that
   repo's Turkish text preparation so numbers, initialisms, apostrophes and the rest are read correctly.
3. **Images found automatically.** Every video gets relevant, freely licensed real images without
   anyone editing a plan. No placeholder ever reaches a video.
4. **Clean text rendering.** Subtitle words sit on one baseline, the highlighted word does not move,
   labels and name pills are optically centred, and a bundled modern font is used everywhere.
5. **Unattended operation.** Runs on the VPS from a single command with no prompts, clear exit codes,
   logs, configurable paths and credentials from the environment.

## 3. Non-goals

- Wiring this repo into the `newsTTS_Sol` pipeline. That is a follow-up once the video quality is
  accepted. This work only provides a CLI contract that pipeline can call (section 8.5).
  **`newsTTS_Sol` is not modified in any way.**
- English-language videos. The text parser, rule-based planner and reading rules are Turkish.
- New templates, new figure roles, or a restyle of the illustration and photo look beyond the
  alignment and font fixes.
- A web UI or long-running service. Docker.
- ElevenLabs, Gemini TTS, edge-tts, Piper.
- Reading old Turkish-keyed `plan.json` files. None are in use.

## 4. Anti-goals (failure even if it technically works)

- Any manual step being required to get a complete video.
- A placeholder card (the current "GÖRSEL" image) or an empty frame in a finished video.
- Publishing a video with a fallback robot voice because Chirp was unavailable. Fail instead.
- Subtitles showing the spoken expansion ("bin altı yüz ikide") instead of what the article says
  ("1602'de").
- Audio and picture drifting apart.
- Loosening the image license filter.
- Credentials committed to the repo or printed in logs.
- Paying Chirp again for text that has already been synthesised with the same settings.

## 5. Constraints

- Rules in the current CLAUDE.md carry over unchanged in meaning (they get translated): timing comes
  from audio, templates use the scene's time-budgeted wrappers (today `s.oynat`, `s.bekle`, `s.kalan`;
  English names are the builder's, but must not collide with Manim's own `Scene.play`/`Scene.wait`)
  not `self.play`/`self.wait`, positions only via
  the layout object, colours and text via the theme, every template works in vertical, horizontal and
  square, the license filter, no article text in code or tests, **no em dash or en dash (U+2014,
  U+2013) anywhere**, and the verification routine (tests, sample render, look at frames, both
  formats).
- Python 3.10+, Manim Community 0.19+. The dev machine has Python 3.14, 3.10 and 3.8 (`py -0`) with
  nothing installed; Manim's binary dependencies may not have 3.14 wheels on Windows, so develop in a
  3.10 venv. espeak-ng is not installed there either: unit tests must not need it.
- Rule 8 versus the ported reading rules: their regexes and tests must match em and en dashes, so
  those characters are written as `\u2013` / `\u2014` escapes, never literally.
- Target server: the `newsTTS_Sol` VPS, a small KVM box (that repo's docs call it a slow single-core
  server), Ubuntu, venv + systemd. Manim needs `libcairo2-dev libpango1.0-dev pkg-config`.
- Chirp 3: HD facts (verified in `newsTTS_Sol`): accepts **no SSML** and returns **no word timestamps**;
  rejects API keys, needs a service account (OAuth bearer token, scope `cloud-platform`); request limit
  5000 bytes (use 4500); rejects a single sentence over roughly 880 characters; `LINEAR16` output is
  24 kHz mono; `speakingRate` is supported; billed per character.
- Claude API is available in production (`ANTHROPIC_API_KEY`). Model from config, default
  `claude-sonnet-5-5`.
- **No credentials during development** (owner's decision for Anthropic; my call for Google). No
  `ANTHROPIC_API_KEY` and no `GOOGLE_APPLICATION_CREDENTIALS` are set on the dev machine, and no billed
  call is made while building. The Claude planner, Claude image choice and the Chirp client are built
  and tested against mocked or recorded responses. Dev renders therefore use the rule-based planner
  and heuristic image choice, which makes those paths first-class, not afterthoughts. Real output is
  checked in phase 6, once the owner sets the credentials themselves (the builder never opens or copies
  the `newsTTS_Sol` credential files).
- Wikimedia asks automated clients to send a descriptive User-Agent. Make it configurable; the default
  must not contain any personal name or email address.

## 6. Approaches considered

1. **Translate to English first, then fix each area in order** (voice, images, rendering, production).
   Translation touches every file, so doing it first means every later change is written once, in
   English. A video can be rendered and checked after each phase. **Chosen.**
2. **Rewrite from scratch in English.** Cleanest code, but the parts that already work (audio-driven
   timing, maps, figures, templates) would be rewritten and re-debugged. Large risk and time.
3. **Fix first, translate last.** All new code gets translated afterwards: the same work twice.

The owner handed the how to me ("you choose, don't ask me"); approach 1 is my call.

## 7. Phases

Each phase ends with `make test` green and a sample render checked in vertical and horizontal format
(CLAUDE.md verification routine). The repo is not under git yet: `git init` before phase 1 and commit
per phase.

0. **Measure render time (spike, throwaway).** The dev machine has 8 cores, the VPS one, so measure
   with the render process pinned to a single core as a proxy. Render the sample at the quality the
   pipeline would use and record wall time against audio length.
   - Context: the `newsTTS_Sol` daily job handles about 2 columns a day of roughly 8 minutes of audio
     each, under a 45-minute systemd timeout. Video rendering will run as its own step with its own
     timeout, not inside that one.
   - Target: an 8-minute column renders in at most 30 minutes on one core, so a day's videos fit in
     about an hour.
   - **Stop rule:** if even the lowest acceptable quality (720p, reduced fps) misses the target, stop
     and report the numbers to the owner before phase 1. The options then (bigger VPS, rendering on
     another machine, a performance phase) are the owner's decision.
   - Needs no credentials: render time does not depend on the voice, so any audio of realistic length
     will do (builder's choice).
1. English conversion (8.1).
2. Voice (8.2).
3. Automatic images (8.3).
4. Text rendering and font (8.4).
5. Production readiness and `newsTTS_Sol` input format (8.5).
6. **Live acceptance (waits for the owner).** Starts when the owner sets `ANTHROPIC_API_KEY` and
   `GOOGLE_APPLICATION_CREDENTIALS`. Run `animate-studio check`, then produce one real `newsTTS_Sol`
   column end to end with Chirp and Claude, and look at it: voice and reading of numbers and
   initialisms, subtitle timing (pause-based sentence splitting), image relevance and frequency (tune
   the prompt), frames in both formats. Fix what this shows. Phases 1 to 5 are complete without it;
   until then the work is "done pending live check", never reported as fully verified.

## 8. Design

### 8.1 English conversion

- Package `yazivideo` becomes `animate_studio` (matches the repo folder); console script
  `animate-studio` with subcommands `create`, `plan`, `render`, `catalog` (plus `check`, 8.5).
- Module map:

  | Now | New |
  |---|---|
  | `metin.py` | `article.py` |
  | `ayarlar.py` | `settings.py` |
  | `plan/sema.py`, `plan/kural.py`, `plan/llm.py` | `plan/schema.py`, `plan/rules.py`, `plan/llm.py` |
  | `tts/motorlar.py`, `tts/ses.py`, `tts/hizalama.py`, `tts/seslendir.py` | `tts/engines.py`, `tts/audio.py`, `tts/alignment.py`, `tts/narrate.py` |
  | `gorsel/kaynak.py`, `gorsel/isle.py` | `images/sources.py`, `images/process.py` |
  | `sahne/tema.py`, `figurler.py`, `ikonlar.py`, `harita.py`, `sablonlar.py`, `efektler.py`, `video.py` | `scene/theme.py`, `figures.py`, `icons.py`, `maps.py`, `templates.py`, `sfx.py`, `video.py` |
  | `calisma/`, `cikti/`, `onbellek/` | `work/`, `output/`, `cache/` |
  | `ornekler/ornek_yazi.txt`, `ornek_plan.json` | `examples/sample_article.txt`, `sample_plan.json` |

- Plan JSON: `{"title", "beats": [{"id", "sentences", "template", "params", "label", "ground",
  "duration"}]}`. Templates: `title, figure, two_figures, crowd, map, image, timeline, number, list,
  object`. Grounds: `green, soil, grey`. Highlight colours: `orange, blue, red`. Figure roles, poses,
  hair, hats and icon names become direct English equivalents (for example `isci` to `worker`,
  `tuccar17` to `merchant17`, `para_yigini` to `coin_stack`); the builder picks the exact words and
  keeps one mapping in code comments only while converting.
- Turkish on-screen strings that are fixed in code (the closing card heading "KAYNAKLAR", the
  "unknown author" fallback, attribution phrasing) move into one module of Turkish UI strings.
- The LLM system prompt is rewritten in English. It must instruct Claude that labels, names, signs,
  list items and captions are written in Turkish (the video language) and image search queries in
  English.
- Turkish-aware helpers keep their behaviour under English names (`tr_lower`, `tr_upper`). The
  rule-based planner's keyword dictionaries keep Turkish keys (they match article text); values become
  the English identifiers.
- Test data stays short, original Turkish text (rule 7).
- README and CLAUDE.md rewritten in English, with the module map, commands and rules updated.

### 8.2 Voice

**Engines.** `chirp3` (default) and `espeak` (tests and offline development only). Piper and edge-tts
are removed, and `piper-tts` leaves the dependencies. There is no automatic fallback from `chirp3` to
`espeak`: if Chirp cannot be used, the run fails before rendering (anti-goal 3).

**Chirp 3 client.** Same approach as `newsTTS_Sol/tts_converter.py`: service account file from
`GOOGLE_APPLICATION_CREDENTIALS`, exchanged for a bearer token with `google-auth`; REST
`text:synthesize` with `LINEAR16`; retries with backoff on network errors, 429 and 5xx; a 4xx fails
with Google's message plus the one-line fix for the "API keys are not supported" case. Voice and
speaking rate from config; default voice `tr-TR-Chirp3-HD-Charon`. The credentials file is never
copied into this repo.

**Turkish text preparation.** Port `newsTTS_Sol/text_normalize.py`, `tr_readings.py` and
`tests/test_readings.py` into `animate_studio/tts/turkish/` (copied, not imported: two repos must not
depend on each other; a header records the source and date). It covers apostrophes before suffixes,
initialisms (known table, read-as-word list, unknown ones reported not guessed), numbers with suffixes,
ordinals, Turkish separators, decimals, clock times, ranges, fractions, money, roman numerals,
percent, reference marks and abbreviations, links and handles, invisible characters, quotes and
dashes, and splitting over-long sentences. The ElevenLabs layer (`eleven_prep.py`) is not ported.

- Applied only to what is spoken. On-screen text (labels, cards, subtitles) uses the original text.
- Unknown initialisms found during a run are logged and written to `work/<name>/unknown_initialisms.txt`
  so the owner can extend the table.

**Synthesis unit: per beat.** All sentences of a beat go to Chirp in one request, so intonation flows
across the sentences of one visual idea (today every sentence is synthesised alone). Beats are at most
three sentences, well within limits; the 4500-byte split is still enforced. Leading and trailing
silence is trimmed per beat. The cache key is the spoken text of the beat plus engine, voice and rate,
so unchanged beats are never re-billed.

**Subtitle timing: written to spoken mapping.** Subtitles show written words, the audio says their
spoken form, and the counts differ ("1602'de" is one written word and four spoken ones). For each
sentence, build a map from each written token to its spoken span: normalise the sentence, then align
written and spoken token sequences monotonically, using tokens that are unchanged (after case folding
and apostrophe removal) as anchors; each changed stretch maps as a block. Then:

1. Find sentence boundaries inside the beat audio from its pauses (the number of sentences is known;
   pick the most prominent pauses near the positions the sentence lengths predict). If that is not
   confident, treat the beat as one span.
2. Within a sentence, share its duration among written tokens by the syllable count of their spoken
   form, plus the existing pause weights for punctuation.
3. If `faster-whisper` is installed and enabled, refine with its word times; this is optional and must
   never be required on the server.

The subtitle chunking (`max_words`, `max_chars`) works on written tokens as now.

**Mix.** Each beat's voice is loudness-normalised to one target so levels match across beats, and the
final mix must not clip. The code-generated sine music is removed. Music is off by default; config
can point to a licensed music file, which is then ducked under speech. Sound effects stay, at levels
checked against the normalised voice.

### 8.3 Automatic images

**Planning.** The Claude planner decides which beats need a real image and, for each `image` beat,
returns `queries` (2 to 4 English search phrases, most specific first), an optional `entity` (the
Wikipedia title of a named person, place, organisation, event or work) and a Turkish `caption`.
Prompt guidance moves from "every 4 to 6 beats" to "wherever a real person, place, object or document
is named or clearly evoked"; the builder tunes this by looking at rendered output.

The rule-based planner (used only when Claude is unavailable) also plans `image` beats, when the beat
names an entry from a small dictionary of well-known people, buildings and institutions, with English
queries attached.

**Source chain**, stopping once about six licensed candidates are collected:

1. `entity`: Wikipedia lead image (English, then Turkish Wikipedia) or Wikidata P18, both resolving to
   a Commons file.
2. Commons search for each query (bitmap files).
3. Openverse API for each query (anonymous access), limited to CC0, public domain mark, CC BY, CC BY-SA.

All keyless and free. The license filter stays exactly as strict as CLAUDE.md rule 6 requires
(public domain, CC0, CC BY, CC BY-SA; no NC, ND, fair use or non-free); its matching is rewritten to
parse license names properly instead of the current substring test. Minimum short side 700 px.

**Choosing.** Claude receives the beat text, the caption and the candidate thumbnails, and returns the
best candidate or "none fits". Without the API, the highest heuristic score wins (query and entity
words in title and description, resolution, aspect ratio).

**When nothing fits** the beat is re-planned with the rule-based template selection for its text, so
it shows a figure, icon, map or number instead. The placeholder generator is deleted.

**Caching.** Search results and downloaded files are cached under `cache/images/`; negative results
are cached too, with an expiry (builder's choice, around a week), so a daily job does not repeat
failing searches.

**Attribution** works as today (closing card, `work/<name>/sources.txt`, short credit under the image)
and includes Openverse's creator and license fields. The closing card currently shows at most 10
sources; with more images it must show all of them (more than one page, or smaller type within the
legibility limit), never drop credits.

### 8.4 Text rendering and font

- **Font:** Montserrat (SIL Open Font License, full Turkish coverage). The TTF files (Regular,
  SemiBold, Bold, ExtraBold) and `OFL.txt` are bundled in `animate_studio/assets/fonts/` and registered
  with ManimPango at startup, so dev machine and server render identically. Config can still override
  the family.
- **Root cause of the misalignment:** each subtitle word is a separate `Text`, aligned by the bottom of
  its ink box (`align_to(..., DOWN)`), so words with descenders or a trailing comma sit higher than
  others; groups are centred by ink box too. Pills, label bands and cards centre text by ink box, so
  capital İ, Ü, Ö, Ş, Ç (dots and cedillas) push text off centre.
- **Subtitles:** each chunk is laid out as a single line of text; the active word is highlighted by
  changing only its colour, so the geometry is identical from word to word and nothing jumps. The box
  keeps one size for the whole chunk.
- **All other text:** the text primitive in `theme.py` positions text by font metrics (consistent
  ascent and descent), not by ink box, so every label, pill and card is centred the same way whatever
  letters it contains. The technique is the builder's choice.
- Check frames in vertical and horizontal output for overflow, elements outside the circle, overlap
  and empty frames.

### 8.5 Production readiness

- **Input format of `newsTTS_Sol`.** Its transcripts (`write_txt` in `sol_column_scraper.py`) are
  blocks separated by blank lines: the title **with a trailing full stop added**, then
  "`<author>` imzalı köşe yazısı.", then an optional spot, then the column. The current parser only
  takes a title without trailing punctuation, so the title would be read as an ordinary sentence.
  Detect this format (second block matches the byline pattern) and parse it: title from block one,
  author from block two. Title and byline are narrated over the opening title card (so the video
  matches the podcast audio), and the closing card credits the author and soL automatically instead of
  the manual `metin.kaynak` setting. The plain-article format keeps working.
- **CLI contract** for the future pipeline step:
  `animate-studio create <article.txt> --name <id> [--output <file.mp4>] [--config <file>] [--voice <name>]`.
  Exit 0 with the output path printed on success; exit 1 on failure with the reason logged. Deterministic
  output path when `--output` is omitted. `--voice` exists so the pipeline can pass the voice it picks
  per author (`newsTTS_Sol` alternates Charon and Kore by author, and voices about one column a day with
  ElevenLabs). Whether the video matches the podcast voice is decided in the integration follow-up;
  this repo only takes the voice name. Voicing a column with Chirp again for the video, after the
  podcast already voiced it, is accepted cost.
- **Fail fast:** before synthesis or rendering, verify Chirp credentials, required system libraries
  and writable directories. `animate-studio check` runs the same checks on their own (for setting up
  the VPS).
- **Degrade gracefully:** Claude unavailable: rule-based plan with a warning. Image search failing:
  illustrated beats (8.3). Chirp unavailable: fail (anti-goal 3).
- **Paths:** `work/`, `output/`, `cache/` default to the current working directory, configurable in
  config and by environment variable; no more paths derived from the package location (which breaks a
  non-editable install). A packaged default config, overridable with `--config`.
- **Logging** via `logging` (level from config or `-v`), replacing `print`; Manim kept quiet.
- **Default format** `horizontal` (YouTube; current uploads are 1280x720). Quality preset for the
  server chosen from the phase 0 measurement.
- **Install docs** for the Ubuntu VPS: system packages, Python 3.12 venv, credentials, `check`.
- **Tests** run offline: HTTP mocked or recorded fixtures for Chirp, Wikipedia, Wikidata, Commons,
  Openverse and Claude; ported reading-rule tests; tests for the written-to-spoken mapping, pause-based
  sentence splitting, license parsing, the source chain and fallback, the `newsTTS_Sol` format parser
  and the catalog completeness check.

## 9. Calls I made (owner can overrule)

- Approach 1 and the phase order.
- Names: `animate_studio`, `animate-studio`, English template and parameter names.
- Montserrat as the font.
- Engines reduced to `chirp3` + `espeak`; Piper and edge-tts removed; no voice fallback in production.
- Reading rules copied, not shared as a package; `newsTTS_Sol` untouched.
- Per-beat synthesis with the alignment scheme in 8.2.
- Music off by default; generated music removed.
- Openverse added as a third image source; Claude picks among thumbnails.
- `newsTTS_Sol` title and byline narrated over the opening card; author credited automatically.
- Horizontal as the default format.
- Render-time target of 30 minutes per 8-minute column on one core, with a stop rule (phase 0).
- `--voice` in the CLI; voice matching with the podcast deferred to the integration follow-up;
  second Chirp charge per column accepted.
- Development in a Python 3.10 venv.
- No Google credentials and no billed Chirp calls during development (the owner chose the same for
  Anthropic); Chirp and Claude are mocked until the phase 6 live check.

## 10. Left to the builder

Exact module boundaries beyond the map in 8.1 and exact English parameter words; the token alignment
and pause detection algorithms; the metric-based text positioning technique; loudness target and
ducking implementation; candidate scoring; cache expiry; log format; the rule-based image dictionary;
image frequency tuning; quality preset after measurement.

## 11. Implementation notes (2026-11-30)

- **Phase 0.** 44.5 s of video at 720p30 took 170 s on one pinned core (3.8x real time), so an 8-minute column
  would take about 31 minutes; at 25 fps about 25.5. Server preset `youtube` = 1280x720 at 25 fps. The VPS
  core may be slower: measure there (docs/DEPLOY.md, section 8).
- **Dev voice.** No credentials on the dev machine and espeak-ng could not be installed without an admin prompt,
  so dev renders used edge-tts through a scratchpad wrapper (not part of the product) as a stand-in for Chirp.
  Its pauses exercised the sentence-boundary detection on real neural speech.
- **Wikimedia rate limits (new in 2026).** 10 requests/minute without contact information in the User-Agent,
  200 with it. The default User-Agent carries no personal data; requests are paced and 429 Retry-After is
  honoured; `images.user_agent` lifts the limit. Thumbnails are only downloaded when Claude chooses.
- **Fonts.** Registering Montserrat per process makes Pango slow on Windows (about 6 s per new text). The fonts
  are therefore installed on the server (docs/DEPLOY.md, section 3); registration is only the fallback, and
  `check` warns about it.
- **Claude calls** (planner and image choice) use the configured model (`claude-sonnet-5-5`) with the
  server-side refusal fallback; a refusal or error falls back to the rule-based plan or the heuristic choice.
- **Config** moved into the package (`default_config.yaml`); user files only hold overrides.
- **Text.** Every text is measured with an invisible reference "H" (baseline and cap height) and positioned by
  that band; subtitles are one line per chunk and highlighting only recolours glyphs.

