"""Generate voiceover audio using Edge-TTS (default, +14% natural pace), ElevenLabs, or Piper (offline)."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from _env import ensure_tools_on_path
from glossary_in import normalize_for_tts

ensure_tools_on_path()

DEFAULT_VOICE = "hi-IN-MadhurNeural"
DEFAULT_RATE = "+14%"
VOICE_POOL = {
    ("hinglish", "male"): "hi-IN-MadhurNeural",
    ("hinglish", "female"): "hi-IN-SwaraNeural",
    ("en", "male"): "en-IN-PrabhatNeural",
    ("en", "female"): "en-IN-NeerjaExpressiveNeural",
}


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


async def generate_edge_tts(
    text: str, output_path: Path, voice: str, rate: str, pitch: str
) -> None:
    import edge_tts

    last_err: Exception | None = None
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
            await communicate.save(str(output_path))
            return
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Edge-TTS failed after 3 attempts: {last_err}")


def generate_elevenlabs_tts(text: str, output_path: Path, voice_id: str) -> None:
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY not found in environment or .env")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = json.dumps({
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.78},
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        output_path.write_bytes(resp.read())


def generate_piper_tts(text: str, output_path: Path, model_path: str | None) -> None:
    piper_bin = shutil.which("piper")
    if not piper_bin:
        raise RuntimeError(
            "Piper CLI not found on PATH. Install or pass an Edge-TTS voice without --provider piper."
        )
    if not model_path:
        raise ValueError("--piper-model is required when using --provider piper.")
    wav_out = output_path.with_suffix(".wav")
    subprocess.run(
        [piper_bin, "--model", model_path, "--output_file", str(wav_out)],
        input=text,
        text=True,
        check=True,
    )
    if output_path.suffix.lower() != ".wav":
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(wav_out), str(output_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wav_out.unlink(missing_ok=True)


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Generate voiceover audio.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="Inline script text to speak.")
    group.add_argument("--text-file", type=Path, help="Path to UTF-8 script text file.")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output audio path (.mp3/.wav).")
    parser.add_argument("--provider", choices=["edge", "elevenlabs", "piper"], default="edge")
    parser.add_argument("--lang", choices=["auto", "hinglish", "en", "random"], default="auto", help="Language voice pool (hinglish, en, or random).")
    parser.add_argument("--gender", choices=["auto", "male", "female", "random"], default="auto", help="Select male, female, or random Indian voice (for edge).")
    parser.add_argument("--voice", default=None, help=f"Edge-TTS voice or ElevenLabs voice_id (default: {DEFAULT_VOICE}).")
    parser.add_argument("--rate", default=DEFAULT_RATE, help="Speech rate adjustment (default: +14%%).")
    parser.add_argument("--pitch", default="+0Hz", help="Pitch adjustment, e.g. +2Hz.")
    parser.add_argument("--offline", action="store_true", help="Alias for --provider piper.")
    parser.add_argument("--piper-model", help="Path to Piper .onnx voice model (for piper).")
    args = parser.parse_args()

    text = args.text if args.text is not None else args.text_file.read_text(encoding="utf-8").strip()
    if not text:
        print("Error: input text is empty.", file=sys.stderr)
        return 1

    provider = "piper" if args.offline else args.provider
    lang = random.choice(["hinglish", "en"]) if args.lang == "random" else ("hinglish" if args.lang == "auto" else args.lang)
    gender = random.choice(["male", "female"]) if args.gender in ("random", "auto") and not args.voice else args.gender
    voice = args.voice
    if not voice:
        voice = VOICE_POOL.get((lang, gender), DEFAULT_VOICE)

    text = normalize_for_tts(text, voice=voice)
    args.output.parent.mkdir(parents=True, exist_ok=True)

    if provider == "piper":
        generate_piper_tts(text, args.output, args.piper_model)
    elif provider == "elevenlabs":
        generate_elevenlabs_tts(text, args.output, voice)
    else:
        asyncio.run(generate_edge_tts(text, args.output, voice, args.rate, args.pitch))

    print(f"Saved voiceover ({provider}, lang={lang}, gender={gender}, voice={voice}, rate={args.rate}): {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
