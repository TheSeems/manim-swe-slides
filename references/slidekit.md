# slidekit components

`from slidekit import *` brings in all of `manimgx` plus what's below. The frame is 14.22 × 8 units,
with the origin at its centre.

## Slots

| Call | Places | Notes |
|---|---|---|
| `title(text, sub=None)` | centre | Title slide only. Pose the problem; the topic can be the subtitle. |
| `heading(text)` | top left | One line, bold, fitted to the safe width. Make it a claim ("Prefix sums: fast to read, slow to change"), not a label ("Prefix sums"). |
| `body(m, grow=False, y=None)` | middle | Fits m into the body slot and centres it. `grow=True` also scales a small diagram up, at most 1.6×, leaving room for a caption. Use it for trees, tables and code. |
| `caption(text)` / `caption_mob(m)` | bottom | One dim line: the takeaway or the measurement's source. |

Geometry constants: `SAFE_LEFT/RIGHT` (±6.6), `SAFE_TOP/BOTTOM` (±3.55), `BODY_TOP` (2.6),
`BODY_BOTTOM` (−2.75), `BODY_W`, `BODY_H`, `BODY_CENTER`. Place things relative to these, never at
raw coordinates. One exception: a legend can sit at the heading's height, right-aligned to
`SAFE_RIGHT` (see the query slide in the example).

## Type

- **Fonts:** IBM Plex Sans for prose and Iosevka for code and numbers, both SIL OFL, in
  `lib/fonts`. slidekit registers that folder, and `deck.py build` ships the files to the player.
- **Iosevka subset:** Latin, punctuation, arrows, maths and box drawing, and **without ligatures or
  contextual alternates**, so `!=`, `->` and Postgres's `<->` render as typed, in `Text` and `Code`
  alike.
- **Switching fonts:** `use_fonts(sans, mono)` changes them. To ship another font, put its .ttf
  (OFL or similar) in `lib/fonts`. A system font name works natively but falls back to serif in
  the browser.

## Text

- `mono(s, size=26, color)`: code, identifiers, numbers.
- `sans(s, size=30, color, weight)`: prose.
- `bullets(*lines)`: three or four at most. The dots are shapes, because a text dash trips the
  small-text check.

`MIN_SIZE` (18) is the smallest size to use. Anything smaller is unreadable on a projector and
inspect flags it.

## Shapes

- `chip(m, color)` puts m on a tinted rounded box; `[0]` is the box and `[1]` is m. Put a multi-line
  label inside one chip, like the value over range in the example's tree nodes, rather than under
  it, so edges and outlines don't cross the text.
- `chip_row_item(t, color, row)` makes chips that share one height and one text baseline across a
  row (actor heads, column headers).
- `outline(m, color)` is a highlight frame: `Create` it, and `FadeOut` it later.
- `arrow(a, b)`.

## Data structures

- **`Cells(values, stroke=BLUE, index=True, index_from=0)`**: an array as a row of equal boxes with
  indices under them. Access with `row.cell(i)`, `row.box(i)`, `row.val(i)`, `row.idx(i)` and
  `row.span(lo, hi)`. Change a value with `set_value(row.cell(i), v, size, color)`, a short-number
  Transform.
- **`Tree(root, children, make, level_gap, sibling_gap)`**: a tidy top-down tree. Spacing respects
  node widths and children stay in the order given. Use `tree.node[k]`, `tree.edge[(p, c)]`,
  `tree.keys` (pre-order), `tree.depth[k]` and `tree.level(d)`. Use it for B-trees, heaps, segment
  trees, tries and query plans (EXPLAIN nodes). The built-in `Graph(layout="tree")` reverses
  children and ignores widths.
- **`table(rows, header, col_colors)`**: ManimGX `Table` with mono cells and columns sized by their
  contents. `t.add_highlighted_cell((r, c), color, fill_opacity)` is 1-based, and the header is row 1.
- **`hbars([(label, value, color), ...], width)`**: horizontal bars scaled to the largest value,
  with labels right-aligned and values at the bar ends. Use it for sizes, latencies and counts.
  `BarChart` is vertical only.
- **`Sequence(actors, rows)`**: a message-sequence diagram. `seq.message(a, b, text, color)` returns
  `VGroup(arrow, label)` on the next row, for you to animate (`GrowArrow(m[0]), FadeIn(m[1])`). Use
  it for protocols, request paths, replication and two-phase commit.
- **`code(src, language)`**: highlighted code on a dark panel. Keep comments out, because the only
  style's comment colour is unreadable; explain beside the code instead.

## Motion

Prefer these to plain fades. They are what makes a deck look made rather than generated.

| Call | Use for |
|---|---|
| `self.fourier_write(mob, terms=18, run_time=3)` | Epicycles (rotating Fourier vectors) trace every glyph contour, then the solid text fades in. Use it for the title, once per deck. Each contour costs Python time per frame, which is about real time in the browser. |
| `Write(text)` | Outlines drawn, then filled. Subtitles and short labels. |
| `grow_tree(tree)` | Top-down: each node grows out of its parent's bottom and each edge is drawn from the parent. |
| `grow_tree(tree, upward=True)` | Leaves first, then each parent grows out of its children: builds, bottom-up merges, B-tree splits. |
| `traverse(tree, [a, b, ...], color)` | A pulse of light runs down the edges along a path: a descent, a lookup, one recursion step (`[k // 2, k]`). |
| `morph(a, b)` | `TransformMatchingShapes`: shared glyphs fly to their new places and the rest fade. Use it to substitute numbers into a formula. |
| `self.clear(shift=LEFT)` | A page turn: everything slides out as it fades. |
| `set_value(cell, v)` | A number in a cell changes in place. |

ManimGX also has `DrawBorderThenFill`, `ShowPassingFlash`, `Circumscribe`, `Indicate`, `Wiggle`,
`SpiralIn`, `GrowFromPoint`, `TracedPath`, `ValueTracker` and `always_redraw` for your own effects.
When you scale a diagram (`grow=True`), make replacement text with `.match_height(old)`, or it comes
out at the unscaled size.

## Arrangement

- `columns(*mobs, buff, aligned_edge=UP)` puts panels side by side.
- `stack(*mobs, buff, aligned_edge=LEFT)` stacks them.
- `labeled(label, m, direction)` puts a small label beside m.
- `fit(m, width, height)` only ever scales down.

## Deck

`class Topic(Deck)` takes:
- `NOTES = {key: "what the speaker says"}`;
- `self.slide(key)`, which starts a section with that key's notes, whitespace collapsed;
- `self.step()`, which stops there until the next click: what follows is the slide's next step.
  It starts a section named `key.2`, `key.3`, ... (`STEP_SEP`), so slide keys can't contain a dot.
  The player groups the steps into one slide for its counter, the presenter window and PageDown;
  the notes stay the slide's;
- `self.clear(*keep)`, which fades out everything else;
- `self.swap(old, new)`, which cross-fades two texts.

Change a heading with `swap`, never `Transform`: Transform between different strings looks garbled
half-way through.

## Colours

`BG FG DIM GRID CODE_BG BLUE PURPLE AMBER GREEN RED`, and `PALETTE` for categorical series. Keep
each colour's meaning fixed across a deck. In the example, amber means "looking at", green "used or
correct", and red "wrong, skipped or written".
