"""Render the README / social thumbnail (clickable demo poster) from the CTA scene."""
from pathlib import Path

import vidlib as v
from PIL import Image

ROOT = Path(__file__).resolve().parent


def main():
    s = v.SCENES[10]
    v.set_captions(False)
    frame = v.scene_11(s["D"] - 0.7, s)  # final card, all elements settled, no caption pill
    v.set_captions(True)

    # watch badge
    pw, ph = 590, 88
    px, py = (v.W - pw) // 2, 946
    shadow = v.rrect_sprite(pw, ph, 44, (0, 0, 0, 0))
    v.draw_shadow(frame, px, py, pw, ph, radius=44, blur=26, alpha=150, oy=16)
    v.comp(frame, v.rrect_sprite(pw, ph, 44, (10, 10, 12, 205), (228, 184, 116, 220), 2), px, py)
    # play circle
    cx, cy = px + 62, py + ph // 2
    v.comp(frame, v.rrect_sprite(54, 54, 27, (*v.MAROON, 255)), cx - 27, cy - 27)
    tri = Image.new("RGBA", (26, 28), (0, 0, 0, 0))
    from PIL import ImageDraw
    ImageDraw.Draw(tri).polygon([(8, 5), (8, 23), (22, 14)], fill=(*v.CREAM, 255))
    v.comp(frame, tri, cx - 11, cy - 14)
    v.put_text(frame, px + 112, py + 22, "WATCH THE DEMO   ·   1:34", "geist", 33, 600, v.CREAM, tracking=1.6)

    out = frame.convert("RGB").resize((1600, 900), Image.LANCZOS)
    out.save(ROOT / "demo-thumbnail.png", optimize=True)
    print("wrote", ROOT / "demo-thumbnail.png", f"{(ROOT / 'demo-thumbnail.png').stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
