from vidlib import *  # noqa: F401,F403
from vidlib import _scaled_icon  # noqa: F401


# =============================================================== SCENE 01 =====
def scene_01(t, s):
    vt = t - LEAD
    base = dark_bg("hook").copy()
    p2 = fin(vt, 2.92, 0.7)
    # chaotic DAW panels behind
    alpha = 0.30 + 0.50 * p2
    scale = 1.0 + 0.045 * ease_in_out(a01(vt, 2.8, 4.2)) + 0.008 * math.sin(t * 0.6)
    zoom_comp(base, chaos_canvas(), 960 + 12 * math.sin(t * 0.33), 540 + 6 * math.sin(t * 0.27), scale, alpha)

    # ---- phase 1 statement
    out1 = 1 - ease_in_out(a01(vt, 2.78, 0.42))
    if out1 > 0.01:
        a1 = fin(vt, 0.0, 0.6) * out1
        slide = (1 - ease_out(a01(vt, 0.0, 0.8))) * 36
        # dark vignette plate behind text for legibility
        plate = glow_backdrop(1500, 420, (8, 8, 10), 150, 70)
        comp(base, plate[0], 960 - 750 - plate[1], 400 - 210 - plate[1], 0.9 * out1)
        put_text(base, 960, 330 + slide, "Editing audio shouldn't", "play", 122, 560, CREAM, alpha=a1, align="center")
        # line 2: "feel like piloting a " + italic gold "spaceship."
        w1 = text_width("feel like piloting a ", "play", 122, 560)
        w2 = text_width("spaceship.", "play_i", 122, 560)
        x0 = 960 - (w1 + w2) / 2
        a_l2 = fin(vt, 0.55, 0.6) * out1
        put_text(base, x0, 468 + slide * 0.7, "feel like piloting a ", "play", 122, 560, CREAM, alpha=a_l2)
        a_sp = fin(vt, 1.72, 0.5) * out1
        put_text(base, x0 + w1, 468 + slide * 0.7 + (1 - a_sp) * 26, "spaceship.", "play_i", 122, 560, GOLD, alpha=a_sp)

    # ---- phase 2 statement
    if p2 > 0.01:
        a2 = fin(vt, 2.95, 0.55)
        rise = (1 - ease_out(a01(vt, 2.95, 0.7))) * 34
        plate = glow_backdrop(1480, 330, (8, 8, 10), 225, 70)
        comp(base, plate[0], 960 - 740 - plate[1], 250 - 165 - plate[1], 0.95 * a2)
        put_text(base, 960, 168 + rise, "Most audio software", "play", 80, 560, CREAM, alpha=a2, align="center")
        put_text(base, 960, 260 + rise, "still looks like this.", "play_i", 80, 560, GOLD, alpha=fin(vt, 3.35, 0.55), align="center")
        # tiny arrow hint
        a3 = fin(vt, 3.7, 0.5)
        put_text(base, 960, 386 + rise, "↓   T O   T H E   M E N U S   B E L O W", "mono", 18, 500, (222, 214, 202), alpha=0.7 * a3, align="center", tracking=2.2)

    draw_header(base, True, show_url=False)
    draw_captions(base, s["idx"], t)
    return base


