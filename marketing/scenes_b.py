from vidlib import *  # noqa: F401,F403
from vidlib import _scaled_icon  # noqa: F401


# =============================================================== SCENE 05 =====
@lru_cache(maxsize=16)
def stem_card_sprite(name, idx, accent):
    w_, h_ = 262, 180
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w_ - 1, h_ - 1), radius=18, fill=(18, 18, 23, 248), outline=(54, 54, 63, 255), width=2)
    d.rounded_rectangle((22, 0, 100, 4), radius=2, fill=(*accent, 255))
    d.text((22, 20), f"STEM {idx + 1:02d}", font=font("mono", 15, 500), fill=(142, 138, 132, 255))
    d.ellipse((w_ - 40, 25, w_ - 26, 39), fill=(*accent, 255))
    d.text((20, 46), name, font=font("play", 38, 560), fill=(*CREAM, 255))
    rng = random.Random(110 + idx)
    bx0, by = 22, 118
    bars = 26
    for i in range(bars):
        env = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(i * 0.55 + idx * 1.3)) * rng.uniform(0.5, 1.0)
        bh = max(5, env * 38)
        d.rounded_rectangle((bx0 + i * 8.0, by + 19 - bh / 2, bx0 + i * 8.0 + 4, by + 19 + bh / 2), radius=2,
                            fill=(*accent, 150))
    d.ellipse((w_ - 52, h_ - 50, w_ - 18, h_ - 16), outline=(*accent, 190), width=2)
    d.polygon([(w_ - 38, h_ - 40), (w_ - 38, h_ - 26), (w_ - 27, h_ - 33)], fill=(*accent, 220))
    return img


