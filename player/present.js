// Slides over <manimgx-player>: plays a section, stops on the first frame of the next one, and
// waits; nothing advances without a key or click. Left click or → Space next step, PageDown to the
// end of the slide, ← PageUp back, Home End, digits
// then Enter, F full screen, B black, Shift+P presenter window (notes, next slide, timer).
// URL options: ?hud (status line), ?controls (the player's own controls), #12 (open on slide 12, played).
//
// State: k is the section that plays on the next "next". Stopped at k, the screen shows the end of
// slide k (1-based), i.e. the last frame of section k-1, so that is the slide the presenter view,
// the HUD and the #hash name. While section k plays, it is slide k+1.

const params = new URLSearchParams(location.search);
const player = document.getElementById("player");
const hud = document.getElementById("hud");
const black = document.getElementById("black");
if (params.has("controls")) document.body.classList.add("controls");

const deck = await (await fetch("deck.json")).json(); // {scene, manimgx, fps, frames, sections}
document.title = deck.scene;

if (!navigator.gpu) {
  // No WebGPU: point at the pre-rendered video if `deck.py build --video` made one.
  const video = `video/${deck.scene}.html`;
  const has = (await fetch(video, { method: "HEAD" }).catch(() => null))?.ok;
  document.getElementById("stage").style.display = "none";
  const box = document.getElementById("nogpu");
  box.style.display = "block";
  box.innerHTML = `This browser has no WebGPU, which the live deck needs (Chrome or Edge 113+).` +
    (has ? ` <a href="${video}">Open the video version.</a>` : ` Build a video version with <code>deck.py build --video</code>.`);
  throw new Error("no WebGPU");
}

// The player, from npm via jsdelivr, at the version the deck was built with.
await import(`https://cdn.jsdelivr.net/npm/manimgx@${deck.manimgx}/dist/manimgx.js`);
const code = await (await fetch("scene.py")).text();

// Runs in Pyodide before the deck: Pyodide has no system fonts, so copy the deck's font files
// into the folder slidekit looks in (FONT_DIR on "emscripten"). Synchronous XHR is allowed in
// the worker; the URL is absolute because the worker runs from a blob: URL.
const fontBase = new URL("fonts/", location.href).href;
const prelude = (deck.fonts ?? []).length === 0 ? "" : `
def _deck_fonts(base, names):
    import js
    from pathlib import Path
    folder = Path("/home/pyodide/deckfonts")
    folder.mkdir(parents=True, exist_ok=True)
    for n in names:
        if not (folder / n).exists():
            xhr = js.XMLHttpRequest.new()
            xhr.open("GET", base + n, False)
            xhr.responseType = "arraybuffer"
            xhr.send()
            if xhr.status != 200:
                raise OSError(f"font {n}: HTTP {xhr.status}")
            (folder / n).write_bytes(xhr.response.to_bytes())
_deck_fonts(${JSON.stringify(fontBase)}, ${JSON.stringify(deck.fonts)})
del _deck_fonts
`;
const t0 = performance.now();
player.setAttribute("scene", deck.scene);
player.source = prelude + code;

const s = deck.sections;
const total = deck.frames / deck.fps;
const start = (k) => (k < s.length ? s[k].frame / deck.fps : total);
const at = (k) => Math.min(start(k), total - 0.5 / deck.fps) + 0.5 / deck.fps; // a frame's middle
let k = 0, playing = false, typed = "";
let presenter = null;
const started = Date.now();

// the 0-based index of the section on screen
const shown = () => (playing ? k : Math.max(0, k - 1));

// Sections are steps; consecutive sections "key", "key.2", "key.3" (Deck.step) form one slide.
const baseName = (name) => name.split(".")[0];
const slideOf = [], stepOf = [], firstOf = [], stepsIn = [];
s.forEach((sec, i) => {
  const isNew = i === 0 || baseName(sec.name) !== baseName(s[i - 1].name);
  if (isNew) { firstOf.push(i); stepsIn.push(0); }
  slideOf.push(firstOf.length - 1);
  stepOf.push(++stepsIn[firstOf.length - 1]);
});
const nSlides = firstOf.length;
const lastOf = (slide) => firstOf[slide] + stepsIn[slide] - 1;
function label(j) {
  const sl = slideOf[j];
  return `${sl + 1} / ${nSlides}  ${baseName(s[j].name)}` + (stepsIn[sl] > 1 ? `  · step ${stepOf[j]}/${stepsIn[sl]}` : "");
}
// #N: slide N played to its end; #N.s: step s of slide N played to its end
function hashFor(j) {
  const sl = slideOf[j];
  return stepOf[j] === stepsIn[sl] ? `#${sl + 1}` : `#${sl + 1}.${stepOf[j]}`;
}
function fromHash(h) {
  const m = /^#(\d+)(?:\.(\d+))?$/.exec(h);
  if (!m) return 0;
  const sl = Math.min(Math.max(Number(m[1]), 1), nSlides) - 1;
  const st = m[2] ? Math.min(Math.max(Number(m[2]), 1), stepsIn[sl]) : stepsIn[sl];
  return firstOf[sl] + st; // stopped after that section
}

