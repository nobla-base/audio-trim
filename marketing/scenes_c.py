from vidlib import *  # noqa: F401,F403
from vidlib import _scaled_icon  # noqa: F401


# =============================================================== SCENE 09 =====
@lru_cache(maxsize=8)
def fact_card_sprite(num, title, body1, body2, footer, icon, dark=True):
    w_, h_ = 560, 380
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if dark:
        bg, outline, fg, muted, accent = (14, 14, 18, 255), (52, 52, 61, 255), CREAM, (188, 182, 174), GOLD
    else:
        bg, outline, fg, muted, accent = (*MAROON, 255), (255, 255, 255, 46), CREAM, (244, 222, 228), GOLD
    d.rounded_rectangle((0, 0, w_ - 1, h_ - 1), radius=26, fill=bg, outline=outline, width=2)
    d.text((38, 34), num, font=font("mono", 21, 500), fill=(*(accent if not dark else (150, 146, 140)), 255))
    icon_sp = _scaled_icon(icon, 66, tuple(fg))
    comp(img, icon_sp, w_ - 38 - 66, 28, 0.92)
    d = ImageDraw.Draw(img)
    d.text((36, 128), title, font=font("play", 62, 600), fill=(*fg, 255))
    d.text((40, 224), body1, font=font("geist", 28, 460), fill=(*muted, 255))
    d.text((40, 264), body2, font=font("geist", 28, 460), fill=(*muted, 255))
    d.text((40, 328), footer, font=font("mono", 17, 500), fill=(*accent, 255))
    return img


def _just_open_card(typed, t):
    """Card 3 with a typed URL."""
    w_, h_ = 560, 380
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w_ - 1, h_ - 1), radius=26, fill=(*MAROON, 255), outline=(255, 255, 255, 46), width=2)
    d.text((38, 34), "03", font=font("mono", 21, 500), fill=(*GOLD, 255))
    comp(img, _scaled_icon("arrow_ur", 66, CREAM), w_ - 38 - 66, 28, 0.95)
    d = ImageDraw.Draw(img)
    d.text((36, 128), "Just open", font=font("play", 62, 600), fill=(*CREAM, 255))
    # URL box
    d.rounded_rectangle((36, 222, w_ - 36, 300), radius=16, fill=(106, 20, 48, 255), outline=(255, 255, 255, 48), width=2)
    d.text((58, 244), typed, font=font("geist", 38, 600), fill=(*CREAM, 255))
    cw = font("geist", 38, 600).getlength(typed)
    if int(t * 2.4) % 2 == 0:
        d.rounded_rectangle((58 + cw + 5, 252, 61 + cw + 5, 288), radius=2, fill=(*GOLD, 255))
    comp(img, _scaled_icon("arrow_r", 34, CREAM), w_ - 36 - 52, 244, 0.95)
    d = ImageDraw.Draw(img)
    d.text((40, 328), "AND START EDITING", font=font("mono", 17, 500), fill=(*GOLD, 255))
    return img


def scene_09(t, s):
    vt = t - LEAD
    base = light_bg("clean").copy()
    comp(base, dot_grid((40, 30, 22), 18, 46), 0, 0, fin(vt, 0.0, 0.8))

    put_text(base, 96, 150, "ZERO FRICTION", "mono", 21, 500, MAROON, alpha=fin(vt, 0.0, 0.5), tracking=2.6)
    put_text(base, 92, 184, "Start in seconds.", "play", 94, 590, INK, alpha=fin(vt, 0.0, 0.55))
    put_text(base, 92, 290, "Nothing to install.", "play_i", 94, 590, INK, alpha=fin(vt, 1.30, 0.55))

    cards = [
        ("01", "No install", "Open a tab. That's the setup.", "No download, no installer, no wait.", "OPENS IN YOUR BROWSER", "browser", 0.12, True),
        ("02", "No account", "No passwords. No sign-up screens.", "Just you and your audio.", "ZERO LOGIN", "user_off", 1.42, True),
    ]
    xs = [96, 688]
    for i, (num, title, b1, b2, footer, icon, at, dk) in enumerate(cards):
        sc, al = pop(vt, at, 0.55)
        if al <= 0:
            continue
        cx, cy = xs[i] + 280, 458 + 190 + (1 - ease_out(a01(vt, at, 0.55))) * 28
        draw_shadow(base, cx - 280, cy - 190 + 16, 560, 380, radius=26, blur=30, alpha=95, oy=22)
        sp = fact_card_sprite(num, title, b1, b2, footer, icon, dk)
        zoom_comp(base, sp, cx, cy, sc, al)

    # card 3 — just open + typed URL
    at3 = 3.68
    sc, al = pop(vt, at3, 0.55)
    if al > 0:
        full = "audelle.vercel.app"
        nch = int(clamp((vt - 4.85) * 18, 0, len(full)))
        typed = full[:nch]
        cx, cy = 1280 + 280, 458 + 190 + (1 - ease_out(a01(vt, at3, 0.55))) * 28
        draw_shadow(base, cx - 280, cy - 190 + 16, 560, 380, radius=26, blur=30, alpha=120, oy=22)
        sp = _just_open_card(typed, t)
        zoom_comp(base, sp, cx, cy, sc, al)

    draw_header(base, False, show_url=True)
    draw_captions(base, s["idx"], t)
    return base


