---
name: article-video
description: Turns a Turkish article (a text file or pasted text) into a narrated explainer video with animate-studio. Claude writes the scene plan, picks real images by looking at the candidates, checks silent previews frame by frame, fixes the plan, then renders the final video with the Chirp 3 HD voice. Use when the user gives an article and asks for a video ("video yap", "videoya çevir", "bu yazıdan video").
argument-hint: <article.txt> [vertical|horizontal|square]
---

# Article to video

Arguments: $ARGUMENTS

You are the director. The code does narration, timing, image search, licensing and rendering; you decide
what is on screen for every sentence, and you check it with your own eyes before the final render. Work
through the steps without asking the user about routine choices. Ask only if the article is missing or
unreadable. Talk to the user in the language they wrote in (usually Turkish).

## 0. Setup

Run everything from the repository root. The command is `animate-studio`; when it is not on PATH, use the
virtual environment's copy: `.venv/Scripts/animate-studio` (Windows) or `.venv/bin/animate-studio` (Linux).
Below it is written `AS`.

- Format: the one the user named, otherwise the configured default (horizontal). Call it `F`.
- If the user pasted the text instead of giving a file, save it under `work/inbox/<short-name>.txt`
  (work/ is not in git). Article text never goes into any other file of the repository.
- Run `AS check` once. If the voice line fails (no Chirp credentials), you can still plan and preview, but
  you will stop before the final render (step 7).
- If the font line warns that Montserrat is not installed, do not render with it: every new text then costs
  seconds and memory that is never freed, and a long video crashes. Write `work/<name>/run.yaml` with
  `look: {font: "Segoe UI"}` (any installed family) and tell the user they can install the bundled fonts
  instead.
- If the article is not a newsTTS_Sol transcript, put its author and outlet in the same file
  (`article: {source: "Yazar Adı, Yayın"}`) so the closing card credits the text.
- When `work/<name>/run.yaml` exists, pass `--config work/<name>/run.yaml` to `preview` and `render`.

## 1. Read the article

`AS start <article.txt>` (add `--name <id>` for a short run name) prints the run name, the numbered
sentences and which sentences are narrated over the opening title card. `AS catalog` prints the directing
rules and the template catalog: read both completely, every run.

Before writing anything, read the whole article and note: its argument (claim, evidence, counterpoint,
conclusion), the actors (people, roles, institutions), real named subjects worth a photo (people, places,
buildings, organisations, documents, events), numbers, enumerations and section changes.

## 2. Write the plan

Write `work/<name>/plan.json`:

```json
{"beats": [
  {"sentences": [], "template": "title", "params": {"text": "Kısa başlık"}, "duration": 2.5},
  {"sentences": [2], "template": "figure", "label": "OKUL GÜVENLİĞİ", "ground": "green",
   "params": {"figure": {"role": "politician", "name": "BAKAN"}, "pose": "point", "sign": "Kısa slogan"}},
  {"sentences": [3, 4], "template": "image",
   "params": {"entity": "English Wikipedia title", "queries": ["most specific English query", "broader"],
              "caption": "Türkçe kısa altyazı"}}
]}
```

Follow the directing rules from `AS catalog`. Every sentence in exactly one beat, in order, 1 to 3 per beat;
leave out the sentences narrated over the opening card; never put a duration on a narrated beat.

## 3. Check the plan

`AS lint <name> --format F`. Fix every error. Fix warnings too unless you have a reason to keep one; say
which and why in the final report. Repeat until it prints no errors.

## 4. Pick the images

If the plan has image beats: `AS images <name>`. It writes one sheet per image beat
(`work/<name>/candidates/b<id>.png`) and `work/<name>/candidates.json`. Look at every sheet with the Read
tool. The red circle is what the video will show.

- Pick the candidate whose subject is recognisable inside the circle, matches the narration (the right
  person, place, era) and is sharp and well lit. Put its `pick` value from candidates.json into the beat's
  params: `"pick": "<exact pick value>"`.
- If none fits, try one better search (other queries or entity) and run `AS images` again. If still none
  fits, give the beat an illustrated template. Never leave an image beat without a pick you checked.
- Only candidates from candidates.json can be picked. Never add an image, URL or file of your own; the
  license filter is not yours to bypass.

Run `AS lint` again (it checks the picks).

## 5. Preview

`AS preview <name> --format F` renders a silent, low-resolution video with a draft voice (realistic timing,
no cost) and prints two paths: the video and a frame sheet with one frame per beat, labelled
`b<id> template`, the sentences and the start time. With an installed font a 33 minute video took 12
minutes on the development machine: run it in the background and wait for it to finish rather than polling.
A long video gives a tall sheet: crop it into slices of about 24 tiles and read them one by one.

It also prints beats that found no image and were drawn with an illustration instead; for those, go back to
step 4 or choose the illustration yourself.

## 6. Look and fix

Read the frame sheet with the Read tool and check every tile against `review-checklist.md` in this folder.
For each problem, change the plan (template, text, icon, pose, pick, beat split), then repeat steps 3 to 6.

At most three preview rounds. After the third, go on to the final render and list what is still not right,
unless something would visibly break the video (cut-off text, an empty frame, an image of the wrong
subject); then stop and report instead.

## 7. Final render

`AS render <name> --format F` narrates with Chirp 3 HD (cached per beat, so it is paid once), finds the
images again (the picks keep them stable) and renders at the configured quality. It takes long (about 3
minutes per minute of video at youtube quality, more on the development machine): run it in the background
and wait. Render the final only once per plan; the voice costs money.

If it fails its preflight because Chirp credentials are missing, stop here. Report the preview video and the
exact command to run once `GOOGLE_APPLICATION_CREDENTIALS` is set.

## 8. Report

Tell the user, briefly:
- the video path (printed by render) and its length;
- how many beats, which templates, which real images (with their credits from `work/<name>/sources.txt`);
- what the preview rounds changed;
- warnings you kept and anything still not right;
- words in `work/<name>/unknown_initialisms.txt`: the voice may misread them; they need entries in
  `src/animate_studio/tts/turkish/readings.py` (a code change for later, not part of this run).

## Hard rules

- Never edit code, templates, tests or config during a video run. If no template can show an idea, choose
  the closest one and suggest the improvement in the report.
- Timing comes from the narration: no durations on narrated beats, no attempts to stretch or cut beats.
- On-screen text is Turkish, short, and never contains an en dash or em dash.
- `plan.json` and everything else for the run stays under `work/<name>/`.
- The draft voice is for previews only; `render` refuses it, never work around that.