def scene_05(t, s):
    vt = t - LEAD
    base = dark_bg("demo").copy()

    # ---------------- left column
    put_text(base, 92, 148, "02 — STEMS & INSTRUMENTS", "mono", 21, 500, GOLD, alpha=fin(vt, 0.0, 0.5), tracking=2.4)
    put_text(base, 90, 186, "Pull it apart.", "play", 82, 590, CREAM, alpha=fin(vt, 0.0, 0.55))
    put_text(base, 90, 284, "Build it back up.", "play_i", 82, 590, MAROON_L, alpha=fin(vt, 1.30, 0.55))
    f_sub = font("geist", 29, 460)
    sub_lines = wrap_text("Split a full song into stems. Or call in a drum kit with one sentence.", f_sub, 560)
    for i, ln in enumerate(sub_lines):
        put_text(base, 94, 412 + i * 42, ln, "geist", 29, 460, MUTED_D, alpha=fin(vt, 0.9, 0.6))

    bullets = [
        ("Vocals · Drums · Bass · Other", 2.38),
        ("Add trap drums — in time & key", 5.60),
        ("No faders required", 9.85),
    ]
    for i, (txt, at) in enumerate(bullets):
        k = a01(vt, at, 0.5)
        if k <= 0:
            continue
        a = ease_out(k)
        y = 600 + i * 82
        xoff = (1 - ease_out(k)) * -22
        comp(base, rrect_sprite(42, 42, 21, (34, 22, 28, 255), (120, 44, 68, 255), 2), 96 + xoff, y, a)
        comp(base, _scaled_icon("check", 24, GOLD), 105 + xoff, y + 9, a)
        put_text(base, 156 + xoff, y + 2, txt, "geist", 31, 520, (238, 233, 226), alpha=a)

    # ---------------- right: stem cards
    put_text(base, 730, 146, "ONE FULL SONG", "mono", 19, 500, MUTED_D, alpha=fin(vt, 1.3, 0.5) * 0.9, tracking=1.8)
    put_text(base, 1850, 146, "→   FOUR STEMS", "mono", 19, 500, GOLD, alpha=fin(vt, 2.3, 0.5) * 0.95, tracking=1.8, align="right")
    stems = [("Vocals", CREAM, 2.40), ("Drums", GOLD, 3.14), ("Bass", MAROON_L, 3.89), ("Other", (124, 152, 164), 4.58)]
    for i, (name, accent, at) in enumerate(stems):
        sc, al = pop(vt, at, 0.55)
        if al <= 0:
            continue
        cx = 730 + 131 + i * (262 + 24)
        cy = 196 + 90 + sin_bob(t, 4, 0.9, phase=i * 0.7) + (1 - ease_out(a01(vt, at, 0.55))) * 26
        sp = stem_card_sprite(name, i, accent)
        draw_shadow(base, cx - 131, cy - 90 + 10, 262, 180, radius=18, blur=18, alpha=120, oy=14)
        zoom_comp(base, sp, cx, cy, sc, al)

    # ---------------- right bottom: drum-kit panel
    pk = a01(vt, 5.32, 0.6)
    if pk > 0:
        pa = ease_out(pk)
        pyoff = (1 - ease_out(pk)) * 34
        px0, py0, pw, ph = 730, 444, 1120, 428
        layer_y = pyoff
        draw_shadow(base, px0, py0 + 12 + layer_y, pw, ph, radius=26, blur=26, alpha=150, oy=20)
        comp(base, rrect_sprite(pw, ph, 26, (14, 14, 18, 242), (46, 46, 55, 255), 2), px0, py0 + layer_y, pa)

        # prompt pill
        active = vt >= 5.95
        pulse = 0.5 + 0.5 * math.sin(t * 4.4)
        po = (int(140 + 70 * pulse), int(40 + 16 * pulse), int(72 + 26 * pulse), 255) if active else (*LINE_D, 255)
        comp(base, rrect_sprite(790, 58, 29, (25, 25, 31, 252), po, 2), 760, 470 + layer_y, pa)
        comp(base, _scaled_icon("spark", 26, GOLD), 782, 486 + layer_y, pa)
        full = "add trap drums"
        nch = int(clamp((vt - 5.95) * 14, 0, len(full)))
        put_text(base, 822, 482 + layer_y, full[:nch], "geist", 30, 520, CREAM, alpha=pa)
        if active and int(t * 2.4) % 2 == 0:
            cw = font("geist", 30, 520).getlength(full[:nch])
            comp(base, rrect_sprite(3, 34, 2, (*GOLD, 255)), 824 + cw, 482 + layer_y + 4, pa)
        # process button
        ready = vt >= 6.75
        btn_fill = (168, 36, 76, 255) if ready else (96, 34, 54, 240)
        comp(base, rrect_sprite(254, 58, 29, btn_fill, (255, 255, 255, 40), 2), 1566, 470 + layer_y, pa)
        put_text(base, 1693, 482 + layer_y, "Process  →", "geist", 28, 560, CREAM, alpha=pa, align="center")

        # kit chips
        kits = ["House", "Techno", "Trap", "Drum & Bass", "EDM", "Hip-hop", "Afrobeat", "Breakbeat"]
        cf = font("geist", 22, 540)
        cx = 760
        chosen = 2
        scan_idx = int((vt - 5.65) / 0.13) % len(kits) if 5.65 <= vt < 6.62 else -1
        for i, kit in enumerate(kits):
            cw = int(cf.getlength(kit)) + 40
            cy = 546 + layer_y
            if vt >= 6.70 and i == chosen:
                fill, outline, tcol = (*MAROON, 255), (255, 255, 255, 60), CREAM
                sc_b, _ = pop(vt, 6.70, 0.4)
                chip = rrect_sprite(cw, 42, 21, fill, outline, 2)
                zoom_comp(base, chip, cx + cw / 2, cy + 21, sc_b, pa)
                zoom_comp(base, _tt(kit, cf, tcol), cx + cw / 2, cy + 21, sc_b, pa)
            elif i == scan_idx:
                comp(base, rrect_sprite(cw, 42, 21, (58, 28, 42, 255), (130, 52, 80, 255), 2), cx, cy, pa)
                comp(base, _tt(kit, cf, (232, 214, 206)), cx, cy, pa)
            else:
                comp(base, rrect_sprite(cw, 42, 21, (22, 22, 27, 255), (50, 50, 59, 255), 2), cx, cy, pa)
                comp(base, _tt(kit, cf, (150, 146, 140)), cx, cy, pa)
            cx += cw + 10

        # step sequencer
        rows = [("KICK", [0, 3, 6, 8, 11, 14], MAROON_L),
                ("SNARE", [4, 12], GOLD),
                ("HAT", list(range(16)), (236, 222, 200)),
                ("PERC", [2, 5, 10, 13], (124, 152, 164))]
        playing = vt >= 7.58
        head = int((vt - 7.58) * 7.2) % 16 if playing else -1
        gx0, gy0, cw, chh, gxap, gyap = 870, 612, 52, 44, 7, 8
        if playing:
            colx = gx0 + head * (cw + gxap)
            comp(base, rrect_sprite(cw + 8, 4 * chh + 3 * gyap + 10, 12, (255, 255, 255, 16)), colx - 4, gy0 + layer_y - 5, pa)
        for r, (lbl, steps, col) in enumerate(rows):
            ry = gy0 + layer_y + r * (chh + gyap)
            put_text(base, 760, ry + 11, lbl, "mono", 17, 500, MUTED_D, alpha=pa, tracking=1.4)
            for c in range(16):
                x = gx0 + c * (cw + gxap)
                on = c in steps
                if on:
                    if playing and c == head:
                        fill = (250, 240, 224, 255)
                    else:
                        dim = 0.82 if playing else 0.46
                        # slight velocity difference for HAT
                        dim *= (1.0 if c % 2 == 0 else 0.72) if lbl == "HAT" else 1.0
                        fill = (int(col[0]), int(col[1]), int(col[2]), int(255 * dim))
                elif playing and c == head:
                    fill = (255, 255, 255, 34)
                else:
                    fill = (26, 26, 32, 255)
                comp(base, rrect_sprite(cw, chh, 9, fill, (44, 44, 52, 255) if not on else None, 1), x, ry, pa)

        # footer
        comp(base, rrect_sprite(10, 10, 5, (*GOLD, 255)), 760, 840 + layer_y, pa)
        put_text(base, 780, 832 + layer_y, "Real recorded drum hits", "geist", 21, 470, (176, 170, 162), alpha=pa)
        for j, (lbl, at) in enumerate([("IN KEY", 9.20), ("IN TIME", 8.72)]):
            if vt >= at:
                a_b = fin(vt, at, 0.4)
                bsp = chip_sprite(lbl, GOLD, (36, 28, 16, 255), (150, 118, 64, 255), 19, 560, 18, 9)
                comp(base, bsp, 1820 - (j + 1) * (bsp.width + 10) + 10, 824 + layer_y, a_b)

    draw_header(base, True, show_url=True)
    draw_captions(base, s["idx"], t)
    return base


