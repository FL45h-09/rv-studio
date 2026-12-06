"""Prepare transparent .webp cutouts in raw/cutouts/ from local images in raw/."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def process_image(src: Path, dest: Path, max_dim: int = 1000) -> None:
    try:
        from rembg import remove  # type: ignore

        raw_bytes = src.read_bytes()
        out_bytes = remove(raw_bytes)
        dest.write_bytes(out_bytes)
        with Image.open(dest) as img:
            img.thumbnail((max_dim, max_dim))
            img.save(dest, format="WEBP", lossless=False, quality=92)
    except ImportError:
        with Image.open(src) as img:
            rgba = img.convert("RGBA")
            rgba.thumbnail((max_dim, max_dim))
            rgba.save(dest, format="WEBP", quality=92)


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert raw/ images to transparent WebP cutouts.")
    parser.add_argument("--input-dir", type=Path, default=Path("raw"))
    parser.add_argument("--out-dir", type=Path, default=Path("raw/cutouts"))
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for item in sorted(args.input_dir.iterdir()):
        if item.is_file() and item.suffix.lower() in IMAGE_EXTS:
            dest = args.out_dir / f"{item.stem}.webp"
            process_image(item, dest)
            print(f"Cutout saved: {dest}")
            count += 1

    print(f"Processed {count} image(s) -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
