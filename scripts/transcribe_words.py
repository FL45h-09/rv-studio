"""Transcribe audio/video to word-level JSON timestamps and SRT captions using faster-whisper."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

from _env import ensure_tools_on_path

ensure_tools_on_path()


def load_audio_16k(path: Path) -> np.ndarray:
    """Decode any audio/video file to 16kHz mono float32 PCM via ffmpeg."""
    cmd = [
        "ffmpeg", "-v", "quiet",
        "-i", str(path),
        "-f", "f32le", "-acodec", "pcm_f32le",
        "-ac", "1", "-ar", "16000",
        "pipe:1",
    ]
    res = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32)


def format_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hours, rem = divmod(ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def build_srt(words: list[dict], max_words: int = 4) -> str:
    blocks: list[str] = []
    for idx in range(0, len(words), max_words):
        chunk = words[idx : idx + max_words]
        if not chunk:
            continue
        start = format_srt_time(chunk[0]["start"])
        end = format_srt_time(chunk[-1]["end"])
        text = " ".join(w["word"] for w in chunk)
        blocks.append(f"{len(blocks) + 1}\n{start} --> {end}\n{text}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def normalize_brand_words(words: list[dict]) -> list[dict]:
    """Fix common Whisper mis-transcriptions of 'The Urban Estate'."""
    out: list[dict] = []
    i = 0
    while i < len(words):
        cur = dict(words[i])
        if cur["word"].lower().strip(".,!?") == "urban" and i + 1 < len(words):
            nxt = words[i + 1]["word"].lower().strip(".,!?-")
            if nxt in ("a", "eh", "ih") and i + 2 < len(words) and "state" in words[i + 2]["word"].lower():
                punct = "." if words[i + 2]["word"].endswith(".") else ""
                out.append(cur)
                out.append({
                    "word": f"Estate{punct}",
                    "start": words[i + 1]["start"],
                    "end": words[i + 2]["end"],
                })
                i += 3
                continue
            if nxt in ("estate", "a-state", "eh-state", "ih-state"):
                punct = "." if words[i + 1]["word"].endswith(".") else ""
                out.append(cur)
                out.append({
                    "word": f"Estate{punct}",
                    "start": words[i + 1]["start"],
                    "end": words[i + 1]["end"],
                })
                i += 2
                continue
        out.append(cur)
        i += 1
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract word-level timestamps with faster-whisper.")
    parser.add_argument("input", type=Path, help="Input audio or video file.")
    parser.add_argument("--out-json", type=Path, required=True, help="Output word-timestamps JSON path.")
    parser.add_argument("--out-srt", type=Path, help="Optional output SRT caption file.")
    parser.add_argument("--model", default="small", help="Whisper model size (tiny, base, small, medium).")
    parser.add_argument("--device", default="auto", help="Inference device: auto, cpu, or cuda.")
    parser.add_argument("--compute-type", default="int8", help="Compute type (int8, float16, float32).")
    args = parser.parse_args()

    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)
    audio = load_audio_16k(args.input)
    segments, info = model.transcribe(audio, word_timestamps=True)

    words: list[dict] = []
    full_text_parts: list[str] = []
    for segment in segments:
        full_text_parts.append(segment.text.strip())
        for w in segment.words or []:
            token = w.word.strip()
            if token:
                words.append({
                    "word": token,
                    "start": round(float(w.start), 3),
                    "end": round(float(w.end), 3),
                })

    words = normalize_brand_words(words)

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "language": info.language,
        "duration": round(float(info.duration), 3),
        "text": " ".join(full_text_parts),
        "words": words,
    }
    args.out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    if args.out_srt:
        args.out_srt.parent.mkdir(parents=True, exist_ok=True)
        args.out_srt.write_text(build_srt(words), encoding="utf-8")

    print(f"Transcribed {len(words)} words ({payload['duration']}s) -> {args.out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
