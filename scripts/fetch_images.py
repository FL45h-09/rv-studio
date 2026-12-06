"""Fetch royalty-free photos from Unsplash API (if UNSPLASH_ACCESS_KEY set) or Openverse (zero-key fallback)."""

from __future__ import annotations

import argparse
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path


def load_dotenv() -> None:
    env_path = Path(".env")
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "img"


def download_file(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "tue-video-studio/1.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        dest.write_bytes(resp.read())


def fetch_unsplash(query: str, count: int, out_dir: Path) -> list[Path]:
    key = os.environ.get("UNSPLASH_ACCESS_KEY")
    if not key:
        raise RuntimeError("UNSPLASH_ACCESS_KEY not set")
    params = urllib.parse.urlencode({"query": query, "per_page": count, "orientation": "portrait"})
    url = f"https://api.unsplash.com/search/photos?{params}"
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Client-ID {key}", "User-Agent": "tue-video-studio/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    saved: list[Path] = []
    for idx, item in enumerate(data.get("results", [])[:count]):
        img_url = item.get("urls", {}).get("regular") or item.get("urls", {}).get("full")
        if not img_url:
            continue
        dest = out_dir / f"unsplash-{slugify(query)}-{idx + 1}.jpg"
        download_file(img_url, dest)
        saved.append(dest)
    return saved


def fetch_openverse(query: str, count: int, out_dir: Path) -> list[Path]:
    params = urllib.parse.urlencode({"q": query, "page_size": count, "license_type": "commercial"})
    url = f"https://api.openverse.org/v1/images/?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "tue-video-studio/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    saved: list[Path] = []
    for idx, item in enumerate(data.get("results", [])[:count]):
        img_url = item.get("url")
        if not img_url:
            continue
        dest = out_dir / f"openverse-{slugify(query)}-{idx + 1}.jpg"
        try:
            download_file(img_url, dest)
            saved.append(dest)
        except Exception:
            continue
    return saved


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Fetch stock photos into raw/images/.")
    parser.add_argument("--query", required=True, help="Search query (e.g. 'luxury apartment').")
    parser.add_argument("--count", type=int, default=3, help="Number of photos (default: 3).")
    parser.add_argument("--out-dir", type=Path, default=Path("raw/images"))
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    if os.environ.get("UNSPLASH_ACCESS_KEY"):
        saved = fetch_unsplash(args.query, args.count, args.out_dir)
    else:
        saved = fetch_openverse(args.query, args.count, args.out_dir)

    for p in saved:
        print(f"Downloaded: {p}")
    return 0 if saved else 1


if __name__ == "__main__":
    raise SystemExit(main())
