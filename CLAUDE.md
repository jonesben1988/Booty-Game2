# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Booty is a tiny single-file HTML5 Canvas pirate boat game, installable as a PWA. There is no build system, package manager, or test suite — the entire game (HTML, CSS, and JS) lives in `index.html`.

## Repository Layout

- `index.html` — the whole game: markup, styles, and JS logic in one inline `<script>` (self-invoking function). Everything happens here.
- `manifest.json` — PWA manifest (name, icons, theme colors, `display: standalone`).
- `service-worker.js` — caches a fixed asset list for offline play; registered from `index.html`.
- `icon-192.png`, `icon-256.png`, `icon-384.png`, `icon-512.png` — app icons, live at repo root.
- `coin.wav`, `hit.wav`, `bg.wav` — sound effects, live at repo root.
- `Checkout.pdf`, `804A23DD-227A-4796-90EA-A783F72F5375.mp4` — unrelated files at repo root, not referenced anywhere in the game code.

### Known path mismatches

`manifest.json` and `service-worker.js` reference asset paths that don't match where the files actually are:
- Manifest icons point to `icons/icon-*.png`; the actual PNGs are at repo root (no `icons/` directory exists).
- `service-worker.js`'s `ASSETS` list references `./icons/icon-*.png` and `./assets/coin.wav` / `./assets/hit.wav` / `./assets/bg.wav`; none of these paths exist (no `icons/` or `assets/` directories — the real files are at root).
- `cache.addAll()` rejects if any single request 404s, so as written the service worker's `install` handler will fail and offline caching won't work.
- `index.html`'s in-game `SFX` object separately loads sounds from `assets/coin.wav`, `assets/hit.wav`, `assets/bg.wav` — same missing-`assets/`-directory problem, so in-browser sound effects will fail to load as well.

If asked to fix PWA/offline/sound issues, this path mismatch (root vs. `icons/`/`assets/`) is almost certainly the cause — either move the asset files into the referenced subdirectories or fix the references to point at root.

### Known bug

`index.html`'s `keyup` listener has a bracket/paren typo:
```js
window.addEventListener('keyup', e => { if (keys.hasOwnProperty(e.code)) { keys[e.code)=0; e.preventDefault(); } });
```
`keys[e.code)=0` is a syntax error (`)` instead of `]`), which throws when the script parses and prevents the entire inline script from running — the game does not start in its current state. Fix by changing `keys[e.code)=0` to `keys[e.code]=0`.

## Development Workflow

There is no build, lint, or test tooling in this repo (no `package.json`). To work on the game:
- Serve the directory over HTTP and open `index.html` in a browser — e.g. `python3 -m http.server` from the repo root, then visit `http://localhost:8000/`. Opening `index.html` directly via `file://` will cause the service worker registration to silently fail (service workers require `http(s)` or `localhost`).
- Iterate by editing `index.html` directly and reloading the browser; there's no transpile/bundle step.
- Test changes manually in-browser (keyboard: WASD/arrows, Shift boost, Space brake; touch: on-screen joystick and buttons, shown under 900px width via the `@media (max-width: 900px)` rule).

## Architecture (all inside the IIFE in `index.html`)

- **Game loop**: a single `requestAnimationFrame` loop (`loop` → `update(dt)` + `draw()`) drives simulation and rendering; `dt` is clamped to 0.033s.
- **State objects**: `world` (timer, win targets, hard-mode flag), `player` (position/velocity/heading/hp/booty/chests), `camera` (viewport offset clamped to world bounds), and `keys` (keydown state map keyed by `e.code`).
- **Entity arrays**: `islands`, `chests`, `enemies`, `splashes` — plain object arrays, populated by `reset()` and iterated each frame for physics, collision, and rendering. `reset()` regenerates the world (called on Play/Hard Mode/Play Again/mode toggle).
- **RNG**: a seeded linear-congruential generator (`RNG`, seeded from `Date.now()`) backs `rand`/`randi`, so runs are reproducible per page load but not across loads.
- **Collision/physics**: circle-based collision against islands (elastic-ish bounce + HP drain scaled by speed) and enemies (contact damage with a brief invulnerability window `player.inv`); world-edge bouncing; chest pickup by distance check.
- **Enemy AI**: enemies chase the player when within `range` (steering `e.a` toward the player angle), otherwise wander via a sine-perturbed heading; they also push off islands.
- **Rendering**: `draw()` clears and redraws the grid, islands, chests, enemies, player ship, particle "splashes", and a minimap (`drawMinimap`) each frame — no offscreen buffering/layers.
- **HUD**: plain DOM elements (`#time`, `#hp`, `#score`, `#chests`, `#target`) updated via `updateHUD()`, separate from the canvas.
- **Persistence**: high score, most chests, and fastest win time are stored in `localStorage` under `booty_hiScore`, `booty_hiChests`, `booty_bestTime` (read/written by `writeLocalBoard`/`updateBoard`).
- **Input**: keyboard via `keydown`/`keyup` on `keys`; touch via `pointerdown`/`pointermove`/`pointerup` driving a virtual joystick (`joyVec`) plus two on-screen buttons (boost/brake) using pointer events.
- **Win/lose flow**: `endGame()` writes the local scoreboard and re-renders `#panel`'s innerHTML with results and "Play Again"/"Switch to Hard/Normal" buttons; win conditions are chest count ≥ `world.targetChests` or gold ≥ `world.goldTarget` before the timer hits 0; loss is HP ≤ 0.
