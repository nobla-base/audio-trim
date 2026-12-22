"""Build the final soundtrack: neural voice-over + original synth music with ducking."""
from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

ROOT = Path(__file__).resolve().parent
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 48000
TL = json.loads((ROOT / "timeline.json").read_text(encoding="utf-8"))
TOTAL = TL["total"]
N = int((TOTAL + 0.5) * SR)


def decode_f32(path: Path) -> np.ndarray:
    out = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True)
    arr = np.frombuffer(out.stdout, dtype=np.float32)
    return arr.reshape(-1, 2).astype(np.float32)


# ------------------------------------------------------------------ voice ----
vo = np.zeros((N, 2), dtype=np.float32)
for sc in TL["scenes"]:
    mp3 = ROOT / "vo" / f"{sc['id']}.mp3"
    a = decode_f32(mp3)
    start = int(sc["vo"] * SR)
    end = min(N, start + len(a))
    vo[start:end] += a[: end - start]

vo_rms = np.sqrt(np.mean(vo ** 2))
vo_gain = 10 ** ((-17.0 - 20 * np.log10(vo_rms + 1e-9)) / 20)
vo *= vo_gain
peak = np.abs(vo).max()
if peak > 0.97:
    vo *= 0.97 / peak
print(f"VO rms before {20*np.log10(vo_rms):.1f} dB, gain {20*np.log10(vo_gain):.1f} dB, peak now {20*np.log10(np.abs(vo).max()):.1f} dB")


# ------------------------------------------------------------------ music ----
def note_freq(name: str) -> float:
    base = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    if len(name) == 3:
        pitch, octv = name[:2], int(name[2])
    else:
        pitch, octv = name[0], int(name[1])
    midi = 12 * (octv + 1) + base[pitch]
    return 440.0 * 2 ** ((midi - 69) / 12)


BPM = 96.0
BEAT = 60.0 / BPM            # 0.625 s
BAR = 4 * BEAT               # 2.5 s
STEP = BEAT / 4              # 16th = 0.15625 s

PROG = [
    dict(pad=["A2", "E3", "G3", "C4", "E4"], arp=["A4", "C5", "E5", "G5", "B5"], sub="A1"),
    dict(pad=["F2", "C3", "E3", "A3", "C4"], arp=["F4", "C5", "E5", "A5", "C6"], sub="F1"),
    dict(pad=["C3", "G3", "B3", "E4", "G4"], arp=["C5", "E5", "G5", "B5", "D6"], sub="C2"),
    dict(pad=["G2", "D3", "E3", "B3", "D4"], arp=["G4", "B4", "D5", "E5", "G5"], sub="G1"),
]
ARP_PAT = [0, 2, 1, 3, 2, 4, 3, 2]
ARP_VEL = [1.0, 0.62, 0.82, 0.60, 0.92, 0.66, 0.80, 0.58]

music = np.zeros((N, 2), dtype=np.float64)
rng = np.random.default_rng(11)
t_all = np.arange(N) / SR

# --- pad (sustained chords, soft, wide)
for b in range(int(math.ceil(TOTAL / BAR)) + 1):
    ch = PROG[b % 4]
    t0 = b * BAR
    i0 = int(t0 * SR)
    L = int((BAR + 0.7) * SR)
    i1 = min(N, i0 + L)
    if i1 <= i0:
        continue
    tt = np.arange(i1 - i0) / SR
    env = np.minimum(1.0, tt / 0.45) * np.minimum(1.0, np.maximum(0.0, (BAR + 0.65 - tt) / 0.65))
    env = env ** 1.3
    segL = np.zeros(i1 - i0)
    segR = np.zeros(i1 - i0)
    for nname in ch["pad"]:
        f = note_freq(nname)
        for det, pan in ((1.003, 0.35), (0.997, 0.65)):
            ph = rng.uniform(0, 2 * math.pi)
            w = (np.sin(2 * math.pi * f * det * tt + ph)
                 + 0.22 * np.sin(2 * math.pi * 2 * f * det * tt + ph * 1.3)
                 + 0.07 * np.sin(2 * math.pi * 3 * f * det * tt + ph * 0.7))
            segL += w * (1 - pan)
            segR += w * pan
    amp = 0.030 * env / len(ch["pad"])
    music[i0:i1, 0] += segL * amp
    music[i0:i1, 1] += segR * amp

