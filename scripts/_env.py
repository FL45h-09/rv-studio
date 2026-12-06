"""Ensure local .tools binaries (ffmpeg, ffprobe, node, yt-dlp) are on PATH."""

from __future__ import annotations

import os
from pathlib import Path


def ensure_tools_on_path() -> None:
    root = Path(__file__).resolve().parent.parent
    candidates = [
        root / ".tools" / "ffmpeg" / "bin",
        root / ".tools" / "node",
        root / ".tools",
    ]
    existing = os.environ.get("PATH", "")
    prefix = os.pathsep.join(str(p) for p in candidates if p.is_dir())
    if prefix:
        os.environ["PATH"] = f"{prefix}{os.pathsep}{existing}"