# =============================================================== SCENE 02 =====
@lru_cache(maxsize=1)
def daw_mock():
    w_, h_ = 1000, 720
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bg, line = (13, 14, 18, 250), (66, 70, 84, 255)
    d.rounded_rectangle((1, 1, w_ - 2, h_ - 2), radius=16, fill=bg, outline=line, width=2)
    # title bar
    d.rounded_rectangle((2, 2, w_ - 3, 46), radius=14, fill=(25, 26, 32, 255))
    d.rectangle((2, 30, w_ - 3, 46), fill=(25, 26, 32, 255))
    for i, col in enumerate([(196, 80, 84), (214, 168, 90), (104, 160, 118)]):
        d.ellipse((18 + i * 20, 17, 30 + i * 20, 29), fill=(*col, 240))
    d.text((w_ / 2, 23), "Desktop Audio Studio  —  project_session", font=font("geist", 17, 520), fill=(160, 162, 170, 255), anchor="mm")
    # menu bar
    menus = ["File", "Edit", "View", "Insert", "Item", "Track", "Options", "Actions", "Help"]
    d.rectangle((2, 47, w_ - 3, 82), fill=(20, 21, 26, 255))
    mx = 22
    for m in menus:
        d.text((mx, 64), m, font=font("geist", 15, 480), fill=(148, 150, 158, 255), anchor="lm")
        mx += int(font("geist", 15, 480).getlength(m)) + 20
    # toolbar
    d.rectangle((2, 83, w_ - 3, 124), fill=(17, 18, 23, 255))
    bx = 18
    for i in range(15):
        bw = 30 if i % 4 else 44
        col = (44, 46, 56, 255) if i != 7 else (96, 30, 52, 255)
        d.rounded_rectangle((bx, 93, bx + bw, 114), radius=5, fill=col, outline=(70, 74, 88, 255), width=1)
        bx += bw + 8
    # ruler
    tx0 = 122
    d.rectangle((2, 125, w_ - 3, 152), fill=(16, 17, 21, 255))
    d.rectangle((2, 125, tx0, h_ - 44), fill=(18, 19, 24, 255))
    for i in range(0, 26):
        x = tx0 + i * (w_ - tx0 - 12) / 25
        d.line((x, 152 - (12 if i % 5 == 0 else 6), x, 152), fill=(110, 114, 126, 255), width=1)
        if i % 5 == 0:
            d.text((x + 4, 131), f"{i // 5 + 1}.1", font=font("mono", 10, 500), fill=(110, 114, 126, 255))
    # tracks
    lane_top, lane_h = 153, 78
    rng = random.Random(42)
    for tr in range(6):
        y0 = lane_top + tr * lane_h
        d.rectangle((2, y0, w_ - 3, y0 + lane_h), fill=(13, 14, 18, 255) if tr % 2 == 0 else (16, 17, 22, 255))
        d.line((2, y0, w_ - 3, y0), fill=(36, 38, 48, 255), width=1)
        d.rectangle((2, y0 + 1, tx0 - 1, y0 + lane_h - 1), fill=(22, 23, 29, 255))
        d.text((16, y0 + 16), f"TRACK {tr + 1:02d}", font=font("mono", 11, 500), fill=(150, 152, 160, 255))
        for k in range(3):
            d.rounded_rectangle((16 + k * 24, y0 + 38, 32 + k * 24, y0 + 52), radius=3, fill=(40, 42, 52, 255), outline=(66, 70, 84, 255))
        d.line((tx0 - 1, y0, tx0 - 1, y0 + lane_h), fill=(40, 42, 54, 255), width=1)
        x = tx0 + 8 + rng.randint(0, 24)
        palette = [(46, 62, 78), (86, 42, 58), (66, 56, 38), (40, 64, 58), (58, 46, 74)]
        while x < w_ - 40:
            cw = rng.randint(70, 190)
            cw = min(cw, w_ - 16 - x)
            col = palette[rng.randrange(len(palette))]
            d.rounded_rectangle((x, y0 + 7, x + cw, y0 + lane_h - 8), radius=5, fill=(*col, 235), outline=(95, 102, 120, 120), width=1)
            for b in range(int(cw / 5) - 1):
                bh = rng.uniform(0.12, 0.82) * (lane_h - 26)
                bx = x + 7 + b * 5
                if bx < x + cw - 5:
                    cy = y0 + lane_h / 2
                    d.line((bx, cy - bh / 2, bx, cy + bh / 2), fill=(180, 188, 204, 150), width=2)
            x += cw + rng.randint(4, 20)
    # transport bar
    d.rectangle((2, h_ - 45, w_ - 3, h_ - 2), fill=(22, 23, 29, 255))
    d.rounded_rectangle((16, h_ - 35, 48, h_ - 12), radius=4, fill=(40, 42, 52, 255), outline=(74, 78, 92, 255))
    d.rounded_rectangle((56, h_ - 35, 88, h_ - 12), radius=4, fill=(40, 42, 52, 255), outline=(74, 78, 92, 255))
    d.rounded_rectangle((104, h_ - 35, 124, h_ - 12), radius=4, fill=(140, 29, 64, 255))
    d.text((138, h_ - 23), "00:00:00.000", font=font("mono", 14, 500), fill=(190, 190, 194, 255), anchor="lm")
    d.text((w_ - 18, h_ - 23), "48 kHz · 24-bit · 214 plugins scanned", font=font("mono", 12, 500), fill=(120, 122, 132, 255), anchor="rm")
    # playhead
    phx = tx0 + 0.42 * (w_ - tx0 - 12)
    d.line((phx, 128, phx, h_ - 45), fill=(214, 74, 112, 255), width=2)
    mask = Image.new("L", (w_, h_), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w_ - 1, h_ - 1), radius=16, fill=255)
    img.putalpha(mask)
    return img


