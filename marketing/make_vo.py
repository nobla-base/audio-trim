import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

OUT = Path(r"C:\Lohit\software\audio-trim\marketing\vo")
OUT.mkdir(parents=True, exist_ok=True)
VOICE = "en-US-AndrewNeural"
RATE = "+5%"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

SCENES = [
    ("s01_hook", "Editing audio shouldn't feel like piloting a spaceship. But most audio software still looks like this."),
    ("s02_problem", "Reaper and desktop studios are powerful tools. They also come with a maze of menus, plugins and eight-hour tutorials. For a new artist, that's where ideas go to die."),
    ("s03_reveal", "Meet Audelle. An A I audio editor that runs right in your browser. No download. No sign up. No setup."),
    ("s04_smart", "Instead of clicking through menus, you just type. Trim the intro. Set the tempo to one hundred and twenty-eight. Plain English becomes a real edit in seconds."),
    ("s05_stems", "Drop in a full song and pull it apart: vocals, drums, bass, everything else. Or just type, add trap drums, and a beat plays along in time and key. No fader required."),
    ("s06_clean", "Recorded in a noisy room? Audelle measures the damage: noise, clipping, level. Then it repairs it in one click, and shows you exactly what it fixed."),
    ("s07_manual", "And if you want full control, there's a complete manual editor right here, with every trim, fade and gain."),
    ("s08_speed", "What takes twenty minutes of menu-diving by hand, takes seconds here."),
    ("s09_noinstall", "Nothing to install. No account. No sign-up screen. Just open your browser and start editing."),
    ("s10_who", "Podcasters, content creators, indie artists, film editors. Anyone who works with sound."),
    ("s11_cta", "Audelle. Upgrade your sound, bit by bit. Try it free, in your browser, at audelle dot vercel dot app."),
]


def duration(path: Path) -> float:
    out = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    for line in out.stderr.splitlines():
        if "Duration:" in line:
            t = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


async def synth(sid: str, text: str):
    mp3 = OUT / f"{sid}.mp3"
    comm = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "offset": round(chunk["offset"] / 1e7, 3),
                    "duration": round(chunk["duration"] / 1e7, 3),
                })
    return words


async def main():
    meta = []
    for sid, text in SCENES:
        words = await synth(sid, text)
        mp3 = OUT / f"{sid}.mp3"
        d = duration(mp3)
        meta.append({"id": sid, "text": text, "mp3": str(mp3), "duration": round(d, 2), "words": words})
        print(f"{sid:14s} {d:5.2f}s  {len(words):2d} words  {text[:46]}")
    total = sum(m["duration"] for m in meta)
    print("TOTAL VO:", round(total, 1), "s")
    (OUT / "vo_meta.json").write_text(json.dumps({"voice": VOICE, "rate": RATE, "scenes": meta, "total": round(total, 1)}, indent=2), encoding="utf-8")


asyncio.run(main())