# =============================================================== SCENE 10 =====
@lru_cache(maxsize=8)
def role_card_sprite(num, title, lines, icon, accent, tag):
    w_, h_ = 414, 368
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w_ - 1, h_ - 1), radius=24, fill=(17, 17, 22, 248), outline=(50, 50, 59, 255), width=2)
    d.rounded_rectangle((32, 0, 96, 4), radius=2, fill=(*accent, 255))
    d.text((32, 28), num, font=font("mono", 21, 500), fill=(146, 142, 136, 255))
    comp(img, _scaled_icon(icon, 62, tuple(accent)), w_ - 32 - 62, 24, 0.96)
    d = ImageDraw.Draw(img)
    d.text((30, 142), title, font=font("play", 47, 590), fill=(*CREAM, 255))
    for i, ln in enumerate(lines):
        d.text((32, 226 + i * 37), ln, font=font("geist", 26, 460), fill=(184, 178, 170, 255))
    d.text((32, 322), tag, font=font("mono", 17, 500), fill=(*accent, 255))
    return img


def scene_10(t, s):
    vt = t - LEAD
    base = dark_bg("who").copy()

    put_text(base, 96, 148, "BUILT FOR EVERY CREATOR", "mono", 21, 500, GOLD, alpha=fin(vt, 0.0, 0.5), tracking=2.4)
    put_text(base, 92, 184, "Anyone who works", "play", 94, 590, CREAM, alpha=fin(vt, 0.0, 0.55))
    a2 = fin(vt, 4.22, 0.55)
    put_text(base, 92, 290, "with sound.", "play_i", 94, 590, MAROON_L, alpha=a2)
    # gold underline grows under "with sound."
    uk = ease_out(a01(vt, 4.30, 0.6))
    uw = text_width("with sound.", "play_i", 94, 590) * uk
    if uw >= 6:
        comp(base, rrect_sprite(int(uw), 5, 3, (*GOLD, 255)), 100, 404, 0.9)

    roles = [
        ("01", "Podcasters", ["Clean voice, cut dead air,", "level the mix in a click."], "mic", GOLD, "VOICE FIRST", 0.08),
        ("02", "Content creators", ["Fast edits for every upload,", "without the learning curve."], "video", MAROON_L, "FAST TURNAROUND", 1.12),
        ("03", "Indie artists", ["Stems, drums and mix fixes", "all in one place."], "note", GOLD, "ALL-IN-ONE STUDIO", 2.29),
        ("04", "Film editors", ["Dialogue cleanup, multiple", "takes and timing."], "film", MAROON_L, "PICTURE READY", 3.17),
    ]
    xs = [96, 536, 976, 1416]
    for i, (num, title, lines, icon, accent, tag, at) in enumerate(roles):
        sc, al = pop(vt, at, 0.55)
        if al <= 0:
            continue
        cx = xs[i] + 207
        cy = 474 + 184 + (1 - ease_out(a01(vt, at, 0.55))) * 30 + sin_bob(t, 3.0, 0.8, phase=i * 1.1)
        draw_shadow(base, cx - 207, cy - 184 + 14, 414, 368, radius=24, blur=26, alpha=150, oy=20)
        sp = role_card_sprite(num, title, tuple(lines), icon, accent, tag)
        zoom_comp(base, sp, cx, cy, sc, al)

    draw_header(base, True, show_url=True)
    draw_captions(base, s["idx"], t)
    return base


# =============================================================== SCENE 11 =====
@lru_cache(maxsize=4)
def cta_pill_sprite():
    pw, ph = 736, 100
    img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=50, fill=(*MAROON, 255), outline=(255, 255, 255, 70), width=2)
    label = "audelle.vercel.app"
    f = font("geist", 49, 620)
    lw = f.getlength(label)
    aw = 46
    gap = 22
    sx = (pw - (lw + gap + aw)) / 2
    d.text((sx, ph / 2), label, font=f, fill=(*CREAM, 255), anchor="lm")
    comp(img, _scaled_icon("arrow_r", aw, CREAM), sx + lw + gap, ph / 2 - aw / 2, 0.95)
    return img


