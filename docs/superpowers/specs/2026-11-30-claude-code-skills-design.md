# Claude Code skills: Claude writes and checks the scene plan

Date: 2026-11-30
Status: implemented. The owner chose "Claude does it, triggered by hand" and then asked to finish without
further questions ("ben gidiyorum sen işlemi tamamla gerekli skilleri oluştur ve push et"); the calls below
marked *my call* were made without review.

## Intent

Scenario writing (the beat plan) decides most of a video's quality. On a real column (PISA 2025, newsTTS_Sol
archive) the rule-based plan put the same small pointing figure on 9 of 13 frames, produced labels such as
"2025'TE" and units such as "KADARI", and drew a rising chart next to a bad number. A plan written by Claude
with a look at preview frames was clearly better, and the preview round caught three problems that a one-shot
plan would have shipped. The owner wants this directing done by Claude, packaged as Claude Code skills, and
started by hand from Claude Code.

## Goals

- `/article-video <article> [format]` in Claude Code produces the finished video with a plan Claude wrote,
  checked and fixed by looking at frames.
- `/revise-video <changes>` applies the owner's feedback to a video made before.
- Claude picks the real images by looking at the candidates.
- Previews cost nothing: no Chirp, no API key.
- Mistakes in a hand-written plan are reported instead of silently repaired.
- One copy of the directing rules, shared by the skills and the API planner.

## Non-goals

- Removing `create`, the rule-based planner or the API planner: the unattended path stays as it was.
- Scheduling or headless server runs of the skills.
- New templates, roles or icons; fixing template limits (small figures in horizontal, the desk bar).
- Subagents. A separate critic agent was considered and left out (see Approaches).
- The newsTTS_Sol scraper dropping bullet lists (newsTTS_Sol is not modified).

## Anti-goals

- A published video with the draft voice. `create` and `render` refuse it.
- Plans that set narrated beat lengths; timing stays with the audio.
- Images that did not pass the license filter, or any image not in the candidate list.
- Article text in repository files outside `work/`.
- The skills asking the owner about routine choices, or editing code during a video run.

## Approaches

1. **Skills plus a few CLI helpers (chosen).** The skills describe the directing loop; the CLI gains the steps
   the loop needs (numbered sentences, lint, candidate sheets, silent preview with a frame sheet). Everything
   done by hand in the PISA trial becomes repeatable.
2. **Skills only, no code change.** Cheapest, but every preview round would pay for Chirp (espeak is not on
   the development machine), frame extraction would be improvised each time, and a wrong icon name would
   silently become a box without Claude noticing.
3. **Writer plus an independent critic agent.** Breaks the tendency to approve one's own work, but doubles
   time and tokens per video. In the PISA trial the writer's own preview round already caught three problems;
   the critic can be added later if self-review misses things.

## Design

- `plan/directing.md`: directing rules, extended with the PISA lessons (icon sentiment, units that stand on
  their own, labels that name an idea, one look per person, no frozen repetition, list items under 18
  characters). `llm.py` sends it as the system prompt; `animate-studio catalog` prints it before the catalog.
- `animate-studio start <article>`: parses, writes `work/<name>/article.json`, prints the numbered sentences;
  never touches an existing plan.
- `animate-studio lint <name> [--format F]`: errors (lost, repeated, misordered or non-consecutive sentences,
  unknown template, role, pose or icon, image without a search, a pick not among the candidates, broken map
  points) and warnings (ignored fields, durations on narrated beats, text longer than fits the format, long
  dashes, repetition). Exit 1 on errors. `render` and `preview` log the same problems.
  Text limits were measured per format with the bundled font; the CLI checks the configured format unless
  `--format` says otherwise.
- `animate-studio images <name>`: per image beat, up to 8 licensed candidates on a numbered sheet with the
  circle crop drawn on each, plus `candidates.json` with a `pick` value per candidate (file title, else URL;
  *my call*: titles are readable and survive beat renumbering). `find_image` honours `params.pick` while it is
  still among the candidates, else falls back to the normal choice.
- Draft voice (`tts/engines.py`, engine `draft`): a stand-in signal with the length of the spoken syllables at
  5.8 per second and pauses at commas and sentence ends, so beat lengths and word times are realistic.
- `animate-studio preview <name> [--format F]`: lint, draft voice, the new `preview` quality (960x540 at 10
  fps, *my call*), audio track removed, `work/<name>/preview_<format>.mp4` and a frame sheet with one frame
  per beat at 80% of its length, labelled with beat id, template, sentences and start time. Beat starts
  come from the scene itself: each beat ends a little before its audio (the 0.35 s silent tail absorbs it),
  so summed durations drift by about 0.1 s per beat. The writer's plan is not overwritten; beats that found
  no image are listed.
- Skills in `.claude/skills/`: `article-video` (setup, read, write, lint, pick images, preview, look and fix
  up to three rounds, final render, report) with `review-checklist.md`, and `revise-video`.

## Left open

- Phase 6 of the production overhaul still applies: the final render needs `GOOGLE_APPLICATION_CREDENTIALS`.
  Without it the skill stops after the preview and says so.
- "OECD" and "PISA" are missing from the reading rules; the skills report unknown initialisms instead of
  editing code mid-run.
