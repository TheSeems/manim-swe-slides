# Content: numbers, traces, words

An engineering audience forgives plain slides. It doesn't forgive a wrong number, or an animation
of an algorithm doing something the algorithm doesn't do.

## Numbers come from running code

- **SQL:** run it.
  - Postgres in-process: `@electric-sql/pglite` (Node, WASM, Postgres 16; no `pageinspect`).
  - Columnar or Parquet: DuckDB or pyarrow, which can read row-group stats from the footer.
  - SQLite: Python's `sqlite3`.
  - Copy `EXPLAIN` output into slides verbatim (`actual rows=2880`, `Heap Blocks: lossy=128`).
- **Algorithms:** a measurement script next to the deck (`measure_<topic>.py`), with a fixed seed
  and asserts that check the implementation against a naive one. Paste its output into a constant
  in the deck, with a comment naming the script.
- **Sizes and costs:** measure them (`pg_relation_size`, file sizes, call counters). Don't derive
  them from rules of thumb.
- **Words for numbers:** say "measured" and how ("50,000 random queries, seed 1") in a caption or
  the notes. Mean, max or worst case: say which. A random sample's max is not a proven worst case.
- **Missing numbers:** if a number can't be measured here, leave it out or mark it as a published
  figure with its source. Don't round a guess into a fact.

## Animations come from traces

Put the data structure in the deck as a small class that records what it does, then animate the
record:

```python
def query(self, l, r, k=1, trace=None):      # appends (node, "skip" | "use" | "split")
...
total, trace = st.query(2, 6)
for k, kind in trace:
    self.play(Create(outline(tree.node[k], KIND_COLOR[kind])))
```

Headings and captions computed from the same run ("uses 3 nodes", "9 nodes visited") can't drift
from the picture. The same pattern works for:
- B-tree descents (pages touched);
- hash probes (buckets visited);
- LRU or LFU caches (hits and evictions);
- planners (the chosen plan tree from EXPLAIN JSON);
- protocols (the messages a simulated run sends, fed to `Sequence`).

Use small inputs on screen (8 elements, 4 rows) and the measurement script for the big-n story.

## Slide structure

- **Open with the problem**, in the audience's terms, before naming the technique.
- **Show the obvious approaches failing**, each with its cost made visible (reads highlighted,
  writes counted).
- **One idea per slide.** If a slide needs "and" in its heading, split it.
- **One gotcha** that people hit in practice (the 4n array, an expression index the planner can't
  use, a sort key that defeats zone maps), shown, not described.
- **End on a decision:** when you'd use this and when you wouldn't. No recap slide.

## Words

If the `sepia` skill is installed, use it for the notes and on-slide text (route: technical
articles). Without it, follow these rules:

- **Headings** state a claim, in sentence case: "B-trees find one row, zone maps skip blocks". Not
  "B-Trees vs. Zone Maps".
- **On-slide text** is phrases, not sentences: eight words or fewer per line, at most one caption.
- **Notes** are what the speaker says: two to five plain sentences per slide, numbers included.
- **Opinions** are first person and come with the condition that would change them: "If the array
  never changes I'd use prefix sums". Not "Prefix sums are the best choice".
- **No inflation:** not "powerful", "seamless", "robust", "leverage", "crucial", "delve", "in
  today's world", "it's important to note".
- **No lists of three** made for rhythm; if there are two things, say two.
- **Specifics over adjectives:** "2 reads" rather than "very fast", "21 writes" rather than
  "efficient".