def scene_02(t, s):
    vt = t - LEAD
    base = dark_bg("problem").copy()
    # ---- left column
    put_text(base, 96, 148, "VS. REAPER & DESKTOP DAWS", "mono", 21, 500, GOLD, alpha=fin(vt, 0.0, 0.5), tracking=2.4)
    put_text(base, 92, 188, "Powerful.", "play", 88, 580, CREAM, alpha=fin(vt, 0.05, 0.55))
    put_text(base, 92, 290, "Painful to learn.", "play_i", 88, 580, MAROON_L, alpha=fin(vt, 2.95, 0.55))

    rows = [
        ("A maze of menus & plugins", 3.92, False),
        ("Eight-hour tutorials", 5.60, False),
        ("Where new ideas go to die", 7.95, True),
    ]
    for i, (txt, at, em) in enumerate(rows):
        k = a01(vt, at, 0.5)
        a = ease_out(k)
        if a <= 0.01:
            continue
        y = 470 + i * 92
        xoff = (1 - ease_out(k)) * -26
        # dot
        dot = rrect_sprite(14, 14, 7, (*MAROON_L, 255))
        comp(base, dot, 98 + xoff, y + 18, a)
        if em:
            put_text(base, 150 + xoff, y, txt, "play_i", 42, 520, (244, 196, 208), alpha=a)
        else:
            put_text(base, 150 + xoff, y + 2, txt, "geist", 34, 520, (236, 231, 224), alpha=a)
        # thin rule
        ln = rrect_sprite(560, 1, 0, (255, 255, 255, 22))
        comp(base, ln, 96, y + 68, a)

    # ---- right: mock DAW window
    win = daw_mock()
    ww = 946
    wh = int(win.height * ww / win.width)
    win_s = win.resize((ww, wh), Image.LANCZOS)
    wx, wy = 878, 196
    zoom = 1.0 + 0.03 * ease_in_out(a01(vt, 0.0, 10.0))
    draw_shadow(base, wx, wy + 10, ww, wh, radius=18, blur=34, alpha=190, ox=0, oy=26)
    zoom_comp(base, win_s, wx + ww / 2, wy + wh / 2 + 4 * math.sin(t * 0.8), zoom, fin(vt, 0.0, 0.8) * 0.96)

    # ---- plug-in windows popping in with each pain point
    floats = [
        ("eq", 300, 232, 1548, 142, -6.0, 3.92),
        ("menu", 286, 306, 800, 482, 5.0, 5.60),
        ("dialog", 336, 220, 1408, 612, -4.0, 8.05),
    ]
    for kind, pw, ph, px, py, ang, at in floats:
        k = a01(vt, at, 0.55)
        if k <= 0:
            continue
        sc, al = pop(vt, at, 0.55)
        sp = chaos_panel(kind, pw, ph, ang)
        bob = sin_bob(t, 5.0, 0.85, phase=px * 0.01)
        draw_shadow(base, px + (sp.width - pw) / 2, py + 14, pw, ph, radius=14, blur=22, alpha=150, ox=6, oy=16)
        zoom_comp(base, sp, px + sp.width / 2, py + sp.height / 2 + bob, sc, al)

    draw_header(base, True, show_url=False)
    draw_captions(base, s["idx"], t)
    return base


# =============================================================== SCENE 03 =====
@lru_cache(maxsize=8)
def tilted_frame(key, url, w_, angle, radius=20):
    fr = browser_frame(key, url, w_, radius)
    rot = rot_sprite(fr, angle)
    sh = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    sh.putalpha(rot.getchannel("A").point(lambda v: int(v * 0.5)))
    sh = sh.filter(ImageFilter.GaussianBlur(26))
    return rot, sh