def scene_11(t, s):
    vt = t - LEAD
    base = dark_bg("cta").copy()

    # soft breathing glow behind the headline
    p = 0.5 + 0.5 * math.sin(t * 0.9)
    gl, pad = glow_backdrop(1500, 620, (150, 34, 66), 60, 90)
    comp(base, gl, 960 - 750 - pad, 420 - 310 - pad, 0.30 + 0.14 * p)

    # logo lock-up
    a_logo = fin(vt, 0.0, 0.55)
    ly = 92 - (1 - a_logo) * 18
    f_logo = font("geist", 42, 620)
    lw = f_logo.getlength("Audelle")
    gx = 960 - (68 + 16 + lw) / 2
    comp(base, logo_mark_sprite(68, dark=False), gx, ly, a_logo)
    put_text(base, gx + 84, ly + 12, "Audelle", "geist", 42, 620, CREAM, alpha=a_logo)

    # headline
    a_h1 = fin(vt, 0.82, 0.6)
    if a_h1 > 0:
        rise = (1 - ease_out(a01(vt, 0.82, 0.75))) * 36
        put_text(base, 960, 190 + rise, "upgrade your sound.", "play", 148, 600, CREAM, alpha=a_h1, align="center")
    a_h2 = fin(vt, 2.12, 0.55)
    if a_h2 > 0:
        sc, al = pop(vt, 2.12, 0.6)
        sp, ox, oy = text_sprite("bit by bit.", "play_i", 148, 600, tuple(GOLD), True, 0.0)
        zoom_comp(base, sp, 960, 478, sc, a_h2)

    # subline
    put_text(base, 960, 590, "The AI audio editor for everyone who works with sound.", "geist", 31, 460,
             (214, 207, 198), alpha=fin(vt, 1.15, 0.6), align="center")

    # feature chips
    chips = ["Smart editing", "Stems & drums", "Fix My Recording", "Manual editor", "Studio"]
    sprites = [chip_sprite(c, (240, 234, 226), (255, 255, 255, 14), (255, 255, 255, 62), 25, 520, 22, 11) for c in chips]
    gap = 12
    total = sum(sp.width for sp in sprites) + gap * (len(sprites) - 1)
    x = 960 - total / 2
    for i, sp in enumerate(sprites):
        sc, al = pop(vt, 3.12 + i * 0.07, 0.45)
        if al > 0:
            zoom_comp(base, sp, x + sp.width / 2, 648 + sp.height / 2, sc, al)
        x += sp.width + gap

    # URL pill
    a_url = fin(vt, 3.45, 0.5)
    if a_url > 0:
        sc, _ = pop(vt, 3.45, 0.6)
        pulse = 1.0 + 0.05 * math.sin(math.pi * clamp((vt - 5.0) / 0.75)) if vt >= 5.0 else 1.0
        sc *= pulse * (1.0 + 0.012 * math.sin(t * 5.2) * clamp((vt - 5.0) / 0.5))
        pcx, pcy = 960, 776
        g2, pad2 = glow_backdrop(736, 100, (170, 40, 78), 130, 54)
        comp(base, g2, pcx - 368 - pad2, pcy - 50 - pad2, 0.55 * a_url)
        zoom_comp(base, cta_pill_sprite(), pcx, pcy, sc, a_url)
        # ripples around the pill when the URL is spoken
        for at in (5.02, 5.55, 6.02):
            pr = a01(vt, at, 0.6)
            if 0 < pr < 1:
                rw, rh = 736 + 44 * ease_out(pr), 100 + 44 * ease_out(pr)
                layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(layer).rounded_rectangle((pcx - rw / 2, pcy - rh / 2, pcx + rw / 2, pcy + rh / 2),
                                                        radius=int(rh / 2), outline=(*GOLD, int(170 * (1 - pr))), width=3)
                base.alpha_composite(layer)
    # trust line
    put_text(base, 960, 854, "NO SIGN-UP   ·   NO INSTALL   ·   WORKS IN YOUR BROWSER", "mono", 21, 500,
             (226, 218, 208), alpha=fin(vt, 3.65, 0.6) * 0.78, tracking=2.4, align="center")

    draw_captions(base, s["idx"], t)
    return base
