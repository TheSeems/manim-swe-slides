"""slidekit: layout helpers for ManimGX slide decks.

The frame is 14.22 x 8 units with the origin at its centre. Everything a slide shows
stays inside SAFE. A slide has three slots, filled in this order:

    heading   top left, one line              heading("...")
    body      the middle, everything else     body(mob)   (fits and centres)
    caption   bottom centre, one dim line     caption("...")

Fill slots instead of placing raw coordinates; when you must place by hand, place
relative to BODY_TOP / BODY_BOTTOM / SAFE_LEFT / SAFE_RIGHT.

Fonts: IBM Plex Sans (prose) and Iosevka (code, numbers; Regular and Bold, subset to
Latin, punctuation, arrows, maths and box drawing), both SIL OFL, shipped in lib/fonts. Natively they load from there; in the browser the player copies them into
Pyodide's filesystem first. use_fonts("Noto Sans", "DejaVu Sans Mono") switches to the
fonts ManimGX bundles. A system font works natively but not in the live player.

Motion (3Blue1Brown style, see the "motion" section): Write, fourier_write, grow_tree,
traverse, morph, and Deck.clear(shift=LEFT) as a slide-out transition.

    from slidekit import *

    class MyDeck(Deck):
        NOTES = {"intro": "What the speaker says on this slide."}

        def construct(self):
            self.slide("intro")
            h = heading("Range sums on an array that keeps changing")
            row = body(cells([5, 8, 6, 3]))
            self.play(FadeIn(h), FadeIn(row))
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
from textwrap import dedent

from manimgx import *

# ------------------------------------------------------------------ theme

BG = "#15171c"
FG = "#e6e6e6"
DIM = "#6b7280"
GRID = "#3a3f4b"
CODE_BG = "#1f2229"
BLUE = "#6cb6ff"
PURPLE = "#c792ea"
AMBER = "#f2b84b"
GREEN = "#7fd18b"
RED = "#ef6b73"
PALETTE = [BLUE, PURPLE, AMBER, GREEN, RED]

SANS = "IBM Plex Sans"
MONO = "Iosevka"
# Natively: lib/fonts. In the browser (Pyodide reports "emscripten") the player writes the
# files to /home/pyodide/deckfonts before the deck runs.
FONT_DIR = _Path("/home/pyodide/deckfonts") if _sys.platform == "emscripten" else _Path(__file__).with_name("fonts")


def use_fonts(sans, mono):
    """Switch the deck's fonts, e.g. use_fonts("Noto Sans", "DejaVu Sans Mono") for the
    ones ManimGX bundles. Call it at the top of the deck file, before building anything."""
    global SANS, MONO
    SANS, MONO = sans, mono


def _register_fonts():
    # ManimGX looks fonts up in typesetting.FONTS, an internal list of folders; Code has no
    # font_paths argument, so the folder goes in front of that list. If a later ManimGX
    # renames it, fall back to the bundled fonts rather than to a serif.
    try:
        import manimgx.drawing.typesetting as ts

        if FONT_DIR.is_dir() and str(FONT_DIR) not in ts.FONTS:
            ts.FONTS = (str(FONT_DIR), *ts.FONTS)
        return FONT_DIR.is_dir()
    except Exception:
        return False


if not _register_fonts():
    use_fonts("Noto Sans", "DejaVu Sans Mono")

config.background_color = BG

# ------------------------------------------------------------------ geometry

FRAME_W, FRAME_H = config.frame_width, config.frame_height  # 14.22 x 8
SAFE_LEFT, SAFE_RIGHT = -6.6, 6.6
SAFE_TOP, SAFE_BOTTOM = 3.55, -3.55
HEADING_SIZE = 40
BODY_TOP = 2.6  # the heading sits above this line
BODY_BOTTOM = -2.75  # the caption sits below this line
CAPTION_Y = -3.2
BODY_W = SAFE_RIGHT - SAFE_LEFT
BODY_H = BODY_TOP - BODY_BOTTOM
BODY_CENTER = np.array([0.0, (BODY_TOP + BODY_BOTTOM) / 2, 0.0])

# Smallest font size that stays readable on a projector (and that inspect accepts).
MIN_SIZE = 18

# ------------------------------------------------------------------ text


def mono(s, size=26, color=FG, **kw) -> Text:
    """Code, identifiers, numbers. Operators render as typed: lib/fonts/Iosevka is subset
    without its ligature and contextual-alternate features (Iosevka would otherwise draw
    != as ≠ and Postgres's <-> as one long arrow), in Text and Code alike."""
    return Text(str(s), font=MONO, font_size=size, color=color, disable_ligatures=True, **kw)


def sans(s, size=30, color=FG, weight=NORMAL, **kw) -> Text:
    """Prose."""
    return Text(str(s), font=SANS, font_size=size, color=color, weight=weight, **kw)


def heading(s, size=HEADING_SIZE, color=FG) -> Text:
    """The slide's one-line heading, top left of the safe area."""
    t = fit(sans(s, size, color, weight=BOLD), width=BODY_W)
    t.move_to([SAFE_LEFT + t.width / 2, SAFE_TOP - t.height / 2, 0])
    return t


def title(s, sub=None, size=56) -> VGroup:
    """A title slide: a big line and an optional dim subtitle, centred."""
    parts = [fit(sans(s, size, weight=BOLD), width=BODY_W)]
    if sub:
        parts.append(fit(sans(sub, 30, DIM), width=BODY_W))
    return VGroup(*parts).arrange(DOWN, buff=0.45).move_to(ORIGIN)


def caption(s, size=26, color=DIM) -> Text:
    """One line under the body. Use mono() content via caption_mob() instead."""
    return caption_mob(sans(s, size, color))


def caption_mob(m):
    fit(m, width=BODY_W)
    return m.move_to([0, CAPTION_Y, 0])


def bullets(*lines, size=30, color=FG, buff=0.32, mark=DIM) -> VGroup:
    """Left-aligned lines, each after a dot (a shape: a text dash is too small for inspect).
    Keep it to three or four."""
    rows = []
    for line in lines:
        item = line if isinstance(line, Mobject) else sans(line, size, color)
        dot = Dot(radius=0.06, color=mark).next_to(item, LEFT, buff=0.25)
        rows.append(VGroup(dot, item))
    return VGroup(*rows).arrange(DOWN, buff=buff, aligned_edge=LEFT)


# ------------------------------------------------------------------ fitting


def fit(m, width=None, height=None):
    """Scale m down (never up) so it fits width x height."""
    if width is not None and m.width > width:
        m.scale_to_fit_width(width)
    if height is not None and m.height > height:
        m.scale_to_fit_height(height)
    return m


def body(m, width=BODY_W, height=BODY_H, y=None, grow=False, max_scale=1.6):
    """Fit m into the body slot and centre it there (or at height y).

    grow=True also scales a small diagram up (at most max_scale) until it fills the slot:
    use it for trees, tables and code, which otherwise sit small in the middle."""
    if grow:
        s = min(width / m.width, (height - 0.3) / m.height, max_scale)  # room for a caption
        if s > 1:
            m.scale(s)
    fit(m, width, height)
    m.move_to(BODY_CENTER)
    if y is not None:
        m.set_y(y)
    return m


# ------------------------------------------------------------------ shapes


def chip(m, color=BLUE, fill=0.14, buff=(0.18, 0.1), radius=0.08, stroke=2) -> VGroup:
    """m on a tinted rounded box. The box is [0], the content [1]."""
    box = SurroundingRectangle(m, buff=buff, corner_radius=radius)
    box.set_stroke(color, stroke).set_fill(color, fill)
    return VGroup(box, m)


def chip_row_item(t, color, row, pad=(0.18, 0.1), fill=0.14) -> VGroup:
    """A chip for t that matches every other chip made from the same row of texts: one box
    height for all, and the texts on one baseline (the first glyph's bottom), so a row of
    labels like "client" and "server" doesn't wobble. Breaks if a text starts with a
    descender (g, j, p, q, y)."""
    h = max(x.height for x in row) + 2 * pad[1]
    tallest = max(row, key=lambda x: x.height)
    box = RoundedRectangle(corner_radius=0.08, width=t.width + 2 * pad[0], height=h)
    box.set_stroke(color, 2).set_fill(color, fill)
    # where the tallest text's baseline sits when it is centred in a box of this height
    base = -tallest.height / 2 + (tallest[0].get_bottom()[1] - tallest.get_bottom()[1])
    t.move_to(box)
    t.shift(UP * (base - t[0].get_bottom()[1]))
    return VGroup(box, t)


def outline(m, color=AMBER, buff=0.07, stroke=3) -> SurroundingRectangle:
    """A highlight frame around m (draw it, then FadeOut it)."""
    return SurroundingRectangle(m, color=color, buff=buff, corner_radius=0.06, stroke_width=stroke)


def arrow(a, b, color=DIM, buff=0.1, stroke=2.5) -> Arrow:
    return Arrow(a, b, buff=buff, color=color, stroke_width=stroke, max_tip_length_to_length_ratio=0.15)


# ------------------------------------------------------------------ arrays


class Cells(VGroup):
    """A row of equal-width boxed values, optionally with index labels under them.

    row.box(i), row.val(i), row.idx(i); row.cell(i) is VGroup(box, val).
    """

    def __init__(self, values, size=28, color=FG, stroke=BLUE, fill=0.08, pad=(0.3, 0.18),
                 width=None, index=True, index_from=0, index_size=MIN_SIZE):
        texts = [mono(v, size, color) for v in values]
        w = width or max(t.width for t in texts) + 2 * pad[0]
        h = max(t.height for t in texts) + 2 * pad[1]
        h = max(h, 0.55)
        cells = []
        for t in texts:
            r = Rectangle(width=w, height=h).set_stroke(stroke, 1.5).set_fill(stroke, fill)
            cells.append(VGroup(r, t.move_to(r)))
        self.cells = VGroup(*cells).arrange(RIGHT, buff=0)
        parts = [self.cells]
        self.idx_labels = VGroup()
        if index:
            self.idx_labels = VGroup(*[mono(i + index_from, index_size, DIM).next_to(c, DOWN, buff=0.22)
                                       for i, c in enumerate(cells)])
            parts.append(self.idx_labels)
        super().__init__(*parts)

    def cell(self, i):
        return self.cells[i]

    def box(self, i):
        return self.cells[i][0]

    def val(self, i):
        return self.cells[i][1]

    def idx(self, i):
        return self.idx_labels[i]

    def span(self, lo, hi):
        """VGroup of cells lo..hi inclusive."""
        return VGroup(*[self.cells[i] for i in range(lo, hi + 1)])


def cells(values, **kw) -> Cells:
    return Cells(values, **kw)


def set_value(cell, value, size=28, color=FG):
    """Animation: the number in a cell (VGroup(box, text)) becomes value. The text object
    stays the same one, so the cell's group keeps working. Fine for short numbers; for
    words use Deck.swap (Transform between strings looks garbled half-way)."""
    return Transform(cell[1], mono(value, size, color).move_to(cell[0]))


# ------------------------------------------------------------------ tables and bars


def table(rows, header=None, col_colors=None, size=24, tint=0.14, h_buff=0.5, v_buff=0.24) -> Table:
    """A table sized by its contents. rows: list of lists of str. Colours tint whole columns.

    t.get_entries((r, c)) is 1-based and counts the header row as row 1.
    """
    cols = len(rows[0])
    colors = col_colors or [FG] * cols
    t = Table(
        [[str(v) for v in r] for r in rows],
        col_labels=[mono(h, size, colors[c] if col_colors else DIM, weight=BOLD) for c, h in enumerate(header)]
        if header else None,
        element_to_mobject=lambda s: mono(s, size),
        h_buff=h_buff, v_buff=v_buff,
        include_outer_lines=True,
        line_config={"stroke_width": 1.5, "color": GRID},
    )
    if col_colors:
        first = 2 if header else 1
        for r in range(first, first + len(rows)):
            for c in range(1, cols + 1):
                t.add_highlighted_cell((r, c), color=colors[c - 1], fill_opacity=tint)
    return t


def hbars(items, width=7.0, label_size=24, value_size=24, bar_h=0.42, gap=0.28, fmt=str) -> VGroup:
    """Horizontal bars: items = [(label, value, color), ...], scaled to the largest value.

    Each row is VGroup(label, bar, value_text). A tiny value still gets a visible sliver.
    """
    top = max(v for _, v, _ in items) or 1
    labels = [sans(lbl, label_size) for lbl, _, _ in items]
    lw = max(lbl.width for lbl in labels)
    rows = []
    for lbl, (_, v, color) in zip(labels, items):
        bar = Rectangle(width=max(width * v / top, 0.04), height=bar_h).set_stroke(width=0).set_fill(color, 0.85)
        val = mono(fmt(v), value_size, color)
        rows.append(VGroup(lbl, bar, val))
    for i, (lbl, bar, val) in enumerate(rows):
        y = -i * (bar_h + gap)
        lbl.move_to([lw - lbl.width / 2, y, 0])
        bar.move_to([lw + 0.3 + bar.width / 2, y, 0])
        val.next_to(bar, RIGHT, buff=0.2)
    return VGroup(*rows).move_to(ORIGIN)


# ------------------------------------------------------------------ trees


class Tree(VGroup):
    """A tidy top-down tree whose spacing respects node widths.

    root: any hashable key; children(key) -> list of keys (in display order);
    make(key) -> Mobject for that node. Edges are drawn first, nodes on top, and join
    the nodes' bottom and top edges, so keep labels inside a node (a chip with two
    lines), not under it: an edge would run through a label below its node.

    tree.node[key], tree.edge[(parent, child)], tree.keys (pre-order), tree.depth[key].
    """

    def __init__(self, root, children, make, level_gap=1.2, sibling_gap=0.3, edge_color=GRID, edge_width=2):
        self.node, self.edge, self.depth, self.keys = {}, {}, {}, []
        width = {}

        def measure(k, d):
            self.keys.append(k)
            self.depth[k] = d
            self.node[k] = make(k)
            kids = children(k)
            for c in kids:
                measure(c, d + 1)
            span = sum(width[c] for c in kids) + sibling_gap * max(len(kids) - 1, 0)
            width[k] = max(self.node[k].width, span)

        measure(root, 0)

        def place(k, left):
            kids = children(k)
            if kids:
                span = sum(width[c] for c in kids) + sibling_gap * (len(kids) - 1)
                x = left + (width[k] - span) / 2
                for c in kids:
                    place(c, x)
                    x += width[c] + sibling_gap
                cx = (self.node[kids[0]].get_x() + self.node[kids[-1]].get_x()) / 2
            else:
                cx = left + width[k] / 2
            self.node[k].move_to([cx, -self.depth[k] * level_gap, 0])

        place(root, 0)
        for k in self.keys:
            for c in children(k):
                a, b = self.node[k], self.node[c]
                self.edge[(k, c)] = Line(a.get_bottom(), b.get_top(), buff=0.05, stroke_width=edge_width, color=edge_color)
        self.edges = VGroup(*self.edge.values())
        self.nodes = VGroup(*[self.node[k] for k in self.keys])
        super().__init__(self.edges, self.nodes)
        self.move_to(ORIGIN)

    def level(self, d):
        return VGroup(*[self.node[k] for k in self.keys if self.depth[k] == d])

    def levels(self):
        return max(self.depth.values()) + 1


# ------------------------------------------------------------------ sequence diagrams


class Sequence(VGroup):
    """A message-sequence diagram: actors across the top, a dashed lifeline under each.

        seq = body(Sequence(["client", "server"], rows=3))
        self.play(FadeIn(seq))
        m = seq.message("client", "server", "SYN seq=0")   # the next row; not added yet
        self.play(GrowArrow(m[0]), FadeIn(m[1]))

    Messages are placed from the actors' current positions, so move the diagram first.
    A label sits above its arrow, centred: between non-adjacent actors it would cross the
    middle lifeline, so keep such messages short or use seq.message(..., at=0.25) to slide
    the label toward the sender.
    """

    def __init__(self, actors, rows=5, gap=3.2, row_gap=0.75, size=26, colors=None):
        colors = colors or [PALETTE[i % len(PALETTE)] for i in range(len(actors))]
        texts = [sans(a, size) for a in actors]
        self.heads = {}
        for i, (a, t) in enumerate(zip(actors, texts)):
            self.heads[a] = chip_row_item(t, colors[i], texts)
            self.heads[a].set_x((i - (len(actors) - 1) / 2) * gap)
        heads = VGroup(*self.heads.values())
        self.row_gap, self.rows, self.used = row_gap, rows, 0
        bottom = heads.get_bottom()[1] - (rows + 0.4) * row_gap
        self.lines = {a: DashedLine(h.get_bottom(), [h.get_x(), bottom, 0], color=DIM, stroke_width=2)
                      for a, h in self.heads.items()}
        super().__init__(VGroup(*self.lines.values()), heads)

    def message(self, a, b, text, color=FG, size=22, at=0.5) -> VGroup:
        """VGroup(arrow, label) on the next free row, from actor a to actor b."""
        self.used += 1
        top = min(h.get_bottom()[1] for h in self.heads.values())
        y = top - self.used * self.row_gap
        xa, xb = self.heads[a].get_x(), self.heads[b].get_x()
        arr = Arrow([xa, y, 0], [xb, y, 0], buff=0.06, color=color, stroke_width=3,
                    max_tip_length_to_length_ratio=0.08)
        lbl = mono(text, size, color)
        lbl.move_to([xa + (xb - xa) * at, y + lbl.height / 2 + 0.1, 0])
        return VGroup(arr, lbl)


# ------------------------------------------------------------------ arrangement


def columns(*mobs, buff=0.8, aligned_edge=UP) -> VGroup:
    """Side-by-side panels, tops aligned."""
    return VGroup(*mobs).arrange(RIGHT, buff=buff, aligned_edge=aligned_edge)


def stack(*mobs, buff=0.35, aligned_edge=LEFT) -> VGroup:
    return VGroup(*mobs).arrange(DOWN, buff=buff, aligned_edge=aligned_edge)


def labeled(label, m, direction=UP, buff=0.18, size=22, color=DIM) -> VGroup:
    """m with a small label beside it; the label is [0]."""
    lbl = label if isinstance(label, Mobject) else sans(label, size, color)
    lbl.next_to(m, direction, buff=buff)
    return VGroup(lbl, m)


def code(src, language="python", size=22) -> Code:
    """A highlighted code block. Typst highlights it; formatter_style is only "vim", whose
    comment colour (dark blue) is unreadable on the dark background: keep comments out and
    explain beside the code instead."""
    return Code(code_string=dedent(src).strip("\n"), language=language, formatter_style="vim",
                background="rectangle", add_line_numbers=False,
                background_config={"fill_color": CODE_BG, "stroke_width": 0, "corner_radius": 0.12, "buff": 0.3},
                paragraph_config={"font": MONO, "font_size": size, "disable_ligatures": True})


# ------------------------------------------------------------------ motion
#
# Built-ins worth knowing first: Write(text) draws each glyph's outline and then fills it
# (the 3Blue1Brown text entrance); DrawBorderThenFill for shapes; TransformMatchingShapes
# moves matching glyphs to their new places; ShowPassingFlash runs a highlight along a path;
# GrowFromPoint, SpiralIn, Circumscribe, Indicate, Wiggle.


def grow_tree(tree, upward=False, level_time=0.55, lag=0.12):
    """A tree appearing one level at a time. Top-down, each node grows out of its parent and
    each edge is drawn from the parent. upward=True builds from the leaves: each parent grows
    out of the middle of its children (a segment tree's build, a B-tree's split upward)."""
    parent = {c: p for (p, c) in tree.edge}
    kids = {}
    for p, c in tree.edge:
        kids.setdefault(p, []).append(c)
    depths = range(tree.levels())
    steps = []
    for d in (reversed(depths) if upward else depths):
        lvl = [k for k in tree.keys if tree.depth[k] == d]
        anims = []
        for k in lvl:
            node = tree.node[k]
            if upward and k in kids:
                src = VGroup(*[tree.node[c] for c in kids[k]]).get_top()
                anims.append(GrowFromPoint(node, src))
                anims += [GrowFromPoint(tree.edge[(k, c)], tree.node[c].get_top()) for c in kids[k]]
            elif not upward and k in parent:
                anims.append(GrowFromPoint(node, tree.node[parent[k]].get_bottom()))
                anims.append(Create(tree.edge[(parent[k], k)]))
            else:
                anims.append(GrowFromCenter(node))
        steps.append(LaggedStart(*anims, lag_ratio=lag, run_time=level_time))
    return Succession(*steps)


def traverse(tree, keys, color=AMBER, width=7, time_width=0.6, step_time=0.35):
    """A pulse of light running down the edges between consecutive keys of a root-to-node
    path (e.g. a B-tree descent). Leaves nothing behind; outline the nodes separately."""
    flashes = []
    for a, b in zip(keys, keys[1:]):
        e = tree.edge.get((a, b))
        if e is not None:
            flashes.append(ShowPassingFlash(e.copy().set_stroke(color, width), time_width=time_width,
                                            run_time=step_time))
    return Succession(*flashes) if flashes else Wait(0.01)


def morph(a, b, run_time=1.0):
    """a becomes b: glyphs that appear in both fly to their new places, the rest cross-fade.
    The equation-rearranging move: "P[7] − P[2]"  →  "33 − 13"."""
    return TransformMatchingShapes(a, b, run_time=run_time)  # fade_transform_mismatches=True crashes in 0.1.1


def _contours(mob, samples):
    """Every closed outline in mob (one per glyph contour), sampled evenly as complex points."""
    out = []
    for part in mob.get_family():
        if not len(part.points):
            continue
        for sp in part.get_subpaths():
            if len(sp) < 4:
                continue
            v = VMobject()
            v.set_points(sp)
            pts = np.array([v.point_from_proportion(j / samples) for j in range(samples)])
            out.append(pts[:, 0] + 1j * pts[:, 1])
    return out


def _epicycle(z, n):
    """The n largest-wavelength Fourier terms of a closed path: (frequencies, coefficients)."""
    m = len(z)
    t = np.arange(m) / m
    freqs = [0] + [f for k in range(1, n) for f in (k, -k)][: n - 1]
    coefs = [np.mean(z * np.exp(-2j * np.pi * f * t)) for f in freqs]
    return np.array(freqs), np.array(coefs)


# ------------------------------------------------------------------ the scene


STEP_SEP = "."  # section "trace.3" is step 3 of slide "trace"; the player groups on it


class Deck(Scene):
    """A Scene whose sections are slides. NOTES maps a slide key to its speaker notes.

    self.slide(key) starts a slide; self.step() inside it adds a stop, so the next part waits
    for the presenter's click. Each step is its own section ("key.2", "key.3", ...) carrying the
    slide's notes; the player and presenter view count slides and show the step within one."""

    NOTES: dict[str, str] = {}

    def slide(self, key, notes=None):
        assert STEP_SEP not in key, f"slide keys can't contain {STEP_SEP!r}: {key}"
        text = notes if notes is not None else self.NOTES.get(key, "")
        self._key, self._step, self._notes = key, 1, " ".join(dedent(text).split())
        self.next_section(key, notes=self._notes)

    def step(self):
        """Stop here until the next click: what follows plays as the slide's next step."""
        self._step += 1
        self.next_section(f"{self._key}{STEP_SEP}{self._step}", notes=self._notes)

    def clear(self, *keep, run_time=0.5, shift=None):
        """Fade out everything on screen except keep. shift=LEFT slides it out as it fades:
        a page-turn between slides (pair it with FadeIn(..., shift=LEFT) on the next one)."""
        gone = [m for m in self.mobjects if m not in keep]
        if gone:
            kw = {"shift": shift * 1.5} if shift is not None else {}
            self.play(*[FadeOut(m, **kw) for m in gone], run_time=run_time)

    def fourier_write(self, mob, terms=24, run_time=3.0, samples=160, color=None, arms=True):
        """Draw mob's outline with spinning epicycles, one chain of `terms` rotating vectors per
        glyph contour, each tip tracing its contour, then fade the real mob in. The
        3Blue1Brown Fourier-series drawing, for a title or a symbol (keep it to one per deck:
        it's the signature move, and every contour costs a little Python each frame)."""
        color = color or BLUE
        systems = [_epicycle(z, terms) for z in _contours(mob, samples)]
        clock = ValueTracker(0)

        def chain(freqs, coefs):
            v = coefs * np.exp(2j * np.pi * freqs * clock.get_value())
            pts = np.cumsum(v)
            return np.array([[p.real, p.imag, 0.0] for p in pts])

        drawn = VGroup()
        for freqs, coefs in systems:
            tip = (lambda f=freqs, c=coefs: chain(f, c)[-1])
            drawn.add(TracedPath(tip, stroke_color=color, stroke_width=2.5))
            if arms:
                drawn.add(always_redraw(lambda f=freqs, c=coefs: VMobject().set_points_as_corners(chain(f, c))
                                        .set_stroke(FG, 1, opacity=0.45)))
        self.add(drawn)
        self.play(clock.animate.set_value(1), run_time=run_time, rate_func=linear)
        self.play(FadeIn(mob), FadeOut(drawn), run_time=0.6)
        self.remove(drawn)

    def swap(self, old, new, run_time=0.6):
        """Replace one text with another. Transform between different strings looks
        garbled half-way, so cross-fade instead."""
        self.play(FadeOut(old, shift=UP * 0.15), FadeIn(new, shift=UP * 0.15), run_time=run_time)
        return new
