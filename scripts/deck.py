"""Build, check and serve ManimGX slide decks written with slidekit.

Run it with the Python that has manimgx installed:

    python deck.py new    decks/topic.py Topic       a deck file from the template
    python deck.py check  decks/topic.py [Topic]     layout check: storyboards + problems, exit 1 if any
    python deck.py build  decks/topic.py [Topic]     the live WebGPU deck -> out/Topic/
                          [--video] [--pdf]          also an MP4 + player page (+ PDF) -> out/Topic/video/
    python deck.py serve  [out] [--port 8765]        serve out/ over http and print each deck's URL

Every generated file goes under --out (default: ./out), one folder per scene:

    out/Topic/index.html, present.js   the live player (open it through `serve`, not file://)
    out/Topic/scene.py                 the deck with slidekit inlined (what the browser runs)
    out/Topic/deck.json                slide names, start frames and speaker notes
    out/Topic/fonts/                   the deck's fonts, for the browser
    out/Topic/storyboard/              inspect's annotated frames
    out/Topic/video/                   --video: Topic.mp4, Topic.html (+ Topic.pdf)
"""

from __future__ import annotations

import argparse
import functools
import http.server
import importlib.metadata
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "lib"
PLAYER = ROOT / "player"
TEMPLATE = '''"""{scene}: one line on what the audience should leave knowing.

python {deck} check {file}
python {deck} build {file} && python {deck} serve
"""

from slidekit import *

# Numbers shown on slides come from running code (here or in a measurement script
# named in a comment), never from memory.


class {scene}(Deck):
    NOTES = {{
        "problem": """The problem, before the topic's name.""",
    }}

    def construct(self):
        self.slide("problem")
        t = title("The problem, stated plainly", "the topic, named second")
        self.play(FadeIn(t))
        self.wait(0.5)
'''


def env():
    e = dict(os.environ)
    e["PYTHONPATH"] = os.pathsep.join([str(LIB), e.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    e["PYTHONIOENCODING"] = "utf-8"
    return e


def manimgx(*args):
    return subprocess.run([sys.executable, "-m", "manimgx", *map(str, args)], env=env()).returncode


def load(file: Path):
    sys.path[:0] = [str(LIB), str(file.parent)]
    spec = importlib.util.spec_from_file_location("deck_scene", file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["deck_scene"] = mod
    spec.loader.exec_module(mod)
    return mod


def scene_name(file: Path, given: str | None) -> str:
    if given:
        return given
    from manimgx import Scene

    mod = load(file)
    found = [n for n, v in vars(mod).items()
             if isinstance(v, type) and issubclass(v, Scene) and v.__module__ == "deck_scene"]
    if len(found) != 1:
        sys.exit(f"{file}: name the scene, one of {found}")
    return found[0]


def bundle(file: Path) -> str:
    """The deck with `from slidekit import *` replaced by slidekit itself: Pyodide runs one file."""
    kit = (LIB / "slidekit.py").read_text(encoding="utf-8")
    kit = kit.replace("from __future__ import annotations\n", "")
    src = file.read_text(encoding="utf-8")
    line = re.compile(r"^from slidekit import \*[ \t]*$", re.M)
    if not line.search(src):
        return src
    return line.sub(lambda _: f"# ---- slidekit (inlined by deck.py)\n{kit}\n# ---- end of slidekit", src, count=1)


def cmd_new(a):
    f = Path(a.file)
    if f.exists():
        sys.exit(f"{f} exists")
    f.parent.mkdir(parents=True, exist_ok=True)
    deck = Path(__file__).resolve()
    f.write_text(TEMPLATE.format(scene=a.scene, deck=deck, file=f), encoding="utf-8")
    print(f"wrote {f}")


def cmd_check(a):
    f = Path(a.file).resolve()
    name = a.scene or scene_name(f, None)
    out = Path(a.out).resolve() / name / "storyboard"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    args = ["inspect", f, name, "-o", out / f"{name}.png"]
    for t in a.time or []:
        args += ["-t", t]
    code = manimgx(*args)
    print(f"storyboards: {out}")
    return code


def cmd_build(a):
    f = Path(a.file).resolve()
    name = scene_name(f, a.scene)
    out = Path(a.out).resolve() / name
    out.mkdir(parents=True, exist_ok=True)

    mod = sys.modules.get("deck_scene") or load(f)
    t = time.perf_counter()
    film = getattr(mod, name)().render()  # runs the scene without drawing: section frames
    deck = {
        "scene": name,
        "manimgx": importlib.metadata.version("manimgx"),
        "fps": float(film.fps),
        "frames": film.frame_count,
        "sections": [{"name": s.name, "frame": s.frame, "type": s.type, "notes": s.notes} for s in film.sections],
    }
    fonts = sorted(p.name for p in (LIB / "fonts").glob("*.ttf"))  # Pyodide has no system fonts
    deck["fonts"] = fonts
    (out / "deck.json").write_text(json.dumps(deck, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "scene.py").write_text(bundle(f), encoding="utf-8")
    for p in ("index.html", "present.js"):
        shutil.copy2(PLAYER / p, out / p)
    (out / "fonts").mkdir(exist_ok=True)
    for font in fonts:
        shutil.copy2(LIB / "fonts" / font, out / "fonts" / font)
    secs = deck["frames"] / deck["fps"]
    print(f"{name}: {len(deck['sections'])} slides, {secs:.1f} s, timed in {time.perf_counter() - t:.1f} s -> {out}")

    if a.video or a.pdf:
        v = out / "video"
        v.mkdir(exist_ok=True)
        args = ["present", f, name, "-o", v / f"{name}.mp4", "--no-open"]
        if a.pdf:
            args.append("--pdf")
        if a.resolution:
            args += ["-r", a.resolution]
        return manimgx(*args)
    return 0


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
        ".py": "text/plain; charset=utf-8", ".html": "text/html; charset=utf-8",
        ".mp4": "video/mp4", ".pdf": "application/pdf", ".ttf": "font/ttf",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *args):
        pass


def cmd_serve(a):
    root = Path(a.dir).resolve()
    decks = sorted(p.parent.name for p in root.glob("*/deck.json"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), functools.partial(Handler, directory=str(root)))
    for d in decks:
        print(f"http://127.0.0.1:{a.port}/{d}/")
    if not decks:
        print(f"no decks under {root}; run `deck.py build` first")
    print("Chrome or Edge 113+ (WebGPU). Ctrl+C stops.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new")
    n.add_argument("file")
    n.add_argument("scene")
    for c in ("check", "build"):
        s = sub.add_parser(c)
        s.add_argument("file")
        s.add_argument("scene", nargs="?")
        s.add_argument("--out", default="out")
        if c == "check":
            s.add_argument("-t", "--time", action="append", help="seconds or 'end'; repeatable")
        else:
            s.add_argument("--video", action="store_true", help="also an MP4 and its player page")
            s.add_argument("--pdf", action="store_true", help="also a PDF handout (implies --video)")
            s.add_argument("-r", "--resolution", help="video size, e.g. 3840x2160")
    s = sub.add_parser("serve")
    s.add_argument("dir", nargs="?", default="out")
    s.add_argument("--port", type=int, default=8765)
    a = p.parse_args()
    sys.exit({"new": cmd_new, "check": cmd_check, "build": cmd_build, "serve": cmd_serve}[a.cmd](a) or 0)


if __name__ == "__main__":
    main()
