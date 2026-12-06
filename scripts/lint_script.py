"""Pre-TTS script linter: checks WPM duration budget and frame-1 hook punchiness."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint script.txt before generating TTS.")
    parser.add_argument("script", type=Path, help="Path to script.txt")
    parser.add_argument("--wpm", type=int, default=155, help="Target speaking WPM at +14%% rate (default: 155).")
    parser.add_argument("--max-sec", type=float, default=55.0, help="Max recommended Reel duration (default: 55s).")
    args = parser.parse_args()

    text = args.script.read_text(encoding="utf-8").strip()
    if not text:
        print("FAIL: script.txt is empty.", file=sys.stderr)
        return 1

    words = re.findall(r"\S+", text)
    est_sec = round(len(words) / (args.wpm / 60.0), 1)
    first_line = text.splitlines()[0].strip()

    print(f"Words: {len(words)} | Est. duration (@{args.wpm} WPM): {est_sec}s")
    warnings = 0
    if est_sec > args.max_sec:
        print(f"WARN: Estimated duration {est_sec}s exceeds {args.max_sec}s Reel target.")
        warnings += 1
    if len(first_line.split()) > 16:
        print("WARN: Opening hook line is >16 words; tighten for 1.5s scroll-stop.")
        warnings += 1

    print("PASS" if warnings == 0 else f"PASS with {warnings} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