@lru_cache(maxsize=256)
def _tt(text, f, color):
    """Tiny text sprite for centering inside pills (keeps the live font object hashable-safe)."""
    tw = int(math.ceil(f.getlength(text)))
    asc, desc = f.getmetrics()
    img = Image.new("RGBA", (tw + 4, asc + desc + 4), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((2, 2), text, font=f, fill=(*color, 255))
    return img


# =============================================================== SCENE 06 =====
@lru_cache(maxsize=32)
def stat_tile_sprite(label, value):
    w_, h_ = 560, 72
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w_ - 1, h_ - 1), radius=16, fill=(17, 17, 22, 245), outline=(50, 50, 59, 255), width=2)
    d.rounded_rectangle((16, 22, 20, 50), radius=2, fill=(*MAROON_L, 255))
    d.text((36, 36), label, font=font("mono", 18, 500), fill=(150, 146, 140, 255), anchor="lm")
    d.text((w_ - 26, 36), value, font=font("geist", 30, 600), fill=(*CREAM, 255), anchor="rm")
    return img


def scene_06(t, s):
    vt = t - LEAD
    base = dark_bg("demo").copy()

    # ---------------- left column
    put_text(base, 92, 148, "03 — FIX MY RECORDING", "mono", 21, 500, GOLD, alpha=fin(vt, 0.0, 0.5), tracking=2.4)
    put_text(base, 90, 184, "Find the flaws.", "play", 86, 590, CREAM, alpha=fin(vt, 0.0, 0.55))
    put_text(base, 90, 282, "Fix only those.", "play_i", 86, 590, MAROON_L, alpha=fin(vt, 1.95, 0.55))
    f_sub = font("geist", 28, 460)
    sub_lines = wrap_text("A measured diagnosis first. Then one click repairs only what is actually wrong.", f_sub, 570)
    for i, ln in enumerate(sub_lines):
        put_text(base, 94, 396 + i * 41, ln, "geist", 28, 460, MUTED_D, alpha=fin(vt, 0.7, 0.6))

    badge = chip_sprite("Runs on your device", (232, 225, 214), (24, 24, 30, 235), (72, 72, 84, 255), 22, 540, 18, 11, False, icon="browser")
    comp(base, badge, 94, 494 + (1 - fin(vt, 1.0, 0.5)) * 10, fin(vt, 1.0, 0.5))

    stats = [("NOISE", "25 dB SNR", 3.06), ("CLIPPING", "none found", 3.68), ("LEVEL", "peak −1.3 dBFS", 4.36)]
    for i, (label, value, at) in enumerate(stats):
        k = a01(vt, at, 0.5)
        if k <= 0:
            continue
        sp = stat_tile_sprite(label, value)
        xoff = (1 - ease_out(k)) * -30
        comp(base, sp, 94 + xoff, 566 + i * 84, ease_out(k))

    # repaired chip
    sc, al = pop(vt, 5.95, 0.55)
    if al > 0:
        chip = rrect_sprite(560, 54, 27, (*MAROON, 255), (255, 255, 255, 46), 2)
        draw_shadow(base, 94, 828, 560, 54, radius=27, blur=18, alpha=130, oy=12)
        zoom_comp(base, chip, 94 + 280, 828 + 27, sc, al)
        zoom_comp(base, _scaled_icon("check", 24, CREAM), 94 + 280 - 196, 828 + 27 - 12, sc, al)
        zoom_comp(base, _tt("Repaired  →  peak −1.0 dBFS", font("geist", 26, 560), CREAM), 94 + 280 + 18, 828 + 27, sc, al)

    # ---------------- right: real product frame (before -> after)
    fw = 1140
    s_ = fw / 1920.0
    f0 = browser_frame("clean_before", "audelle.vercel.app/features/clean", fw, 22)
    f1 = browser_frame("clean_after", "audelle.vercel.app/features/clean", fw, 22)
    fh = f0.height
    chrome_h = max(26, int(round(58 * s_)))
    cx, cy = 1282, 538 + sin_bob(t, 4.5, 0.8)
    k = a01(vt, 0.0, 0.85)
    zoom = (0.965 + 0.035 * ease_out(k)) * (1.0 + 0.032 * ease_in_out(clamp(t / s["D"])))
    al = ease_out(k)
    u = ease_in_out(a01(vt, 6.42, 0.5))
    frame = f0 if u <= 0.001 else (f1 if u >= 0.999 else Image.blend(f0, f1, u))

    draw_shadow(base, cx - fw / 2, cy - fh / 2 + 18, fw, fh, radius=24, blur=40, alpha=190, oy=26)
    if 5.8 < vt < 7.0:
        gl, pad = glow_backdrop(fw, fh, MAROON, 110, 46)
        p = math.sin(math.pi * clamp((vt - 5.8) / 1.2)) * 0.65
        comp(base, gl, cx - fw / 2 - pad, cy - fh / 2 - pad, p)
    zoom_comp(base, frame, cx, cy, zoom, al)

    def scr(ox, oy, fw=fw, fh=fh, zoom=zoom, cx=cx, cy=cy, chrome_h=chrome_h):
        lx = (ox * s_ - fw / 2) * zoom + cx
        ly = (chrome_h + oy * s_ - fh / 2) * zoom + cy
        return lx, ly

    # scan line sweeping the waveform during repair
    sp = a01(vt, 5.92, 0.62)
    if 0 < sp < 1:
        wx0, wx1 = 360, 1545
        wy0, wy1 = 320, 416
        px = wx0 + (wx1 - wx0) * ease_in_out(sp)
        sx, sy0 = scr(px, wy0)
        _, sy1 = scr(px, wy1)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        fade = math.sin(math.pi * clamp((sp - 0.0) / 1.0)) ** 0.5
        ld.rectangle((sx - 3, sy0, sx + 3, sy1), fill=(*GOLD, int(235 * fade)))
        ld.rectangle((sx - 28, sy0, sx - 3, sy1), fill=(*GOLD, int(46 * fade)))
        base.alpha_composite(layer)

    # cursor + click on "Repair this file"
    if 5.35 < vt < 7.0:
        tx, ty = scr(446, 896)
        ck = ease_in_out(a01(vt, 5.45, 0.62))
        sx = 1580 + (tx - 1580) * ck
        sy = 800 + (ty - 800) * ck
        c_al = fin(vt, 5.4, 0.25) * (1 - a01(vt, 6.65, 0.3))
        if vt < 6.6:
            pr = a01(vt, 6.04, 0.5)
            if 0 < pr < 1:
                ripple(base, tx, ty, pr, 8, 52, GOLD, 4)
                ripple(base, tx, ty, clamp(pr * 1.3), 8, 78, CREAM, 2)
        draw_cursor(base, sx, sy, c_al, 1.15)

    draw_header(base, True, show_url=True)
    draw_captions(base, s["idx"], t)
    return base