# --- sub bass (root, beats 1 and 2& + 3.5 syncopation)
for b in range(int(math.ceil(TOTAL / BAR)) + 1):
    ch = PROG[b % 4]
    f = note_freq(ch["sub"])
    for beat, dur in ((0.0, 0.62), (1.5, 0.34), (2.0, 0.58), (3.5, 0.32)):
        t0 = b * BAR + beat * BEAT
        i0 = int(t0 * SR)
        L = int(dur * SR)
        i1 = min(N, i0 + L)
        if i1 <= i0:
            continue
        tt = np.arange(i1 - i0) / SR
        env = (1 - np.exp(-tt * 220)) * np.exp(-tt * 4.2) * np.minimum(1.0, (dur - tt) / 0.04).clip(0, 1)
        w = np.sin(2 * math.pi * f * tt) + 0.28 * np.sin(2 * math.pi * 2 * f * tt) * np.exp(-tt * 9)
        s = w * env * 0.16
        music[i0:i1, 0] += s
        music[i0:i1, 1] += s

# --- pluck arpeggio with ping-pong delay
arp = np.zeros((N, 2), dtype=np.float64)
n_bars = int(math.ceil(TOTAL / BAR)) + 1
for b in range(n_bars):
    ch = PROG[b % 4]
    for k, (idx, vel) in enumerate(zip(ARP_PAT, ARP_VEL)):
        t0 = b * BAR + k * 2 * STEP
        i0 = int(t0 * SR)
        L = int(0.75 * SR)
        i1 = min(N, i0 + L)
        if i1 <= i0:
            continue
        tt = np.arange(i1 - i0) / SR
        f = note_freq(ch["arp"][idx % len(ch["arp"])])
        env = (1 - np.exp(-tt * 380)) * np.exp(-tt * 7.5)
        w = np.sin(2 * math.pi * f * tt) + 0.35 * np.sin(2 * math.pi * 2 * f * tt) * np.exp(-tt * 14) \
            + 0.12 * np.sin(2 * math.pi * 3 * f * tt) * np.exp(-tt * 20)
        s = w * env * 0.062 * vel
        pan = 0.5 + 0.28 * (1 if k % 2 == 0 else -1)
        arp[i0:i1, 0] += s * (1 - pan) * 1.5
        arp[i0:i1, 1] += s * pan * 1.5
# ping-pong delay
dly = int(round(3 * STEP * SR))
for k in range(1, 5):
    g = 0.34 ** k
    sh = dly * k
    if sh >= N:
        break
    src = arp[: N - sh]
    ch_a, ch_b = (0, 1) if k % 2 else (1, 0)
    arp[sh:, ch_a] += src[:, 0] * g * 0.7 + src[:, 1] * g * 0.35
    arp[sh:, ch_b] += src[:, 1] * g * 0.7 + src[:, 0] * g * 0.35
music += arp

# --- drums (enter after the reveal, ~10 s)
kick = np.zeros(N, dtype=np.float64)
snare = np.zeros((N, 2), dtype=np.float64)
hats = np.zeros((N, 2), dtype=np.float64)
DRUM_START = 10.0
FULL_START = 17.5
beat_i = 0
t_beat = DRUM_START
while t_beat < TOTAL - 0.2:
    i0 = int(t_beat * SR)
    # kick on every beat
    L = int(0.32 * SR)
    i1 = min(N, i0 + L)
    tt = np.arange(i1 - i0) / SR
    ph = 2 * math.pi * (46 * tt + 80 * (1 - np.exp(-tt * 30)) / 30)
    kick[i0:i1] += np.sin(ph) * np.exp(-tt * 8.5) * (1 - np.exp(-tt * 500)) * 0.44
    # clap/snare on 2 and 4 once the groove is full
    if t_beat >= FULL_START and beat_i % 4 in (1, 3):
        L = int(0.24 * SR)
        i1 = min(N, i0 + L)
        tt = np.arange(i1 - i0) / SR
        noise = rng.standard_normal(i1 - i0)
        hp = noise - np.convolve(noise, np.ones(8) / 8, mode="same")
        lp = np.convolve(hp, np.ones(3) / 3, mode="same")
        s = lp * np.exp(-tt * 20) * 0.16 + np.sin(2 * math.pi * 185 * tt) * np.exp(-tt * 28) * 0.06
        snare[i0:i1, 0] += s
        snare[i0:i1, 1] += s
    # offbeat hats (and 16th ghost)
    for sub, amp in ((2, 0.045), (3, 0.022)):
        if t_beat >= FULL_START:
            t0 = t_beat + sub * STEP
            i0h = int(t0 * SR)
            L = int(0.07 * SR)
            i1h = min(N, i0h + L)
            if i1h > i0h:
                tt = np.arange(i1h - i0h) / SR
                noise = rng.standard_normal(i1h - i0h)
                hh = noise - np.convolve(noise, np.ones(5) / 5, mode="same")
                s = hh * np.exp(-tt * 70) * amp
                pan = 0.35 if (beat_i + sub) % 2 else 0.65
                hats[i0h:i1h, 0] += s * (1 - pan) * 1.6
                hats[i0h:i1h, 1] += s * pan * 1.6
    t_beat += BEAT
    beat_i += 1

