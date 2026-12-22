"""Build the README autoplay teaser GIF (12s highlight reel) from the final MP4."""
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
SRC = ROOT / "Audelle_Promo_1080p.mp4"
OUT = ROOT / "demo-preview.gif"

SEGS = [  # (start, duration)
    (3.95, 2.0),    # hook: "Most audio software still looks like this."
    (20.30, 3.5),   # reveal: Audelle + home page + "No download" / "No sign up" chips
    (42.45, 3.5),   # stems & drums: "add trap drums" + beat grid
    (54.35, 2.2),   # Fix My Recording: click -> scan -> repaired
    (88.20, 3.0),   # CTA: upgrade your sound + URL pill
]
XF = 0.3

inputs = []
for ss, dur in SEGS:
    inputs += ["-ss", str(ss), "-t", str(dur), "-i", str(SRC)]

parts = []
for i in range(len(SEGS)):
    parts.append(f"[{i}:v]fps=12,scale=880:495:flags=lanczos,setsar=1[v{i}]")

prev = "v0"
cum = SEGS[0][1]
for i in range(1, len(SEGS)):
    off = round(cum - XF, 3)
    out = f"x{i}"
    parts.append(f"[{prev}][v{i}]xfade=transition=fade:duration={XF}:offset={off}[{out}]")
    prev = out
    cum = cum + SEGS[i][1] - XF

parts.append(f"[{prev}]split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle[out]")

cmd = [FF, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(parts), "-map", "[out]", "-loop", "0", str(OUT)]
subprocess.run(cmd, check=True)
print("wrote", OUT, f"{OUT.stat().st_size / 1e6:.2f} MB", "duration", round(cum, 2), "s")
