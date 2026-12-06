# TUE Reel Starter Template

Copy `assets/fonts/*`, `assets/js/gsap.min.js`, `assets/svg-kit/*`, and `styles/presets/tue-base.css` into `projects/<slug>/assets/` so HyperFrames renders 100% offline with zero CDN or parent-traversal errors.

Run `uv run python scripts/build_timeline.py` to generate `timeline.js` + `sfx_cues.json` directly from `words.json`.
