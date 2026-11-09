---
name: manim-swe-slides
description: Make animated slide decks that explain software and database internals (data structures, algorithms, indexes, query plans, protocols, storage layouts) with ManimGX, and present them live in the browser on WebGPU. Use when the user asks for a presentation, slides, deck, talk or visual explainer on a programming, systems or database topic, or wants an existing ManimGX deck checked, fixed, built or presented.
---

# manim-swe-slides

A deck is one ManimGX `Scene` whose sections are slides. It is built from `slidekit` components and
checked by `manimgx inspect` until that reports no problems. It is presented live in Chrome or Edge,
where WebGPU draws it at the screen's native resolution. Engineers in the audience will check the
numbers and the algorithm's behaviour, so the method is about getting those right:

1. **Trace, don't draw.** When a slide shows an algorithm or data structure doing something, put a
   real implementation in the deck and animate the trace it records. Don't hand-place the steps.
   `examples/segment_tree.py` does this: its query records which nodes it splits, uses and skips,
   and the animation replays that list.
2. **Measure, don't recall.** Every number on a slide or in the notes comes from code that was run.
   That means SQL in a real engine (PGlite for Postgres, DuckDB, SQLite), a benchmark, or a
   measurement script kept next to the deck and named in a comment beside the pasted numbers. If you
   can't run something, say so on the slide or leave it out.
3. **Layout is checked, not eyeballed.** `deck.py check` exits 0 or the deck isn't done. Then look
   at the storyboards for what the check can't see.

## Setup

ManimGX needs Python 3.13+ and must not share an environment with `manim` (Community).

```
python -m venv .venv-gx && .venv-gx/Scripts/pip install manimgx     # POSIX: .venv-gx/bin/pip
```

Run every `deck.py` command with that environment's Python. `deck.py` puts `lib/` on the path, so a
deck file only needs `from slidekit import *`.

## Workflow

1. **Plan the slides.** Write the slide keys and a one-line point for each before any code. State
   the problem before naming the topic: the title slide poses the question, and the technique
   arrives once the audience has felt the obvious approaches fail. Give each slide one idea. Include
   one dead end or gotcha that a practitioner hits, and end on a recommendation or decision, not a
   recap. Note which slides need a trace (item 1) or a measurement (item 2).
2. **Get the ground truth.** Write the implementation or measurement first and run it. For SQL,
   record the exact query and the engine version in the notes. Paste the outputs into a constant
   (like `BIG` in the example), with a comment naming the script and seed.
3. **Write the deck.** `python scripts/deck.py new decks/topic.py Topic` creates a stub. Subclass
   `Deck`, put the speaker notes in `NOTES`, and start each slide with `self.slide(key)`. Break a
   slide into clicks with `self.step()`, one idea per click, so the speaker can talk over each
   before the next plays. A slide that builds a diagram, a derivation or a trace is several steps,
   not one long animation. Build from slidekit (see `references/slidekit.md`): `heading`, `body(..., grow=True)` and `caption` slots;
   `Cells`, `Tree`, `table`, `Sequence`, `hbars`, `code`, `chip`, `outline`. Give it motion with
   the slidekit helpers rather than plain fades:
   - `self.fourier_write(title)`: epicycles draw the title, once per deck;
   - `Write` for subtitles;
   - `grow_tree`: nodes grow out of their parents, or upward out of their children;
   - `traverse`: a pulse runs down the edges a search follows;
   - `morph`: an equation's glyphs fly to their new places;
   - `self.clear(shift=LEFT)` between slides.

   Read `references/manimgx.md` before using an API you haven't used here; it lists what differs
   from Manim CE.
4. **Review the words with sepia. Mandatory: no `check`, `build` or render before it.** The notes
   are what the speaker says; on-slide text is short phrases. Run every word the audience will see
   or hear through the `sepia` skill, route "technical articles": the `NOTES` and every on-slide
   string (headings, captions, labels, chips, table headers, code comments).
   - Operation `refactor` on a draft (`write` if the words don't exist yet), two-stage: print the
     stage-1 defect report to the user, then fix every finding in the deck file.
   - Also check what sepia doesn't: every name on a slide (a variable, an abbreviation, a column
     header) is defined on that slide or an earlier one before it is used. `high`, `cur`, `low` on a
     slide with nothing saying what they are is a defect.
   - Any later edit to notes or on-slide text goes through this gate again before the next build,
     for the strings that changed.
   - If sepia isn't installed, say so to the user and apply `references/content.md` § Words by hand
     as the review; don't skip the step.
5. **Check.** `python scripts/deck.py check decks/topic.py`. Fix every problem it reports, except
   the known false positives listed in `references/manimgx.md`. Then **open the storyboard PNGs**
   (`out/Topic/storyboard/`) and look for what inspect misses:
   - diagrams too small for their slot (use `grow=True`);
   - cramped captions;
   - text in unreadable colours;
   - labels off their shared baseline;
   - slides that say two things.

   Repeat until both are clean.
6. **Build and present.** Only after step 4's review is done.
   - `python scripts/deck.py build decks/topic.py` writes the live deck to `out/Topic/`.
   - `python scripts/deck.py serve` prints its URL. Open it in Chrome or Edge 113+.
   - Keys: →, Space or left click next, ← back, F full screen, B black, Shift+P presenter window
     with notes and timer, digits then Enter to jump, PageDown to the end of the slide. `#7` in
     the URL opens slide 7 at its end, `#7.2` at its second step. Nothing advances on its own.
   - Add `--video` (and `--pdf`) for an MP4 player page and a handout, as the offline fallback. See
     `references/player.md`.
7. **Keep the project clean.** Everything generated lives under `out/<Scene>/`, and `check`
   rebuilds the storyboards each run. Don't leave renders, storyboards or caches beside the deck
   files.

## What to hand back

Give the user the URL from `serve` (or the path to `out/Topic/`), and the sepia stage-1 report
from step 4 with what changed for each finding. List the slides with a line each,
and say which numbers were measured and how. Name anything you couldn't verify.

## Files

- `lib/slidekit.py`: the theme, slots and components. The docstrings are the reference.
- `scripts/deck.py`: the `new`, `check`, `build` and `serve` commands.
- `player/`: the live WebGPU player (`index.html`, `present.js`). `build` copies them.
- `examples/segment_tree.py` and `measure_segment_tree.py`: a complete deck, traced and measured.
- `references/`:
  - `slidekit.md`: the components and when to use each.
  - `manimgx.md`: API differences from Manim CE, pitfalls and inspect's false positives.
  - `content.md`: grounding numbers, traces and writing the narration.
  - `player.md`: the live player, its limits and the video fallback.
