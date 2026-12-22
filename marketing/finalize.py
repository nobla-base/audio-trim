"""Mux silent video + final audio, export poster frames, copy deliverable to Downloads."""
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
OUT = ROOT / "Audelle_Promo_1080p.mp4"

subprocess.run([
    FF, "-y", "-v", "error",
    "-i", str(ROOT / "video_silent.mp4"),
    "-i", str(ROOT / "audio_final.wav"),
    "-map", "0:v:0", "-map", "1:a:0",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
    "-movflags", "+faststart", "-shortest", str(OUT),
], check=True)

# poster frames
for label, ts in (("poster_cta", 91.6), ("poster_editing", 30.2), ("poster_clean", 54.0)):
    subprocess.run([FF, "-y", "-v", "error", "-ss", str(ts), "-i", str(OUT), "-frames:v", "1", str(ROOT / f"{label}.png")], check=True)

dl = Path.home() / "Downloads"
shutil.copy2(OUT, dl / "Audelle_Promo_1080p.mp4")
shutil.copy2(OUT, dl / "Audelle_Promo.mp4")

# probe
p = subprocess.run([FF, "-hide_banner", "-i", str(OUT)], capture_output=True, text=True, encoding="utf-8", errors="ignore")
for line in p.stderr.splitlines():
    if "Duration" in line or "Stream" in line:
        print(line.strip())
print("size MB:", round(OUT.stat().st_size / 1e6, 1))
