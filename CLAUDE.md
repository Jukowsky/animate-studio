# CLAUDE.md

How Claude Code works in this project.

## What it does

`animate-studio` takes only an article (plain Turkish text) as input and produces a narrated explainer video:
flat illustrated figures, real photos and paintings, maps, word-by-word subtitles.
Narration is produced beat by beat (Chirp 3 HD, after Turkish reading rules) and every visual beat lasts
exactly as long as its audio, so picture and sound never drift.

The codebase is English. The videos are Turkish: narration, subtitles and on-screen text. Turkish strings that
the code itself puts on screen live in `ui_strings.py`.

## Flow

```
article.txt
  -> article.py         clean (photo captions, promo lines), split title/sections/sentences  -> work/<name>/article.json
  -> plan/              beat plan: Claude (llm.py) or rule-based (rules.py),
                        validated and repaired by schema.py                                   -> work/<name>/plan.json
  -> tts/narrate.py     spoken form per sentence, one Chirp request per beat (cached),
                        levelling, word times from pauses and spoken syllables                -> work/<name>/timing.json
  -> images/            real images found automatically (Wikipedia, Commons, Openverse), picked,
                        processed and credited; beats with no fitting image are re-planned     -> work/<name>/images/
  -> scene/video.py     Manim scene: draws the beats with templates, drives the subtitles     -> output/<name>_<format>_<quality>.mp4
```

`plan.json` can be edited by hand; `animate-studio render <name>` produces the video again from the edited plan.

Claude Code can be the planner itself: the skills in `.claude/skills/` (`/article-video`, `/revise-video`) have
Claude write the plan, check it (`lint`), pick images from candidate sheets (`images`), look at silent previews
with a draft voice (`preview`, one frame per beat) and fix it before the final render. The directing rules in
`plan/directing.md` are shared by these skills and the API planner.

## Commands

```
pip install -e ".[all]"                          # install (Linux: first libpango1.0-dev libcairo2-dev pkg-config)
make test                                        # unit tests (no video rendering; text tests render glyphs)
animate-studio check                             # credentials, libraries, fonts, directories
animate-studio create article.txt                # video in one step; prints the output path, exit 0 or 1
animate-studio create article.txt --format vertical --quality low --tts espeak
animate-studio create article.txt --name ID --output FILE.mp4 --voice tr-TR-Chirp3-HD-Kore --config my.yaml
animate-studio plan article.txt                  # plan only
animate-studio render <name>                     # render again with the existing plan
animate-studio catalog                           # directing rules + template catalog (what a plan writer reads)
animate-studio start article.txt                 # parse only; numbered sentences for a hand-written plan
animate-studio lint <name> [--format F]          # problems in a hand-written plan; exit 1 on errors
animate-studio images <name>                     # image candidate sheets and pick values (candidates.json)
animate-studio preview <name> [--format F]       # silent draft-voice render + frame sheet in work/<name>/
make sample                                      # sample article + hand-written sample plan (espeak)
```

## Folders

