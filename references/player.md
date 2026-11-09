# The live player

`deck.py build` writes `out/<Scene>/` with these files:
- `index.html` and `present.js`, copied from `player/`;
- `scene.py`, the deck with slidekit inlined, since Pyodide runs one file;
- `fonts/`, the .ttf files from `lib/fonts`. `present.js` runs a short prelude in Pyodide that
  copies them to `/home/pyodide/deckfonts`, where slidekit looks when it runs in the browser;
- `deck.json`, holding the scene name, the manimgx version, fps, frame count, and each section's
  name, start frame, type and notes.

`deck.py serve` serves `out/`. The page must come over http; `file://` can't load the worker.

## How it works

`present.js` imports `manimgx@<version>` from jsdelivr. That is ManimGX's own `<manimgx-player>`,
MIT-licensed. The player:
- starts Pyodide in a Web Worker;
- installs the matching `manimgx` wheel from PyPI;
- runs `scene.py`;
- draws the film with WebGPU onto a canvas sized in device pixels, so slides stay sharp at any
  window size or zoom.

The page letterboxes the film into the largest 16:9 box that fits.

The player itself is a video face: play and pause, a timeline, ±5 s keys. `present.js` adds the
slide layer on top:
- it stops on the first frame of the next section, and handles `presentation.skip` and loop
  sections;
- it uses the same keys as `manimgx present`, and a left click is "next". Nothing advances on its
  own: the player's own click-to-play is intercepted, since it would run past the slide stops;
- sections named `key.2`, `key.3`, ... (from `self.step()`) are steps of slide `key`. → plays the
  next step, PageDown jumps to the end of the slide, and the HUD reads "3 / 10 split · step 2/6";
- **Shift+P** opens the presenter window: the notes for the slide on screen, what's next ("next:
  step 3/6" inside a slide, the next slide's name at its last step) and a timer;
- `#N` in the URL opens slide N, played to its end; `#N.s` opens it at step s. Typing `7.2` then
  Enter jumps the same way. The hash follows along as you present.

It hides the player's own controls by making its canvas 120 px taller above and below, inside a
clipping box. `?controls` shows them, and `?hud` shows a status line.

## Limits

- **WebGPU:** needs Chrome or Edge 113+. Firefox and Safari are untested. Without WebGPU, the page
  links to the video version if `build --video` made one.
- **First load:** needs internet. Pyodide and ManimGX are about 26 MB from jsdelivr and PyPI, and
  the browser caches them. Cold start to the first frame was about 7–13 s on a desktop with an
  NVIDIA GPU, and the whole 50 s example, with its epicycle title, was ready about 14 s after
  opening.
- **Fonts:** only those in `lib/fonts` (shipped by `build`) and ManimGX's bundled ones (see
  `manimgx.md`). The fonts add about 2 MB to the first load.
- **`fourier_write`:** its title computes at about real time in Pyodide, so the first slide can
  stutter if it plays within a few seconds of opening. Wait for the HUD's "made" count (`?hud`) to
  pass the title slide.
- **Slide timing:** comes from `deck.json`, so rebuild after editing the deck.
- **Versions:** the player and the Python wheel must be the same version. `deck.json` records it,
  and `present.js` imports that version.

## Offline or no-GPU fallback

`deck.py build deck.py --video [--pdf] [-r 3840x2160]` runs `manimgx present` into
`out/<Scene>/video/`. It writes an MP4, a page that stops at each section with the same keys and
presenter view, and optionally a PDF of each slide's final frame. A higher `-r` only sharpens the
video on 4K or HiDPI screens.
