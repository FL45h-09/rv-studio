"""Catalog all media files in raw/ into raw/manifest.json."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from _env import ensure_tools_on_path

ensure_tools_on_path()


MEDIA_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".mp3", ".wav", ".m4a", ".png", ".jpg", ".jpeg", ".webp", ".svg"}


def probe_file(path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        return {"file": path.name, "error": "ffprobe failed"}
    data = json.loads(res.stdout)
    fmt = data.get("format", {})
    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    return {
        "file": str(path.as_posix()),
        "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "duration_sec": round(float(fmt.get("duration", 0.0)), 2) if fmt.get("duration") else None,
        "width": v_stream.get("width") if v_stream else None,
        "height": v_stream.get("height") if v_stream else None,
        "has_audio": a_stream is not None,
    }


def main() -> int:
    raw_dir = Path("raw")
    raw_dir.mkdir(exist_ok=True)
    entries = []
    for item in sorted(raw_dir.rglob("*")):
        if item.is_file() and item.suffix.lower() in MEDIA_EXTS:
            entries.append(probe_file(item))

    manifest_path = raw_dir / "manifest.json"
    manifest_path.write_text(json.dumps({"count": len(entries), "assets": entries}, indent=2), encoding="utf-8")
    print(f"Indexed {len(entries)} raw asset(s) -> {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
