# ManimGX notes

ManimGX (https://manimgx.academa.ai/) is a Rust/wgpu engine with Manim Community's Python API. It
also has its own agent skill in the upstream repo, which is the reference for the API at large. This
file lists only what decks run into. Checked against manimgx 0.1.1.

## Install and run

- Python 3.13+. Installing it next to `manim` (Community) breaks both, so use a separate venv.
- `manimgx inspect FILE SCENE [-t 1.5,end] [-o out.png]` draws annotated storyboards and runs the
  layout checks without video. Exit 0 means clean, 1 means layout problems.
- `manimgx render` writes an MP4 and a storyboard. `manimgx present -o x.mp4 --no-open [--pdf]`
  writes the MP4 and a player page. `deck.py` wraps all three and writes under `out/`.
- `Scene().render()` in Python runs the scene without drawing and returns the film, with its
  sections and frame numbers. `deck.py build` uses it to time the slides.
- On Windows, `manimgx --help` can crash on a cp1252 console. `deck.py` sets
  `PYTHONIOENCODING=utf-8`.

## API differences that bite

- **Sections and notes:** `self.next_section(name, notes="...")`. Each section is a slide.
- **Text:**
  - Submobjects are glyphs, and spaces have none, so `text[i]` is not the i-th character.
  - Leading and trailing spaces are dropped. Use `arrange(buff=...)` for gaps.
- **Fonts:**
  - Natively, system fonts work.
  - In the browser (Pyodide) only the bundled ones exist (Noto Sans, DejaVu Sans Mono, New Computer
    Modern) plus whatever is placed in the filesystem.
  - An unknown font falls back silently to the serif.
  - `Text(..., font_paths=[...])` exists, but `Code` doesn't take it. slidekit therefore prepends
    `lib/fonts` to `manimgx.drawing.typesetting.FONTS`, which is internal. If that breaks in a later
    version, slidekit falls back to the bundled fonts.
  - Variable fonts work, including bold.
  - Contextual alternates (`calt`) aren't turned off by `disable_ligatures=True`; Typst needs
    `typst_preamble="#set text(features: (calt: 0))"`. The shipped Iosevka has neither feature.
- **TransformFromCopy in a LaggedStart:** the targets of animations that haven't started yet are
  already on screen at their final places. Use `ReplacementTransform(src.copy(), target)`, which
  shows each target only as its copy arrives.
- **TransformMatchingShapes:** `fade_transform_mismatches=True` raises a `zip()` ValueError in
  0.1.1. Use the default, which fades mismatches out and in.
- **Code:**
  - `formatter_style` must be `"vim"`; anything else raises KeyError.
  - Typst does the highlighting, and `language` takes names like `"sql"` and `"python"`.
  - The comment colour is dark blue, which is unreadable on a dark background.
  - `background_config={"fill_color", "stroke_width", "corner_radius", "buff"}` styles the panel.
  - `paragraph_config={"font", "font_size"}` sets the text.
- `SurroundingRectangle(m, buff=(x, y))` accepts a tuple.
- `self.mobjects` is the on-screen list; copy it before iterating while removing
  (`list(self.mobjects)`).
- **Text morphs:** `Transform` between different strings garbles the glyphs half-way. Cross-fade
  instead (`Deck.swap`). For short numbers in a cell, a Transform is fine.
- **Built-ins with caveats:**
  - `Graph(layout="tree")` reverses children and ignores node widths; use `slidekit.Tree`.
  - `BarChart` is vertical, with serif labels; use `slidekit.hbars`.
- **Not available in the browser yet:** boolean shapes (`Union`, `Intersection`, …) and CJK text.
  Avoid them if the deck will be presented live.

## Inspect: what it catches, what it doesn't

It catches text overlapping text, content cut off at the frame edge, lines and shape edges running
through text, and text under about 12–16 px tall at 1080p. Each problem names the Python variable
and the source line.

**False positives** (leave them, and say so in your report):
- Punctuation glyphs read as small text: `'` `-` `…` `.`. A lone `-` token or an ellipsis between
  boxes trips it.
- A strike-through line you drew on purpose across a word.

**It misses** (look at the storyboards for these):
- diagrams that are too small for their slot;
- cramped but non-touching spacing;
- unreadable colour pairs;
- labels whose baselines differ;
- slides with two ideas;
- anything between sampled moments (pass `-t` for mid-animation frames).

## Layout lessons from real decks

- Labels hand-placed with `next_to` above narrow coloured boxes overlap each other. Size the boxes
  from the text (`table`, `Cells`) or align headers on a shared baseline (`chip_row_item`).
- Labels under tree nodes get crossed by edges and outlines; put them inside the node's chip.
- An outline's buff can reach the index labels under a row; slidekit leaves 0.22 below the cells
  for that reason.
- Inspecting mid-animation (`-t`) flags half-grown nodes as tiny text and crossed lines. Judge
  layout at the ends of plays (the default sampling), and use `-t` frames only to look at motion.
- A legend at the top right shares the heading's line; check the heading is short enough.
- Fade out everything from the previous slide (`self.clear()`); leftovers from an earlier slide are
  the most common overlap.
