"""Analyze a reference video or image in styles/ for pacing, resolution, and color palette."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image
from scenedetect import ContentDetector, detect

from _env import ensure_tools_on_path

ensure_tools_on_path()


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def probe_media(path: Path) -> dict:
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
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def extract_palette(image_path: Path, colors: int = 6) -> list[str]:
    with Image.open(image_path) as img:
        small = img.convert("RGB").resize((160, 160))
        quantized = small.quantize(colors=colors)
        palette = quantized.getpalette() or []
        counts = sorted(quantized.getcolors() or [], reverse=True)
        hex_colors: list[str] = []
        for _, idx in counts[:colors]:
            r, g, b = palette[idx * 3 : idx * 3 + 3]
            hex_colors.append(f"#{r:02X}{g:02X}{b:02X}")
        return hex_colors


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze a style reference video or image.")
    parser.add_argument("input", type=Path, help="Reference video or image path.")
    parser.add_argument("-o", "--output", type=Path, help="Output JSON report path.")
    args = parser.parse_args()

    out_path = args.output or args.input.with_suffix(".analysis.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.input.suffix.lower() in IMAGE_EXTS:
        with Image.open(args.input) as img:
            w, h = img.size
        report = {
            "type": "image",
            "source": str(args.input),
            "width": w,
            "height": h,
            "palette": extract_palette(args.input),
        }
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Style analysis saved: {out_path}")
        return 0

    meta = probe_media(args.input)
    v_stream = next((s for s in meta.get("streams", []) if s.get("codec_type") == "video"), {})
    duration = float(meta.get("format", {}).get("duration", 0.0))
    scenes = detect(str(args.input), ContentDetector(threshold=27.0))
    cut_count = len(scenes)
    avg_shot = round(duration / max(cut_count, 1), 2)

    thumb_path = out_path.with_suffix(".keyframe.jpg")
    seek_sec = min(1.5, duration * 0.25) if duration > 0 else 0
    subprocess.run(
        ["ffmpeg", "-y", "-ss", str(seek_sec), "-i", str(args.input), "-frames:v", "1", str(thumb_path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )

    report = {
        "type": "video",
        "source": str(args.input),
        "width": v_stream.get("width"),
        "height": v_stream.get("height"),
        "fps": v_stream.get("r_frame_rate"),
        "duration_sec": round(duration, 2),
        "scene_cuts": cut_count,
        "avg_shot_length_sec": avg_shot,
        "palette": extract_palette(thumb_path) if thumb_path.exists() else [],
        "keyframe": str(thumb_path),
    }
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Style analysis saved: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