def scene_03(t, s):
    vt = t - LEAD
    base = light_bg("warm").copy()
    comp(base, dot_grid((40, 30, 22), 20, 46), 0, 0, fin(vt, 0.0, 0.8))

    # ---- left copy
    put_text(base, 96, 164, "MEET THE NEW WAY", "mono", 21, 500, MAROON, alpha=fin(vt, 0.0, 0.5), tracking=2.6)
    slide = (1 - ease_out(a01(vt, 0.0, 0.75))) * 40
    rich_line(base, 90, 208 + slide, [
        {"text": "Audelle", "kind": "play", "size": 210, "weight": 600, "color": INK},
        {"text": ".", "kind": "play", "size": 210, "weight": 600, "color": MAROON},
    ], fin(vt, 0.0, 0.65))

    a_sub = fin(vt, 1.25, 0.6)
    put_text(base, 100, 500, "The AI audio editor that lives", "geist", 37, 450, INK_SOFT, alpha=a_sub)
    put_text(base, 100, 548, "right in your browser.", "geist", 37, 450, INK_SOFT, alpha=a_sub)

    chips = [("No download", 3.94), ("No sign up", 5.10), ("No setup", 6.20)]
    cx = 100
    for label, at in chips:
        sp = chip_sprite(label, INK, (255, 255, 255, 215), (26, 24, 23, 255), 28, 570, 23, 13, True, MAROON)
        sc, al = pop(vt, at, 0.5)
        if al > 0:
            zoom_comp(base, sp, cx + sp.width / 2, 660 + sp.height / 2, sc, al)
        cx += sp.width + 14

    # ---- right: home screenshot in browser frame
    key, url, fw = "home", "audelle.vercel.app", 985
    fr = browser_frame(key, url, fw, 22)
    fh = fr.height
    k = a01(vt, 0.02, 0.95)
    if k > 0:
        cx, cy = 1424, 566 + sin_bob(t, 7, 0.85)
        sc = 0.93 + 0.07 * ease_out(k)
        al = ease_out(k)
        # maroon back plate
        plate = rot_sprite(rrect_sprite(fw, fh, 30, (*MAROON, 255)), 2.2)
        comp(base, plate, cx - plate.width / 2 + 34, cy - plate.height / 2 + 28, 0.92 * al)
        rot, sh = tilted_frame(key, url, fw, -2.4, 22)
        comp(base, sh, cx - rot.width / 2 + 4, cy - rot.height / 2 + 34, 0.85 * al)
        zoom_comp(base, rot, cx, cy, sc, al)

    # subtle floating badge
    a_b = fin(vt, 1.6, 0.6)
    if a_b > 0.01:
        badge = chip_sprite("AI audio editing", WHITE, (18, 18, 22, 244), (255, 255, 255, 40), 27, 560, 22, 13, False, icon="spark")
        bx, by = 120, 800 + sin_bob(t, 4, 1.1)
        draw_shadow(base, bx, by, badge.width, badge.height, radius=badge.height // 2, blur=16, alpha=110, oy=10)
        zoom_comp(base, badge, bx + badge.width / 2, by + badge.height / 2, 1.0, a_b)

    draw_header(base, False, show_url=True)
    draw_captions(base, s["idx"], t)
    return base


# =============================================================== SCENE 04 =====
def _draw_typed(base, lines, nchars, x, y, kind="geist", size=32, weight=520, color=CREAM, line_h=46):
    """Draw the first nchars of wrapped lines; return caret position (x, y, line_h)."""
    f = font(kind, size, weight)
    space = f.getlength(" ")
    remaining = nchars
    caret = (x, y)
    for li, (line, lw) in enumerate(lines):
        if remaining <= 0:
            break
        cx = x
        for wd, ww in line:
            if remaining <= 0:
                break
            take = min(len(wd), remaining)
            part = wd[:take]
            put_text(base, cx, y + li * line_h, part, kind, size, weight, color)
            cx += f.getlength(part)
            remaining -= take
            if take < len(wd):
                caret = (cx, y + li * line_h)
                remaining = 0
                break
            if remaining > 0:
                cx += space
            caret = (cx - (space if remaining > 0 else 0), y + li * line_h)
    return caret


@lru_cache(maxsize=16)
def _check_row_sprite(text, size=29):
    f = font("geist", size, 530)
    tw = int(f.getlength(text))
    r = 18
    w_ = r * 2 + 16 + tw + 6
    h_ = 44
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, (h_ - 2 * r) / 2 + 2, 2 * r, (h_ - 2 * r) / 2 + 2 + 2 * r), fill=(*MAROON, 255))
    comp(img, _scaled_icon("check", 24, CREAM), r - 12, h_ / 2 - 10, 1.0)
    d.text((2 * r + 16, h_ / 2), text, font=f, fill=(*CREAM, 255), anchor="lm")
    return img


