#!/usr/bin/env python3
"""Build mix.wav from a cue sheet: synthesized sound effects, optional music and voice, voice ducking.

Usage: python3 sfx.py cues.json mix.wav
       python3 sfx.py --audition out-dir     (one wav per effect)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def bandpass_noise(n, lo, hi):
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    out = np.fft.irfft(spec, n)
    return out / (np.abs(out).max() + 1e-9)


def sweep_filter(noise, f_from, f_to, q=0.7):
    """Time-varying band-pass by overlapping FFT blocks."""
    n, block = len(noise), 2048
    hop = block // 2
    win = np.hanning(block)
    out = np.zeros(n + block)
    padded = np.concatenate([noise, np.zeros(block)])
    f = np.fft.rfftfreq(block, 1 / SR)
    for start in range(0, n, hop):
        p = start / max(1, n - 1)
        centre = f_from * (f_to / f_from) ** p
        width = centre * q
        gain = np.exp(-0.5 * ((f - centre) / width) ** 2)
        out[start:start + block] += np.fft.irfft(np.fft.rfft(padded[start:start + block] * win) * gain, block)
    out = out[:n]
    return out / (np.abs(out).max() + 1e-9)


def stereo(mono, pan_from=0.0, pan_to=0.0, width=0.0):
    pan = np.linspace(pan_from, pan_to, len(mono))
    left, right = mono * np.sqrt((1 - pan) / 2), mono * np.sqrt((1 + pan) / 2)
    if width:
        delay = int(0.012 * SR)
        right = (1 - width) * right + width * np.concatenate([np.zeros(delay), right[:-delay]])
    return np.stack([left, right], 1)


def whoosh(dur=0.45, rise=True):
    t = t_axis(dur)
    env = (t / dur) ** 2.2 if rise else (1 - t / dur) ** 2
    env *= np.minimum(1, (dur - t) / 0.03) if rise else 1
    sig = sweep_filter(rng.standard_normal(len(t)), 300, 5000) * env
    return stereo(sig, -0.7, 0.7, width=0.4)


def riser(dur=1.2):
    t = t_axis(dur)
    env = (t / dur) ** 1.6 * np.minimum(1, (dur - t) / 0.02)
    tone = np.sin(2 * np.pi * np.cumsum(200 * (10 ** (t / dur))) / SR)
    noise = sweep_filter(rng.standard_normal(len(t)), 400, 9000)
    return stereo((0.5 * tone + noise) * env * 0.8, width=0.6)


def boom(dur=1.4, f0=60, f1=36):
    t = t_axis(dur)
    freq = f1 + (f0 - f1) * np.exp(-t * 6)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 2.6)
    click = bandpass_noise(len(t), 1500, 9000) * np.exp(-t * 90) * 0.5
    sig = np.tanh(1.6 * (body + click))
    return stereo(sig)


def hit(dur=0.35):
    t = t_axis(dur)
    freq = 50 + 110 * np.exp(-t * 30)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 11)
    click = bandpass_noise(len(t), 2000, 8000) * np.exp(-t * 160) * 0.4
    return stereo(np.tanh(1.4 * (body + click)))


def tick():
    t = t_axis(0.03)
    sig = bandpass_noise(len(t), 2500, 7000) * np.exp(-t * 260)
    return stereo(sig * 0.6, rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2))


def typing(dur=0.6, rate=20):
    out = np.zeros((int(dur * SR) + SR // 10, 2))
    for k in range(int(dur * rate)):
        at = int((k / rate + rng.uniform(-0.008, 0.008)) * SR)
        clip = tick() * rng.uniform(0.6, 1.0)
        at = max(0, at)
        out[at:at + len(clip)] += clip[: len(out) - at]
    return out


def pop(dur=0.09):
    t = t_axis(dur)
    freq = 700 + 900 * (t / dur)
    sig = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 45)
    return stereo(sig * 0.7, rng.uniform(-0.4, 0.4))


def shimmer(dur=0.8, density=60):
    out = np.zeros((int(dur * SR) + SR // 5, 2))
    for _ in range(int(dur * density)):
        t = t_axis(rng.uniform(0.04, 0.12))
        grain = np.sin(2 * np.pi * rng.uniform(3000, 8000) * t) * np.exp(-t * 40)
        at = int(rng.uniform(0, dur) * SR)
        out[at:at + len(t)] += stereo(grain * rng.uniform(0.2, 0.5), rng.uniform(-1, 1))
    env = np.linspace(1, 0.3, len(out))[:, None]
    return out * env


def swell(dur=0.7):
    t = t_axis(dur)
    sig = sweep_filter(rng.standard_normal(len(t)), 6000, 400) * np.exp(-t * 4)
    return stereo(sig, 0.8, -0.8, width=0.5)


def pulse(dur=8.0, bpm=88):
    out = np.zeros((int(dur * SR) + SR, 2))
    step = 60 / bpm
    beat = hit(0.5) * 0.9
    for k in range(int(dur / step) + 1):
        at = int(k * step * SR)
        out[at:at + len(beat)] += beat[: len(out) - at]
    return out[: int(dur * SR)]


# Effects that peak at the end end on the cue time (they lead into the cut); the rest start on it.
EFFECTS = {
    "whoosh": (whoosh, "end"), "riser": (riser, "end"), "swell": (swell, "start"),
    "boom": (boom, "start"), "hit": (hit, "start"), "tick": (tick, "start"), "typing": (typing, "start"),
    "pop": (pop, "start"), "shimmer": (shimmer, "start"), "pulse": (pulse, "start"),
}


def load(path, start=0.0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-ac", "2", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def db(g):
    return 10 ** (g / 20)


def place(bus, clip, at):
    at = int(round(at * SR))
    if at < 0:
        clip, at = clip[-at:], 0
    end = min(len(bus), at + len(clip))
    if end > at:
        bus[at:end] += clip[: end - at]


def envelope(sig, win=0.05):
    n = int(win * SR)
    power = np.convolve((sig ** 2).mean(1), np.ones(n) / n, "same")
    return np.sqrt(power)


def build(cue_file, out):
    spec = json.loads(Path(cue_file).read_text())
    base = Path(cue_file).parent
    total = int(spec["duration"] * SR)
    sfx_bus, music_bus, voice_bus = (np.zeros((total, 2)) for _ in range(3))

    for cue in spec.get("cues", []):
        fn, anchor = EFFECTS[cue["sfx"]]
        clip = fn(**cue.get("args", {}))
        at = cue["t"] - (len(clip) / SR if anchor == "end" else 0)
        place(sfx_bus, clip * db(cue.get("gain", -6)), at)
    for key, bus in (("music", music_bus), ("voice", voice_bus)):
        if spec.get(key):
            src = spec[key]
            place(bus, load(str(base / src["file"]), src.get("from", 0)) * db(src.get("gain", 0)), src.get("at", 0))

    if spec.get("voice") and spec.get("music"):
        talking = envelope(voice_bus) > db(-40)
        duck = np.convolve(talking.astype(float), np.ones(int(0.15 * SR)) / int(0.15 * SR), "same")
        music_bus *= (1 - duck * (1 - db(spec.get("duck", -8))))[:, None]

    fade = int(spec.get("fadeOut", 0.4) * SR)
    mix = sfx_bus + music_bus + voice_bus
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    tmp = Path(out).with_suffix(".raw")
    mix.astype(np.float32).tofile(tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(tmp),
                    "-af", "loudnorm=I=-14:TP=-1:LRA=11", "-ar", str(SR), out], check=True)
    tmp.unlink()


def audition(folder):
    Path(folder).mkdir(parents=True, exist_ok=True)
    for name in EFFECTS:
        if name == "pulse":
            continue
        clip = EFFECTS[name][0]()
        clip = np.concatenate([clip, np.zeros((SR // 4, 2))]) / (np.abs(clip).max() + 1e-9) * 0.8
        raw = Path(folder) / f"{name}.raw"
        clip.astype(np.float32).tofile(raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw),
                        str(Path(folder) / f"{name}.wav")], check=True)
        raw.unlink()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--audition":
        audition(sys.argv[2])
    elif len(sys.argv) == 3:
        build(sys.argv[1], sys.argv[2])
    else:
        sys.exit(__doc__)
