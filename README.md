# manim-swe-slides

A Claude Code skill for animated slide decks about software internals: data structures,
algorithms, indexes, query plans, protocols and storage layouts. A deck is written in
[ManimGX](https://manimgx.academa.ai/) and presented live in Chrome or Edge, where WebGPU draws it
at the screen's resolution.

`examples/segment_tree.py` is a complete deck: ten slides on range sums with updates, from the
naive scan to a segment tree.

## What it adds to ManimGX

ManimGX already renders, splits a scene into slides (`manimgx present`), checks layout
(`manimgx inspect`) and ships a browser player. The upstream ManimGX agent skill covers its API.
This skill adds:

- **A component library for engineering diagrams** (`lib/slidekit.py`):
  - `Cells` for arrays with indices;
  - `Tree` for tidy trees that respect node widths;
  - `table` for result sets;
  - `Sequence` for message diagrams;
  - `hbars` for sizes and latencies;
  - `code` for highlighted code;
  - fixed slots for heading, body and caption.
- **Motion:**
  - an epicycle (Fourier) title write;
  - trees that grow out of their parents or up out of their children;
  - a pulse that runs down the edges a search follows;
  - equations whose glyphs fly into the substituted numbers;
  - page-turn transitions.
- **Rules for engineering audiences:**
  - animations replay the trace of a real implementation in the deck, not hand-placed steps;
  - every number comes from code that was run;
  - `inspect` must pass before a deck is done;
  - notes and on-slide text pass a mandatory `sepia` review before the deck is checked or built,
    and every name on a slide is defined before it's used.
- **Type:** IBM Plex Sans and Iosevka, with Iosevka subset so that `!=`, `->` and `<->` render as
  typed. Both are shipped to the browser so live and native renders match.
- **A slide layer for the live player** (`player/`):
  - stops at each section;
  - presenter window with notes and a timer;
  - deep links to a slide;
  - an MP4 fallback without WebGPU.

## Use

Needs Python 3.13+ in its own venv (ManimGX conflicts with Manim Community).

```
python -m venv .venv-gx && .venv-gx/Scripts/pip install manimgx
python scripts/deck.py new decks/topic.py Topic     # stub
python scripts/deck.py check decks/topic.py        # layout check -> out/Topic/storyboard/
python scripts/deck.py build decks/topic.py        # live deck  -> out/Topic/  (--video, --pdf)
python scripts/deck.py serve                       # prints http://localhost:8765/Topic/
```

Keys in the live deck: →, Space or left click next step, PageDown end of slide, ← back, F full screen,
B black, Shift+P presenter window. `self.step()` splits a slide into clicks.

To install it as a skill, put this folder (or a link to it) at `~/.claude/skills/manim-swe-slides`.
`SKILL.md` is the entry point; `references/` holds the details.

## Licenses

Code: MIT. Fonts: SIL OFL 1.1.
- IBM Plex Sans is © IBM, shipped unmodified.
- Iosevka is © Renzhi Li, subset to Latin, punctuation, arrows and maths, with ligatures and
  contextual alternates removed.

The live player loads `manimgx` (MIT) from jsdelivr and PyPI.