# sidechain pump on pad/bass/arp from kick
pump = np.zeros(N, dtype=np.float64)
ph = ((t_all - DRUM_START) / BEAT) % 1.0
active = (t_all >= DRUM_START).astype(np.float64)
pump = active * np.exp(-ph * 5.5) * 0.30
side = 1.0 - pump
music[:, 0] *= side
music[:, 1] *= side
music[:, 0] += kick + snare[:, 0] + hats[:, 0]
music[:, 1] += kick + snare[:, 1] + hats[:, 1]

# gentle tone: one-pole low-pass on music to remove harshness
a = 0.55
for c in range(2):
    col = music[:, c]
    out = np.empty_like(col)
    acc = 0.0
    # vectorised one-pole via lfilter-like recursion in chunks
    bcoef = 1 - a
    for _pass in range(1):
        prev = 0.0
        # use scipy if present, else simple recursive (N ~ 4.5M, pure python too slow) -> use np with cumulative trick
    try:
        from scipy.signal import lfilter  # type: ignore
        out = lfilter([bcoef], [1, -a], col)
    except Exception:
        # fallback: moving average smoothing (no recursion)
        k = 5
        out = np.convolve(col, np.ones(k) / k, mode="same")
    music[:, c] = 0.7 * col + 0.3 * out

# music loudness + fades
music_rms = np.sqrt(np.mean(music ** 2))
MUSIC_TARGET_DB = -27.0
music *= 10 ** ((MUSIC_TARGET_DB - 20 * np.log10(music_rms + 1e-9)) / 20)
fade_in = np.minimum(1.0, t_all / 1.2)
fade_out = np.clip((TOTAL - 0.15 - t_all) / 3.2, 0.0, 1.0) ** 1.4
music *= (fade_in * fade_out)[:, None]

# ------------------------------------------------------- ducking + mixdown ---
def moving_avg(x: np.ndarray, k: int) -> np.ndarray:
    """Fast centred moving average (O(N), edge-padded)."""
    half = k // 2
    xp = np.pad(x, (half, k - half), mode="edge")
    c = np.cumsum(np.insert(xp, 0, 0.0))
    out = (c[k:] - c[:-k]) / k
    return out[: len(x)]


vo_mono = np.abs(vo.mean(axis=1))
env = moving_avg(vo_mono, int(0.05 * SR))
# release smoothing
env_release = moving_avg(env, int(0.28 * SR))
env_s = np.maximum(env, env_release)
env_s = np.clip(env_s / (np.percentile(env_s, 97) + 1e-6), 0, 1)
duck = 1.0 - 0.42 * env_s
# slightly lift the music in gaps
mix = vo.astype(np.float64) + music * duck[:, None] * 1.12

# soft limiter
peak = np.abs(mix).max()
if peak > 0.97:
    mix = np.tanh(mix / peak * 1.15) / math.tanh(1.15) * 0.97
mix_rms = np.sqrt(np.mean(mix ** 2))
print(f"music rms {MUSIC_TARGET_DB:.1f} dB | mix peak {20*np.log10(np.abs(mix).max()):.2f} dB | mix rms {20*np.log10(mix_rms):.1f} dB")


def write_wav(path: Path, data: np.ndarray):
    pcm = np.clip(data, -1, 1)
    pcm = (pcm * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


write_wav(ROOT / "audio_mix.wav", mix)

# EBU R128 loudness normalisation for social platforms
loud = ROOT / "audio_final.wav"
subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(ROOT / "audio_mix.wav"),
                "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-ar", "48000", "-ac", "2", str(loud)], check=True)
print("wrote", loud, f"{loud.stat().st_size / 1e6:.1f} MB")
