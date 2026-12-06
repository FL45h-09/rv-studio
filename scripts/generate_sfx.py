"""Synthesize clean, royalty-free studio SFX WAVs into raw/sfx/ using numpy + scipy-free DSP."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SR = 48000


def write_wav(path: Path, samples: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = float(np.max(np.abs(samples))) or 1.0
    norm = np.clip(samples / peak * 0.85, -1.0, 1.0)
    pcm = (norm * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def make_whoosh(dur: float = 0.42) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 1, len(t))
    # Simple moving-average lowpass sweep for smooth air whoosh
    env = np.sin(np.pi * (t / dur)) ** 1.6
    kernel = np.ones(24) / 24
    filtered = np.convolve(noise, kernel, mode="same")
    return filtered * env


def make_pop(dur: float = 0.14) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 680 * np.exp(-t * 18) + 180
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 28)
    return np.sin(phase) * env


def make_subdrop(dur: float = 0.65) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 115 * np.exp(-t * 3.8) + 38
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = np.minimum(1.0, t / 0.015) * np.exp(-t * 4.5)
    return np.sin(phase) * env


def make_chime(dur: float = 0.55) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.minimum(1.0, t / 0.01) * np.exp(-t * 7.5)
    sig = 0.6 * np.sin(2 * np.pi * 880 * t) + 0.4 * np.sin(2 * np.pi * 1318.5 * t)
    return sig * env


def make_tick(dur: float = 0.06) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.exp(-t * 75)
    return np.sin(2 * np.pi * 1600 * t) * env


def make_alert(dur: float = 0.35) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.minimum(1.0, t / 0.01) * np.exp(-t * 8.0)
    sig = 0.6 * np.sin(2 * np.pi * 440 * t) + 0.4 * np.sin(2 * np.pi * 466.16 * t)
    return sig * env


def make_editorial_bgm(dur: float = 16.0) -> np.ndarray:
    """Warm, subtle 110 BPM ambient editorial pulse loop for background music."""
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Soft warm pad chord (C2 + G2 + D3 + E3)
    pad = (
        0.45 * np.sin(2 * np.pi * 65.41 * t)
        + 0.30 * np.sin(2 * np.pi * 98.00 * t)
        + 0.15 * np.sin(2 * np.pi * 146.83 * t)
        + 0.10 * np.sin(2 * np.pi * 164.81 * t)
    )
    # Subtle 110 BPM muted pulse
    beat_hz = 110.0 / 60.0
    pulse_env = 0.55 + 0.45 * np.sin(2 * np.pi * beat_hz * t - np.pi / 2)
    # Smooth loop fade at edges (50ms)
    fade_n = int(SR * 0.05)
    fade = np.ones_like(t)
    fade[:fade_n] = np.linspace(0, 1, fade_n)
    fade[-fade_n:] = np.linspace(1, 0, fade_n)
    return pad * pulse_env * fade * 0.35


def main() -> int:
    out = Path("raw/sfx")
    write_wav(out / "whoosh.wav", make_whoosh())
    write_wav(out / "pop.wav", make_pop())
    write_wav(out / "subdrop.wav", make_subdrop())
    write_wav(out / "chime.wav", make_chime())
    write_wav(out / "tick.wav", make_tick())
    write_wav(out / "alert.wav", make_alert())
    write_wav(Path("raw/bgm/editorial-pulse.wav"), make_editorial_bgm())
    print(f"Generated 6 studio SFX files in {out} + raw/bgm/editorial-pulse.wav")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
