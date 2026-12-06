"""Extract 6 evenly-spaced frames from a rendered MP4, overlay tue-brand safe zones, and save a QA contact sheet."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from _env import ensure_tools_on_path

ensure_tools_on_path()


def get_duration(video_path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(video_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(json.loads(res.stdout)["format"]["duration"])


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate safe-zone QA contact sheet from rendered MP4.")
    parser.add_argument("video", type=Path, help="Rendered MP4 path.")
    parser.add_argument("-o", "--output", type=Path, help="Output contact sheet JPG path.")
    args = parser.parse_args()

    out_path = args.output or args.video.with_name("qa-contact-sheet.jpg")
    tmp_dir = out_path.parent / "_qa_frames"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    dur = max(get_duration(args.video), 1.0)
    timestamps = [round(dur * frac, 2) for frac in (0.02, 0.18, 0.36, 0.54, 0.72, 0.90)]

    thumbs: list[Image.Image] = []
    for idx, ts in enumerate(timestamps):
        frame_file = tmp_dir / f"f_{idx}.jpg"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(ts), "-i", str(args.video), "-frames:v", "1", str(frame_file)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        with Image.open(frame_file) as img:
            im = img.convert("RGB")
            draw = ImageDraw.Draw(im)
            w, h = im.size
            # Load safezone.json if present, else fallback to IG 270/335/33/150 bounds
            sz_path = Path("styles/presets/safezone.json")
            if sz_path.is_file():
                sz = json.loads(sz_path.read_text(encoding="utf-8"))
                ng = sz["no_go_zones_px"]
                sf = sz["safe_zone_px"]
                draw.rectangle([ng["left"], ng["top"], w - ng["right"], h - ng["bottom"]], outline="#EF4444", width=3)
                draw.rectangle([sf["left"], sf["top"], w - sf["right"], h - sf["bottom"]], outline="#38BDF8", width=4)
                draw.text((sf["left"] + 12, sf["top"] + 12), f"t={ts}s", fill="#EF4444")
            else:
                draw.rectangle([33, 270, w - 33, h - 335], outline="#EF4444", width=3)
                draw.rectangle([72, 270, w - 110, h - 350], outline="#38BDF8", width=4)
                draw.text((84, 282), f"t={ts}s", fill="#EF4444")
            im.thumbnail((360, 640))
            thumbs.append(im)

    cols, rows = 3, 2
    cw, ch = thumbs[0].size
    sheet = Image.new("RGB", (cw * cols, ch * rows), "#0F172A")
    for idx, im in enumerate(thumbs):
        r, c = divmod(idx, cols)
        sheet.paste(im, (c * cw, r * ch))

    sheet.save(out_path, quality=90)
    for f in tmp_dir.glob("*.jpg"):
        f.unlink()
    tmp_dir.rmdir()
    print(f"QA contact sheet saved: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
