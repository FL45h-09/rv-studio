"""Master final video with FFmpeg: voiceover, timestamped SFX cues, BGM ducking, and -14 LUFS loudnorm."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from _env import ensure_tools_on_path

ensure_tools_on_path()


def next_versioned_path(path: Path) -> Path:
    """Return path with -v1, -v2, ... suffix, picking the next unused version."""
    stem = path.stem
    parent = path.parent
    suffix = path.suffix
    n = 1
    while True:
        candidate = parent / f"{stem}-v{n}{suffix}"
        if not candidate.exists():
            return candidate
        n += 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Master final video + audio + SFX into export/.")
    parser.add_argument("--video", type=Path, required=True, help="Rendered video input (e.g. from HyperFrames).")
    parser.add_argument("--voice", type=Path, required=True, help="Voiceover audio file.")
    parser.add_argument("--bgm", type=Path, help="Optional background music track (looped & ducked under voice).")
    parser.add_argument("--bgm-volume", type=float, default=0.14, help="BGM base volume before ducking (default: 0.14).")
    parser.add_argument("--sfx-cues", type=Path, help="Optional JSON file of [{file, at, volume}] SFX cues.")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Final output MP4 path in export/.")
    parser.add_argument("--version", action="store_true", help="Auto-append -v1, -v2, ... to output filename.")
    args = parser.parse_args()

    out_path = next_versioned_path(args.output) if args.version else args.output
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cues: list[dict] = []
    if args.sfx_cues and args.sfx_cues.is_file():
        cues = json.loads(args.sfx_cues.read_text(encoding="utf-8"))

    cmd = ["ffmpeg", "-y", "-i", str(args.video), "-i", str(args.voice)]
    filter_parts = ["[1:a]aresample=48000,apad=pad_dur=0.2[vo]"]
    mix_labels = ["[vo]"]
    next_idx = 2

    if args.bgm:
        cmd.extend(["-stream_loop", "-1", "-i", str(args.bgm)])
        filter_parts.append(f"[{next_idx}:a]aresample=48000,volume={args.bgm_volume}[bgm_raw]")
        filter_parts.append(
            "[bgm_raw][vo]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=350[bgm_ducked]"
        )
        mix_labels.append("[bgm_ducked]")
        next_idx += 1

    for i, cue in enumerate(cues):
        sfx_path = Path(cue["file"])
        if not sfx_path.is_file():
            continue
        delay_ms = max(0, int(round(float(cue.get("at", 0.0)) * 1000)))
        vol = float(cue.get("volume", 0.55))
        cmd.extend(["-i", str(sfx_path)])
        label = f"sfx{i}"
        filter_parts.append(
            f"[{next_idx}:a]aresample=48000,volume={vol},adelay={delay_ms}|{delay_ms}[{label}]"
        )
        mix_labels.append(f"[{label}]")
        next_idx += 1

    if len(mix_labels) == 1:
        filter_parts.append("[vo]loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    else:
        inputs_str = "".join(mix_labels)
        filter_parts.append(
            f"{inputs_str}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
            f"loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        )

    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", "0:v:0",
        "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        str(out_path),
    ])

    subprocess.run(cmd, check=True)
    print(f"Mastered export: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
