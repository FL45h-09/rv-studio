"""Fetch royalty-free stock videos from Pexels/Pixabay APIs or direct URLs into raw/stock/."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

from _env import ensure_tools_on_path

ensure_tools_on_path()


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
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "clip"


def download_file(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "tue-video-studio/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())


def fetch_pexels(query: str, orientation: str, count: int, out_dir: Path) -> list[Path]:
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        raise RuntimeError("PEXELS_API_KEY not found in environment or .env")
    params = urllib.parse.urlencode({"query": query, "orientation": orientation, "per_page": count})
    url = f"https://api.pexels.com/videos/search?{params}"
    req = urllib.request.Request(url, headers={"Authorization": api_key, "User-Agent": "tue-video-studio/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    saved: list[Path] = []
    for vid in data.get("videos", [])[:count]:
        files = [f for f in vid.get("video_files", []) if f.get("file_type") == "video/mp4"]
        if not files:
            continue
        best = max(files, key=lambda f: min(f.get("width") or 0, 1920))
        dest = out_dir / f"pexels-{slugify(query)}-{vid['id']}.mp4"
        download_file(best["link"], dest)
        saved.append(dest)
    return saved


def fetch_pixabay(query: str, count: int, out_dir: Path) -> list[Path]:
    api_key = os.environ.get("PIXABAY_API_KEY")
    if not api_key:
        raise RuntimeError("PIXABAY_API_KEY not found in environment or .env")
    params = urllib.parse.urlencode({"key": api_key, "q": query, "per_page": max(count, 3)})
    url = f"https://pixabay.com/api/videos/?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "tue-video-studio/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    saved: list[Path] = []
    for hit in data.get("hits", [])[:count]:
        videos = hit.get("videos", {})
        best = videos.get("large") or videos.get("medium") or videos.get("small")
        if not best or not best.get("url"):
            continue
        dest = out_dir / f"pixabay-{slugify(query)}-{hit['id']}.mp4"
        download_file(best["url"], dest)
        saved.append(dest)
    return saved


def fetch_url(url: str, out_dir: Path) -> list[Path]:
    out_tmpl = str(out_dir / "%(title).40s-%(id)s.%(ext)s")
    subprocess.run(
        ["yt-dlp", "-f", "mp4/bestvideo+bestaudio/best", "--merge-output-format", "mp4", "-o", out_tmpl, url],
        check=True,
    )
    return sorted(out_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)[:1]


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Download royalty-free stock videos into raw/stock/.")
    parser.add_argument("--query", help="Search query (e.g. 'luxury apartment interior').")
    parser.add_argument("--provider", choices=["auto", "pexels", "pixabay"], default="auto")
    parser.add_argument("--orientation", choices=["portrait", "landscape", "square"], default="portrait")
    parser.add_argument("--count", type=int, default=3, help="Number of clips to download (default: 3).")
    parser.add_argument("--url", help="Direct video/CC URL to download via yt-dlp.")
    parser.add_argument("--out-dir", type=Path, default=Path("raw/stock"))
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)

    if args.url:
        saved = fetch_url(args.url, args.out_dir)
    elif args.query:
        provider = args.provider
        if provider == "auto":
            provider = "pexels" if os.environ.get("PEXELS_API_KEY") else "pixabay"
        if provider == "pexels":
            saved = fetch_pexels(args.query, args.orientation, args.count, args.out_dir)
        else:
            saved = fetch_pixabay(args.query, args.count, args.out_dir)
    else:
        parser.error("Provide either --query or --url.")
        return 2

    for p in saved:
        print(f"Downloaded: {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