# =============================================================== SCENE 07 =====
def scene_07(t, s):
    from scenes_a import tilted_frame
    vt = t - LEAD
    base = light_bg("manual").copy()
    comp(base, dot_grid((40, 30, 22), 18, 46), 0, 0, 0.8)

    # left column
    put_text(base, 96, 162, "04 — MANUAL EDITOR", "mono", 21, 500, MAROON, alpha=fin(vt, 0.0, 0.5), tracking=2.4)
    put_text(base, 92, 196, "Hands-on?", "play", 82, 590, INK, alpha=fin(vt, 0.0, 0.55))
    put_text(base, 92, 294, "Have it your way.", "play_i", 82, 590, INK, alpha=fin(vt, 0.9, 0.55))
    f_sub = font("geist", 29, 460)
    sub_lines = wrap_text("A complete manual editor when you want full control — every trim, fade and gain, right on the waveform.", f_sub, 560)
    for i, ln in enumerate(sub_lines):
        put_text(base, 96, 424 + i * 42, ln, "geist", 29, 460, INK_SOFT, alpha=fin(vt, 0.5, 0.6))

    chips = ["Trim", "Cut", "Fade in / out", "Gain", "Normalize", "Speed"]
    x, y, row_h = 96, 606, 66
    for i, label in enumerate(chips):
        sp = chip_sprite(label, INK, (255, 255, 255, 210), (28, 26, 25, 255), 27, 570, 24, 13)
        if x + sp.width > 690:
            x, y = 96, y + row_h
        sc, al = pop(vt, 3.70 + i * 0.13, 0.42)
        if al > 0:
            zoom_comp(base, sp, x + sp.width / 2, y + sp.height / 2, sc, al)
        x += sp.width + 14

    put_text(base, 96, 820, "EVERY EDIT CHAINS. RESET ANY TIME.", "mono", 18, 500, MUTED_L, alpha=fin(vt, 4.6, 0.6) * 0.85, tracking=1.6)

    # right: real manual editor frame
    fw = 1110
    frame = browser_frame("manual", "audelle.vercel.app/features/manual", fw, 22)
    k = a01(vt, 0.0, 0.95)
    if k > 0:
        cx, cy = 1338, 552 + sin_bob(t, 6, 0.85)
        sc = 0.94 + 0.06 * ease_out(k)
        al = ease_out(k)
        plate = rot_sprite(rrect_sprite(fw, frame.height, 30, (*MAROON, 255)), 2.3)
        comp(base, plate, cx - plate.width / 2 + 30, cy - plate.height / 2 + 24, 0.94 * al)
        rot, sh = tilted_frame("manual", "audelle.vercel.app/features/manual", fw, -1.5, 22)
        comp(base, sh, cx - rot.width / 2 + 2, cy - rot.height / 2 + 30, 0.8 * al)
        zoom_comp(base, rot, cx, cy, sc, al)

    draw_header(base, False, show_url=True)
    draw_captions(base, s["idx"], t)
    return base


