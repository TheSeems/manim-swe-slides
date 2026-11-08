"""SegmentTree: range sums on an array that keeps changing.

python ../scripts/deck.py check segment_tree.py
python ../scripts/deck.py build segment_tree.py && python ../scripts/deck.py serve

Every number on the n = 8 slides is computed below by a real segment tree on A.
The n = 1,000,000 numbers come from examples/measure_segment_tree.py (seed 1,
50,000 random queries); its output is pasted into BIG.
"""

from slidekit import *

A = [5, 8, 6, 3, 2, 7, 2, 6]
Q = (2, 6)  # sum(a[2..6])
UPD = (5, 1)  # a[5] = 1
PREFIX_UPD = 1  # changing a[1] rewrites P[2..n]

# python measure_segment_tree.py
BIG = dict(n=1_000_000, levels=21, max_index=2_097_149, queries=50_000, max_visits=79, mean_visits=71.5)


# ------------------------------------------------------------------ the data structure


class SegTree:
    """Recursive segment tree for sums in the heap layout: node 1 is the root, node k's
    children are 2k and 2k + 1. Records what each query and update touches."""

    def __init__(self, a):
        self.n, self.sum, self.range = len(a), {}, {}
        self._build(1, 0, len(a) - 1, a)

    def _build(self, k, lo, hi, a):
        self.range[k] = (lo, hi)
        if lo == hi:
            self.sum[k] = a[lo]
        else:
            m = (lo + hi) // 2
            self.sum[k] = self._build(2 * k, lo, m, a) + self._build(2 * k + 1, m + 1, hi, a)
        return self.sum[k]

    def children(self, k):
        lo, hi = self.range[k]
        return [] if lo == hi else [2 * k, 2 * k + 1]

    def query(self, l, r, k=1, trace=None):
        """Returns (sum, trace); trace lists (node, "skip" | "use" | "split") in visit order."""
        trace = [] if trace is None else trace
        lo, hi = self.range[k]
        if r < lo or hi < l:
            trace.append((k, "skip"))
            return 0, trace
        if l <= lo and hi <= r:
            trace.append((k, "use"))
            return self.sum[k], trace
        trace.append((k, "split"))
        s = self.query(l, r, 2 * k, trace)[0] + self.query(l, r, 2 * k + 1, trace)[0]
        return s, trace

    def update(self, i, v):
        """a[i] = v. Returns the path from leaf to root as (node, new sum)."""
        k, path = 1, []
        while self.range[k][0] != self.range[k][1]:
            path.append(k)
            lo, hi = self.range[k]
            k = 2 * k if i <= (lo + hi) // 2 else 2 * k + 1
        self.sum[k] = v
        out = [(k, v)]
        for p in reversed(path):
            self.sum[p] = self.sum[2 * p] + self.sum[2 * p + 1]
            out.append((p, self.sum[p]))
        return out


PREFIX = [0]
for x in A:
    PREFIX.append(PREFIX[-1] + x)

KIND_COLOR = {"split": AMBER, "use": GREEN, "skip": RED}


def range_text(lo, hi):
    return str(lo) if lo == hi else f"{lo}..{hi}"


def seg_tree(st, label=None, value=None, gap=0.45):
    """The tree as a slidekit Tree. Each node is a chip holding two lines: the value
    (node[1][0]) over a small dim label, its range (node[1][1])."""

    def make(k):
        lo, hi = st.range[k]
        v = value(k) if value else st.sum[k]
        lines = VGroup(mono(v, 26), mono(label(k) if label else range_text(lo, hi), MIN_SIZE, DIM))
        return chip(lines.arrange(DOWN, buff=0.08), BLUE, buff=(0.16, 0.08))

    return Tree(1, st.children, make, level_gap=1.2, sibling_gap=gap)


# ------------------------------------------------------------------ the deck