```
src/animate_studio/
  article.py            article parsing (plain articles and newsTTS_Sol transcripts), tr_lower / tr_upper
  settings.py           packaged defaults + user config, work/output/cache paths, formats, quality presets
  default_config.yaml   every config key with its default
  checks.py             preflight checks (create fails fast; `animate-studio check` runs them all)
  cli.py                command line, logging, exit codes
  assets/fonts/         Montserrat (OFL), registered at startup unless installed
  ui_strings.py         Turkish text the code puts on screen (closing card heading, credits)
  plan/schema.py        plan format, validation and repair
  plan/lint.py          problems in a hand-written plan (validate repairs silently, lint reports)
  plan/directing.md     directing rules shared by llm.py and the Claude Code skills (directing.py reads it)
  plan/rules.py         offline planner (keyword tables keyed by Turkish words: place, date, money, role, object)
  plan/llm.py           Claude planner (ANTHROPIC_API_KEY)
  tts/engines.py        chirp3 (production) | espeak (tests only) | draft (silent previews only); no fallback
  tts/chirp.py          Google Cloud Chirp 3 HD client (service account, retries, request splitting)
  tts/turkish/          Turkish reading rules ported from newsTTS_Sol (normalize.py, readings.py)
  tts/spoken.py         spoken form of a sentence and the written to spoken token mapping
  tts/alignment.py      word times from pauses and spoken syllables (or faster-whisper), subtitle chunks
  tts/audio.py          reading, writing, trimming, loudness levelling
  tts/narrate.py        one request per beat, cache/tts/, timing.json, unknown_initialisms.txt
  images/sources.py     candidate chain: Wikipedia/Wikidata entity image, Commons search, Openverse; pacing, cache
  images/licenses.py    license filter (public domain, CC0, CC BY, CC BY-SA only; unknown means no)
  images/choose.py      Claude picks among thumbnails, or a heuristic score; "none fits" is an answer
  images/process.py     find, pick, download, crop, circle mask, warm tone; re-plans beats without an image
  scene/theme.py        colours, Layout, metric text: make_text, center_on, stack, place_below, boxed, pill
  scene/figures.py      figure generator (roles, hair, hats, glasses, arms and poses)
  scene/icons.py        object icons (ICONS table)
  scene/maps.py         Natural Earth map, clipping to the circle
  scene/templates.py    scene templates (TEMPLATES); their docstrings are the LLM catalog
  scene/sfx.py          sound effects generated in code, ducked music bed from a licensed file
  scene/video.py        ArticleVideo scene and render()
  preview.py            silent preview: strip the audio, one frame per beat on a contact sheet
  sheets.py             contact sheets (frames, image candidates) with Turkish labels
.claude/skills/         Claude Code skills: article-video (article to video), revise-video (change a video)
examples/               sample article and sample plan
docs/DEPLOY.md          Ubuntu VPS setup (packages, fonts, credentials, config, check, systemd sketch)
work/, output/, cache/  generated files, in the current directory by default (not in git)
```

## Rules

1. **Timing comes from the audio.** A template never sets its own duration. Play animations with
   `s.timed_play(..., rt=...)`; it shortens them to the time left. Wait with `s.timed_wait(t)`; the time left is
   `s.time_left()`. Never call `self.play` or `self.wait` directly.
2. **A new template** is registered with `@template("name")`, has the signature `f(s, p)` and returns everything it
   creates as one `Group`. Its docstring must state the purpose and `params:`; the LLM only sees the docstring.
   Make the rule-based planner (`rules.choose`) pick it where it fits. Tests check that the catalog is complete.
3. **A template that adds an updater** appends the object to `s.beat_updaters`; the scene clears them at the next
   beat (see the zoom in the image template).
4. **Positions come from `s.L`.** Never write fixed coordinates; use `s.L.circle_center`, `s.L.circle_r`,
   `s.L.ground_y`, `s.L.subtitle_y`, `s.L.label_y`, `s.L.W`, `s.L.H`, `s.L.figure_scale`, `s.L.text_scale`.
   Every template must work in vertical, horizontal and square format.
5. **Colours and text come from `theme.py`.** Use `make_text()`, never call `Text` directly. Position text with
   `center_on`, `stack`, `place_below`, `boxed` and `pill` (font metrics), not `move_to` / `next_to` /
   `arrange`, which use the ink box and let İ, Ü, Ş or descenders push text off centre.
6. **Images are freely licensed only.** `images/licenses.py` rejects everything except public domain, CC0, CC BY
   and CC BY-SA; NC, ND and unrecognised licenses are never accepted. Every credit goes into the `sources` list
   and onto the closing card. Never loosen this filter, and never add a placeholder image: a beat without a
   fitting image is re-planned with an illustrated template.
7. **Article text never goes into code.** Tests and examples use short, original texts.
8. **No em dash or en dash** (U+2014, U+2013): not on screen, not in docs, not in comments. Where code must match
   them, write `\N{EN DASH}` / `\N{EM DASH}` escapes.
9. **Verification.** After a template or scene change: `make test`, then
   `animate-studio create examples/sample_article.txt --plan examples/sample_plan.json --quality low --tts espeak`
   and look at frames from the output (overflowing text, items outside the circle, overlaps, empty frames).
   Try both `--format vertical` and `--format horizontal`.

## Possible improvements

- New roles and poses for figures, a larger icon library
- Object transforms between beats (today beats cross-fade)
- Extra image sources that need an API key, such as Rijksmuseum
- Piper's alignment output or whisper as the default source of word times
