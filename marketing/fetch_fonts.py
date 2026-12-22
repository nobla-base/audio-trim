"""Download the open-source fonts used by the renderer (Playfair Display, Geist, Geist Mono).

Run this once before rebuilding the video: `python fetch_fonts.py`
"""
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
FONTS = ROOT / "fonts"
FONTS.mkdir(exist_ok=True)

FILES = {
    "PlayfairDisplay.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf",
    "PlayfairDisplay-Italic.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf",
    "Geist.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/geist/Geist%5Bwght%5D.ttf",
    "GeistMono.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/geistmono/GeistMono%5Bwght%5D.ttf",
}

for name, url in FILES.items():
    dest = FONTS / name
    if dest.exists() and dest.stat().st_size > 20_000:
        print("have", name)
        continue
    print("fetch", name)
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as r:
        dest.write_bytes(r.read())
    print("  ", dest.stat().st_size, "bytes")
