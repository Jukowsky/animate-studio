---
name: revise-video
description: Changes an animate-studio video that was already made, following the user's feedback ("3. sahnede harita olsun", "bakanın yerine fotoğraf koy", "1:20'deki yazı taşıyor"). Edits the run's plan, previews the changed beats, then renders the final video again. Use when the user wants changes to an existing video rather than a new one.
argument-hint: [run name] <what to change>
---

# Revise a video

Arguments: $ARGUMENTS

A run lives in `work/<name>/`: `article.json`, `plan.json` and, after a preview, `preview_<format>.png`.
Use the same command (`AS`), steps and hard rules as the article-video skill
(`.claude/skills/article-video/SKILL.md`); read it first if you have not in this conversation. Talk to the
user in the language they wrote in.

## 1. Find the run and the beats

- The run is the one the user names; otherwise the most recently changed folder in `work/`. Say which one
  you took.
- `AS start work/<name>/article.txt --name <name>` prints the numbered sentences again; it does not touch
  the plan.
- Map the user's words to beats. "3. sahne" counts beats from the start of the video with the opening title
  as the first, so it is tile `b2` on the frame sheet; a time like "1:20" falls in the beat whose start time
  on the frame sheet is the last one before it. If there is no recent frame sheet, run a preview first (`AS preview <name> --format F`) so you
  and the user talk about the same tiles. When the request is still ambiguous after that, ask once,
  quoting the beat labels you are choosing between.

## 2. Change the plan

Edit only what the feedback is about, plus what it forces (a split beat, a neighbour that now repeats).
Keep the directing rules from `AS catalog`. Then `AS lint <name> --format F`, and `AS images <name>` with a
fresh pick if you added or changed an image beat.

## 3. Preview and check

`AS preview <name> --format F`, then check the changed beats and their neighbours against
`.claude/skills/article-video/review-checklist.md`. Fix and preview again if needed (at most three rounds).

## 4. Final render and report

`AS render <name> --format F` (in the background; it takes long). Unchanged beats reuse the cached voice, so
only changed narration is paid for. Report the new video path, what changed beat by beat, and anything you
could not do the way the user asked, with the reason.