function ready(section) {
  k = Math.max(0, Math.min(section, s.length));
  playing = false;
  player.pause();
  player.currentTime = at(k);
  history.replaceState(null, "", k ? hashFor(k - 1) : location.pathname + location.search);
  sync();
}
function play(section) {
  if (section >= s.length) return ready(s.length);
  k = section;
  playing = true;
  if (Math.abs(player.currentTime - at(k)) > 0.5 / deck.fps) player.currentTime = at(k);
  player.play();
  history.replaceState(null, "", hashFor(k));
  sync();
}
function next() {
  if (!playing) return play(k);
  ready(k + 1); // finish the section at once
}
function back() { ready(playing ? k : k - 1); }

// each animation frame: at the section's end, stop on the next section's first frame
(function watch() {
  if (playing && player.currentTime >= start(k + 1) - 0.5 / deck.fps) {
    if (s[k]?.type === "presentation.skip") play(k + 1);
    else if (s[k]?.type?.endsWith("loop")) player.currentTime = at(k);
    else ready(k + 1);
  }
  const made = player.duration;
  hud.textContent = params.has("hud")
    ? `${label(shown())}${playing ? " (playing)" : ""}  t=${player.currentTime.toFixed(2)}` +
      `  made ${Number.isNaN(made) ? "-" : made.toFixed(1)}/${total.toFixed(1)} s` +
      `  ${((performance.now() - t0) / 1000).toFixed(1)} s since start`
    : "";
  window.deckState = { k, playing, time: player.currentTime, made, total, elapsed: performance.now() - t0 };
  requestAnimationFrame(watch);
})();
ready(fromHash(location.hash));

// ── presenter window: notes, this and the next slide's names, a timer
function openPresenter() {
  presenter = window.open("", "presenter", "width=700,height=450");
  if (!presenter) return;
  presenter.document.write(`<!doctype html><meta charset="utf-8"><title>Presenter</title>
    <style>body{margin:0;padding:16px;background:#111;color:#eee;font:20px system-ui}
    #bar{color:#8cf;margin-bottom:12px}#next{color:#999;margin-top:16px;font-size:16px}
    #notes{white-space:pre-wrap;line-height:1.4}</style>
    <div id="bar"></div><div id="notes"></div><div id="next"></div>`);
  presenter.document.close();
  presenter.document.addEventListener("keydown", key);
  sync();
}
function sync() {
  if (!presenter || presenter.closed) return;
  const d = presenter.document, j = shown();
  const m = Math.floor((Date.now() - started) / 60000), sec = Math.floor((Date.now() - started) / 1000) % 60;
  const where = playing || k ? label(j) : `0 / ${nSlides}  not started`;
  d.getElementById("bar").textContent = `${where}   ${m}:${String(sec).padStart(2, "0")}`;
  d.getElementById("notes").textContent = s[j].notes || "";
  const upcoming = playing ? j + 1 : k; // the section the next click plays
  d.getElementById("next").textContent = !s[upcoming] ? "last slide"
    : slideOf[upcoming] === slideOf[j] && (playing || k) ? `next: step ${stepOf[upcoming]}/${stepsIn[slideOf[j]]}`
    : `next: ${baseName(s[upcoming].name)}`;
}
setInterval(sync, 1000);

// capture phase on window: runs before the player's own keys (Space, arrows, N/P…)
function key(e) {
  if (/^[0-9]$/.test(e.key)) { typed += e.key; e.stopPropagation(); return; }
  if (e.key === "Enter" && typed) { ready(fromHash(`#${typed}`)); typed = ""; e.stopPropagation(); return; }
  typed = "";
  switch (e.key) {
    case "ArrowRight": case "ArrowDown": case " ": case "Enter": case "n": next(); break;
    case "ArrowLeft": case "ArrowUp": case "PageUp": case "Backspace": case "p": back(); break;
    case "Home": ready(0); break;
    case "End": ready(s.length); break;
    case "PageDown": ready(lastOf(slideOf[Math.min(k, s.length - 1)]) + 1); break; // rest of the slide at once
    case "f": case "F":
      document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
      break;
    case "b": case "B": case ".": black.style.display = black.style.display === "block" ? "none" : "block"; break;
    case "P": openPresenter(); break;
    default: return;
  }
  e.preventDefault();
  e.stopPropagation();
}
window.addEventListener("keydown", key, { capture: true });

// Mouse: the player's canvas plays and pauses on its own pointerdown, which would run the film
// past the slide stops. Take the click first: left click = next slide. ?controls leaves it alone.
if (!params.has("controls")) {
  window.addEventListener("pointerdown", (e) => {
    if (!e.isPrimary || e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    next();
  }, { capture: true });
}
window.deck = { next, back, ready, deck };