# =============================================================== SCENE 08 =====
def scene_08(t, s):
    vt = t - LEAD
    base = dark_bg("speed").copy()

    put_text(base, 960, 146, "THE SPEED DIFFERENCE", "mono", 22, 500, GOLD, alpha=fin(vt, 0.0, 0.5), tracking=3.0, align="center")

    # divider
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).line((960, 240, 960, 850), fill=(255, 255, 255, 26), width=2)
    base.alpha_composite(layer)

    # ---- left: by hand
    dim = 1.0 - 0.42 * ease_in_out(a01(vt, 2.65, 0.5))
    a_l = fin(vt, 0.0, 0.55)
    put_text(base, 486, 250, "B Y   H A N D", "mono", 25, 500, (150, 146, 140), alpha=a_l * dim, tracking=2.6, align="center")
    big = "20 min"
    f_big = font("play", 232, 600)
    bw = f_big.getlength(big)
    put_text(base, 486, 322, big, "play", 232, 600, (154, 150, 144), alpha=a_l * dim, align="center")
    sk = ease_out(a01(vt, 2.30, 0.45))
    if sk > 0.01:
        sl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sl).rounded_rectangle((486 - bw / 2 - 14, 462, 486 - bw / 2 - 14 + (bw + 28) * sk, 478), radius=8,
                                              fill=(*MAROON_L, int(255 * dim)))
        base.alpha_composite(sl)
    put_text(base, 486, 640, "menus · plugins · tutorials · re-takes", "geist", 28, 460, (134, 130, 126), alpha=a_l * dim, align="center")

    # ---- right: with Audelle
    if vt >= 2.5:
        a_r = fin(vt, 2.52, 0.45)
        put_text(base, 1434, 250, "W I T H   A U D E L L E", "mono", 25, 500, GOLD, alpha=a_r, tracking=2.6, align="center")
        word = "seconds."
        fw_ = font("play_i", 214, 600).getlength(word)
        # maroon highlight wipe
        wk = ease_out(a01(vt, 2.55, 0.42))
        hl_w = int((fw_ + 96) * wk)
        if hl_w > 8:
            hl = rrect_sprite(hl_w, 172, 30, (*MAROON, 255))
            comp(base, hl, 1434 - (fw_ + 96) / 2, 348, 0.96 * a_r)
        sc, al = pop(vt, 2.58, 0.55)
        sp, ox, oy = text_sprite(word, "play_i", 214, 600, tuple(CREAM), True, 0.0)
        zoom_comp(base, sp, 1434, 460, sc, al * a_r)
        put_text(base, 1434, 646, "type it · hear it · export it", "geist", 28, 460, (216, 208, 200), alpha=fin(vt, 3.0, 0.45), align="center")

    put_text(base, 96, 858, "*Illustrative comparison.", "mono", 18, 500, MUTED_D, alpha=0.62, tracking=0.6)

    draw_header(base, True, show_url=True)
    draw_captions(base, s["idx"], t)
    return base