def scene_04(t, s):
    vt = t - LEAD
    base = dark_bg("demo").copy()

    # ---------------- left column
    put_text(base, 92, 148, "01 — SMART EDITING", "mono", 21, 500, GOLD, alpha=fin(vt, 0.0, 0.5), tracking=2.4)
    put_text(base, 90, 184, "Just type it.", "play", 92, 590, CREAM, alpha=fin(vt, 0.0, 0.55))
    put_text(base, 94, 308, "Plain English becomes a real edit.", "geist", 31, 460, MUTED_D, alpha=fin(vt, 0.35, 0.55))

    # prompt card
    card_x, card_y, card_w, card_h = 92, 410, 616, 176
    active = vt >= 1.8
    pulse = 0.5 + 0.5 * math.sin(t * 4.2)
    if active:
        gl, pad = glow_backdrop(card_w, card_h, MAROON, 120, 36)
        comp(base, gl, card_x - pad, card_y - pad, 0.75 * fin(vt, 1.8, 0.5))
    outline = (int(150 + 70 * pulse), int(38 + 20 * pulse), int(74 + 30 * pulse), 255) if active else (*LINE_D, 255)
    comp(base, rrect_sprite(card_w, card_h, 22, (20, 20, 25, 250), outline, 2), card_x, card_y)
    put_text(base, card_x + 30, card_y + 22, "P R O M P T", "mono", 16, 500, MUTED_D, tracking=1.4)

    full = "Trim the intro, then set the tempo to 128 BPM"
    lines, _ = wrap_lines(full, "geist", 33, 520, card_w - 64)
    nch = int(clamp((vt - 1.95) * 17.5, 0, len(full)))
    if vt >= 1.95:
        caret_x, caret_y = _draw_typed(base, lines, nch, card_x + 30, card_y + 62, size=33, weight=520, color=CREAM, line_h=46)
        if active and (nch < len(full) or int(t * 2.2) % 2 == 0):
            caret = rrect_sprite(3, 38, 2, (*GOLD, 255))
            comp(base, caret, caret_x + 4, caret_y + 3)
    elif active:
        pass

    # status rows
    rows = [("Intro trimmed", 2.95), ("Tempo set to 128 BPM", 5.05)]
    for i, (txt, at) in enumerate(rows):
        k = a01(vt, at, 0.45)
        if k <= 0:
            continue
        sp = _check_row_sprite(txt, 29)
        comp(base, sp, 98 - (1 - ease_out(k)) * 22, 634 + i * 64, ease_out(k))

    put_text(base, 96, 842, "ONE PROMPT   →   REAL WAV EXPORT", "mono", 18, 500, MUTED_D, alpha=fin(vt, 6.0, 0.6) * 0.8, tracking=1.8)

    # ---------------- right: real product frame
    fw = 1126
    frame = browser_frame("editing_typed", "audelle.vercel.app/features/editing", fw, 22)
    fh = frame.height
    cx, cy = 1286, 548
    cy += sin_bob(t, 4.5, 0.85)
    k = a01(vt, 0.0, 0.8)
    sc = 0.965 + 0.035 * ease_out(k) + 0.04 * ease_in_out(clamp(t / s["D"]))
    al = ease_out(k)
    draw_shadow(base, cx - fw / 2, cy - fh / 2 + 18, fw, fh, radius=24, blur=40, alpha=190, oy=26)
    zoom_comp(base, frame, cx, cy, sc, al)

    # highlight around the prompt bar in the screenshot
    a_hl = fin(vt, 1.95, 0.45)
    if a_hl > 0.01:
        ox0, oy0 = 326, 986
        ox1, oy1 = 1786, 1072
        s_ = fw / 1920.0
        chrome_h = max(26, int(round(58 * s_)))
        lx0 = (ox0 * s_ - fw / 2) * sc + cx
        lx1 = (ox1 * s_ - fw / 2) * sc + cx
        ly0 = (chrome_h + oy0 * s_ - fh / 2) * sc + cy
        ly1 = (chrome_h + oy1 * s_ - fh / 2) * sc + cy
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        a_line = int(a_hl * (170 + 70 * pulse))
        ImageDraw.Draw(layer).rounded_rectangle((lx0, ly0, lx1, ly1), radius=12, outline=(*GOLD, a_line), width=3)
        base.alpha_composite(layer)

    # cursor drifting to the prompt bar
    cur_k = ease_in_out(a01(vt, 1.35, 0.85))
    if cur_k > 0:
        px = 1660 + (1545 - 1660) * cur_k
        py = 870 + (826 - 870) * cur_k
        a_c = fin(vt, 1.35, 0.3)
        draw_cursor(base, px, py, a_c * 0.96, 1.15)

    draw_header(base, True, show_url=True)
    draw_captions(base, s["idx"], t)
    return base
