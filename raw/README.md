# `raw/` — Raw Footage, Audio & Assets

Drop any source media you want the Video Producer Agent to use here:
- **Video clips**: `.mp4`, `.mov`, `.webm` (B-roll, screen recordings, talking-head)
- **Voiceovers**: `.wav`, `.mp3`, `.m4a` (if you record your own voice)
- **Music & SFX**: `.mp3`, `.wav` (background tracks, risers, whooshes, pops)
- **Images / Logos**: `.png`, `.jpg`, `.svg`, `.webp`

The agent runs `uv run python scripts/index_raw.py` to catalog everything in `raw/manifest.json` (duration, resolution, FPS, and transcripts) before building your video.