class SegmentTree(Deck):
    NOTES = {
        "problem": """You have an array of numbers and two kinds of requests mixed together: what is
            the sum from index l to index r, and set index i to a new value. Both have to be fast,
            and the obvious ways each make one of them slow.""",
        "scan": f"""The plain way: keep the array and add up the range when asked. Setting a value
            is one write. A sum reads every value in the range, so on a million elements a wide
            query reads up to a million values.""",
        "prefix": f"""Prefix sums flip that. P of i is the sum of the first i values, so any range
            sum is two reads: P[{Q[1] + 1}] minus P[{Q[0]}]. But change a[{PREFIX_UPD}] and every
            prefix after it is wrong; here that is {len(A) - PREFIX_UPD} writes, on a million
            elements up to a million.""",
        "build": """A segment tree sits in between. The leaves are the array. Every node above holds
            the sum of its two children, so each node knows the sum of one contiguous range: the
            label under it. The root knows the whole array.""",
        "query": """To answer a range sum, start at the root. A node whose range sits completely
            inside the query hands over its stored sum and the walk stops there. A node completely
            outside contributes nothing. Only nodes that straddle the edge of the query send the
            question down to both children.""",
        "update": f"""Setting a[{UPD[0]}] to {UPD[1]} changes the leaf and then only the nodes
            whose range contains index {UPD[0]}: one per level, walking up to the root. Nothing
            else in the tree depends on that value.""",
        "rule": """That is the whole query: three cases. The recursion depth is the tree's height,
            and at each level at most two nodes straddle the query's edges, which is where the
            logarithm comes from.""",
        "scale": f"""On a million elements, measured rather than estimated: the tree has
            {BIG['levels']} levels, so an update writes {BIG['levels']} sums. Over
            {BIG['queries']:,} random queries the recursion visited {BIG['mean_visits']} nodes on
            average and {BIG['max_visits']} at most. Compare that with a million reads or a million
            writes.""",
        "gotcha": f"""One thing that bites when you write this from memory: the heap layout is not
            2n long. With n = 6, node 13 exists, and 2n is 12. With a million elements the largest
            index I measured was {BIG['max_index']:,}, past 2 million. Allocate 4n, or use the
            iterative bottom-up version, which really does fit in 2n.""",
        "choose": """If the array never changes I'd use prefix sums; they are simpler and a query
            is two reads. If it is only sums with point updates, a Fenwick tree does the same job
            in n + 1 slots. I reach for a segment tree when the operation is min, max, or anything
            else that combines two halves, or when updates cover whole ranges, which needs lazy
            propagation on top of what is shown here.""",
    }

    def construct(self):
        st = SegTree(A)
        l, r = Q

        # ---------------------------------------------------------- problem
        self.slide("problem")
        t = title("Range sums on an array that keeps changing", "segment trees")
        self.fourier_write(t[0], terms=18, run_time=3)
        self.play(Write(t[1]))
        self.wait(0.5)

        # ---------------------------------------------------------- scan
        self.slide("scan")
        self.clear(shift=LEFT)
        h = heading("Adding it up every time")
        row = body(cells(A), y=0.9)
        self.play(FadeIn(h), FadeIn(row))
        span = outline(row.span(l, r), AMBER)
        terms = " + ".join(str(A[i]) for i in range(l, r + 1))
        eq = mono(f"sum(a[{l}..{r}]) = {terms} = {sum(A[l:r + 1])}", 28).next_to(row, DOWN, buff=0.7)
        self.play(Create(span))
        self.play(LaggedStart(*[Indicate(row.val(i), color=AMBER) for i in range(l, r + 1)], lag_ratio=0.2),
                  FadeIn(eq))
        cap = caption("a query reads r − l + 1 values; an update writes one")
        self.play(FadeIn(cap))
        self.wait(0.5)

        # ---------------------------------------------------------- prefix
        self.slide("prefix")
        self.clear(shift=LEFT)
        h = heading("Prefix sums: fast to read, slow to change")
        a_row = cells(A)
        p_row = cells(PREFIX, stroke=PURPLE)
        a_lab, p_lab = mono("a", 30, BLUE), mono("P", 30, PURPLE)
        grid = VGroup(a_row, p_row).arrange(DOWN, buff=0.6, aligned_edge=LEFT)
        a_lab.next_to(a_row.cells, LEFT, buff=0.35)
        p_lab.next_to(p_row.cells, LEFT, buff=0.35)
        group = body(VGroup(grid, a_lab, p_lab), y=1.0)
        self.play(FadeIn(h), FadeIn(group))
        reads = [outline(p_row.cell(r + 1), GREEN), outline(p_row.cell(l), GREEN)]
        eq = mono(f"sum(a[{l}..{r}]) = P[{r + 1}] - P[{l}]", 28, GREEN).next_to(group, DOWN, buff=0.55)
        num = mono(f"sum(a[{l}..{r}]) = {PREFIX[r + 1]} - {PREFIX[l]} = {PREFIX[r + 1] - PREFIX[l]}", 28, GREEN)
        num.move_to(eq, aligned_edge=LEFT)
        self.play(*[Create(o) for o in reads], FadeIn(eq))
        self.play(morph(eq, num))
        self.wait(0.3)
        i = PREFIX_UPD
        writes = VGroup(*[outline(p_row.cell(j), RED, buff=0.04) for j in range(i + 1, len(PREFIX))])
        cap = caption(f"changing a[{i}] rewrites P[{i + 1}..{len(A)}]: {len(A) - i} writes")
        self.play(FadeOut(VGroup(*reads)), Create(outline(a_row.cell(i), RED, buff=0.04)))
        self.play(LaggedStart(*[Create(w) for w in writes], lag_ratio=0.1), FadeIn(cap))
        self.wait(0.5)

        # ---------------------------------------------------------- build
        self.slide("build")
        self.clear(shift=LEFT)
        h = heading("Each node holds the sum of its range")
        tree = body(seg_tree(st), grow=True)
        self.play(FadeIn(h))
        self.play(grow_tree(tree, upward=True, level_time=0.7))  # parents grow out of their children
        cap = caption(f"{len(tree.keys)} nodes for {len(A)} values; the root holds sum(a[0..{len(A) - 1}]) = {st.sum[1]}")
        self.play(FadeIn(cap))
        self.wait(0.5)

        # ---------------------------------------------------------- query
        self.slide("query")
        total, trace = st.query(l, r)
        used = [k for k, kind in trace if kind == "use"]
        h2 = heading(f"sum(a[{l}..{r}]) uses {len(used)} nodes")
        legend = VGroup(*[chip(sans(kind, 22, c), c, buff=(0.14, 0.06)) for kind, c in KIND_COLOR.items()])
        legend.arrange(RIGHT, buff=0.25)
        legend.move_to([SAFE_RIGHT - legend.width / 2, h2.get_y(), 0])
        self.swap(h, h2)
        self.play(FadeOut(cap), FadeIn(legend))
        marks = VGroup()
        for k, kind in trace:  # a pulse runs down the edge to each node the recursion visits
            o = outline(tree.node[k], KIND_COLOR[kind], buff=0.06)
            marks.add(o)
            pulse = traverse(tree, [k // 2, k], KIND_COLOR[kind], step_time=0.35) if k > 1 else Wait(0.01)
            self.play(pulse, Create(o, run_time=0.35))
        eq = mono(" + ".join(str(st.sum[k]) for k in used) + f" = {total}", 30, GREEN)
        cap = caption_mob(VGroup(eq, sans(f"{len(trace)} nodes visited", 26, DIM)).arrange(RIGHT, buff=0.6))
        self.play(FadeIn(cap))
        self.wait(0.5)

        # ---------------------------------------------------------- update
        self.slide("update")
        i, v = UPD
        path = st.update(i, v)
        h3 = heading(f"a[{i}] = {v} rewrites one path")
        self.swap(h2, h3)
        self.play(FadeOut(marks), FadeOut(cap), FadeOut(legend))
        for k, s in path:
            o = outline(tree.node[k], RED, buff=0.06)
            old = tree.node[k][1][0]
            self.play(Create(o), Transform(old, mono(s, 26, RED).match_height(old).move_to(old)), run_time=0.5)
        cap = caption(f"{len(path)} writes: one per level")
        self.play(FadeIn(cap))
        self.wait(0.5)

        # ---------------------------------------------------------- rule
        self.slide("rule")
        self.clear(shift=LEFT)
        h = heading("Three cases decide every visit")
        src = code(
            """
            def query(k, lo, hi, l, r):
                if r < lo or hi < l:
                    return 0
                if l <= lo and hi <= r:
                    return tree[k]
                m = (lo + hi) // 2
                return (query(2*k, lo, m, l, r) +
                        query(2*k+1, m+1, hi, l, r))
            """,
            size=22,
        )
        cases = stack(
            chip(sans("outside: contributes 0", 26), RED),
            chip(sans("inside: its stored sum", 26), GREEN),
            chip(sans("straddles: ask both children", 26), AMBER),
            buff=0.35,
        )
        body(columns(src, cases, buff=0.7, aligned_edge=ORIGIN), grow=True)
        self.play(FadeIn(h), FadeIn(src))
        self.play(LaggedStart(*[FadeIn(c, shift=RIGHT * 0.2) for c in cases], lag_ratio=0.3))
        self.wait(0.5)

        # ---------------------------------------------------------- scale
        self.slide("scale")
        self.clear(shift=LEFT)
        h = heading(f"At n = {BIG['n']:,}")
        n = f"{BIG['n']:,}"
        tbl = table(
            [
                ["plain array", f"up to {n} reads", "1 write"],
                ["prefix sums", "2 reads", f"up to {n} writes"],
                ["segment tree", f"{BIG['mean_visits']} visits on average", f"{BIG['levels']} writes"],
            ],
            header=["", "query", "update"],
            size=24,
        )
        for c in (2, 3):
            tbl.add_highlighted_cell((4, c), color=GREEN, fill_opacity=0.16)
        body(tbl, grow=True)
        cap = caption(f"measured: {BIG['queries']:,} random queries, at most {BIG['max_visits']} visits; "
                      f"the tree has {BIG['levels']} levels")
        self.play(FadeIn(h), FadeIn(tbl))
        self.play(FadeIn(cap))
        self.wait(0.5)

        # ---------------------------------------------------------- gotcha
        self.slide("gotcha")
        self.clear(shift=LEFT)
        small = SegTree([1] * 6)
        h = heading("The array is 4n long, not 2n")
        t6 = body(seg_tree(small, value=lambda k: k, gap=0.35), grow=True)
        over = [k for k in small.range if k >= 2 * small.n]
        self.play(FadeIn(h), FadeIn(t6))
        self.play(*[Create(outline(t6.node[k], RED, buff=0.06)) for k in over])
        cap = caption(f"n = 6: node {max(small.range)} exists, 2n = {2 * small.n}.  "
                      f"n = {BIG['n']:,}: largest node {BIG['max_index']:,}")
        self.play(FadeIn(cap))
        self.wait(0.5)

        # ---------------------------------------------------------- choose
        self.slide("choose")
        self.clear(shift=LEFT)
        h = heading("Which one I'd pick")
        picks = body(bullets(
            "the array never changes: prefix sums",
            "only sums and point updates: a Fenwick tree, n + 1 slots",
            "min, max, or range updates: a segment tree",
            size=34, buff=0.5,
        ))
        self.play(FadeIn(h))
        self.play(LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in picks], lag_ratio=0.3))
        self.wait(1)
