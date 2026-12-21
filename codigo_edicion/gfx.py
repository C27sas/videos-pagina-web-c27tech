import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
A = os.environ.get("C27_ASSETS", "/private/tmp/claude-502/s/457860154954/scratchpad/a/")
os.makedirs(A, exist_ok=True)
W, H = 1080, 1920
NAVY = (8, 14, 28); TEAL = (25, 195, 177); YEL = (255, 216, 77); WA = (37, 211, 102)
WHITE = (255, 255, 255); RED = (255, 92, 92)
AV = "/System/Library/Fonts/Avenir Next.ttc"
def F(sz, w="heavy"):
    return ImageFont.truetype(AV, sz, index={"heavy": 8, "bold": 0, "demi": 2, "med": 5}[w])

def save(im, name):
    p = A + name; im.save(p); return p

def tw(d, t, f): return d.textlength(t, font=f)

def bg():
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        k = y / H
        c = (int(8 + 6 * k), int(14 + 34 * k * k + 6 * (1 - k)), int(28 + 30 * k))
        for x in range(W):
            px[x, y] = c
    d = ImageDraw.Draw(im, "RGBA")
    for gx in range(0, W, 54):
        for gy in range(0, H, 54):
            d.ellipse([gx, gy, gx + 3, gy + 3], fill=(255, 255, 255, 22))
    return save(im, "bg.png")

def glow(name, col, size=1000):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([size * .2, size * .2, size * .8, size * .8], fill=col + (150,))
    return save(im.filter(ImageFilter.GaussianBlur(size * .14)), name)

PX, PY, PW, PH, BZ = 240, 308, 600, 1304, 18
def phone():
    # under: shadow + body
    under = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([PX - BZ, PY - BZ + 30, PX + PW + BZ, PY + PH + BZ + 30], 84, fill=(0, 0, 0, 200))
    under = Image.alpha_composite(under, sh.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(under)
    d.rounded_rectangle([PX - BZ - 4, PY - BZ - 4, PX + PW + BZ + 4, PY + PH + BZ + 4], 84, fill=(70, 78, 92, 255))
    d.rounded_rectangle([PX - BZ, PY - BZ, PX + PW + BZ, PY + PH + BZ], 80, fill=(12, 13, 17, 255))
    # side buttons
    d.rounded_rectangle([PX - BZ - 9, PY + 200, PX - BZ - 4, PY + 300], 3, fill=(60, 66, 78, 255))
    d.rounded_rectangle([PX + PW + BZ + 4, PY + 260, PX + PW + BZ + 9, PY + 420], 3, fill=(60, 66, 78, 255))
    save(under, "phone_under.png")
    # mask
    m = Image.new("L", (PW, PH), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, PW - 1, PH - 1], 62, fill=255)
    save(m, "phone_mask.png")
    # over: subtle ring highlight + island
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    do = ImageDraw.Draw(over)
    do.rounded_rectangle([PX - 1, PY - 1, PX + PW, PY + PH], 63, outline=(0, 0, 0, 255), width=3)
    do.rounded_rectangle([PX + PW // 2 - 62, PY + 18, PX + PW // 2 + 62, PY + 18 + 36], 18, fill=(0, 0, 0, 255))
    save(over, "phone_over.png")

def logo(h=60, name="logo_s.png", col2=TEAL):
    f = F(h)
    im = Image.new("RGBA", (int(h * 5.2), int(h * 1.5)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((0, 0), "C27", font=f, fill=WHITE)
    d.text((tw(d, "C27", f), 0), "Tech", font=f, fill=col2)
    return save(im.crop(im.getbbox()), name)

def title(lines, name, kicker=None, size=76, ksz=28):
    """lines: list of list[(text,color)]"""
    f = F(size)
    rows = []
    for ln in lines:
        w = sum(tw(ImageDraw.Draw(Image.new("L", (1, 1))), t, f) for t, c in ln)
        rows.append(w)
    ph = ksz + 18
    kh = ph + 16 if kicker else 0
    im = Image.new("RGBA", (W, kh + int(len(lines) * size * 1.12) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = 0
    if kicker:
        kf = F(ksz, "bold"); kw = tw(d, kicker, kf) + 56
        d.rounded_rectangle([(W - kw) / 2, 0, (W + kw) / 2, ph], ph // 2, fill=TEAL + (255,))
        d.text((W / 2, ph / 2), kicker, font=kf, fill=(5, 20, 30), anchor="mm")
        y = kh
    for ln, w in zip(lines, rows):
        x = (W - w) / 2
        for t, c in ln:
            for dx, dy in [(0, 6), (4, 4), (-4, 4)]:
                d.text((x + dx, y + dy), t, font=f, fill=(0, 0, 0, 170))
            d.text((x, y), t, font=f, fill=c + (255,), stroke_width=0)
            x += tw(d, t, f)
        y += int(size * 1.12)
    return save(im, name), im.size[1]

def chip(text, name, num=None, col=TEAL, kind="num"):
    f = F(40, "bold")
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(tw(d0, text, f)) + 150
    h = 104
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([20, 30, w + 20, h + 30], 52, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, w + 20, h + 20], 52, fill=(255, 255, 255, 245))
    cx, cy = 20 + 56, 20 + h // 2
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=col + (255,))
    if kind == "num":
        d.text((cx, cy + 1), str(num), font=F(38), fill=WHITE, anchor="mm")
    elif kind == "ok":
        d.line([(cx - 15, cy + 1), (cx - 4, cy + 13), (cx + 16, cy - 12)], fill=WHITE, width=9, joint="curve")
    elif kind == "x":
        d.line([(cx - 13, cy - 13), (cx + 13, cy + 13)], fill=WHITE, width=9)
        d.line([(cx + 13, cy - 13), (cx - 13, cy + 13)], fill=WHITE, width=9)
    d.text((cx + 52, cy + 1), text, font=f, fill=(12, 22, 38), anchor="lm")
    return save(im, name), im.size

def subs(words, name):
    """words: list of (text, active_idx) -> png with active word yellow"""
    f = F(76)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    sp = 26
    ws = [tw(d0, t, f) for t in words]
    total = sum(ws) + sp * (len(words) - 1)
    return f, ws, total

def sub_png(words, active, name):
    f, ws, total = subs(words, name)
    im = Image.new("RGBA", (W, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = (W - total) / 2
    for i, (t, w) in enumerate(zip(words, ws)):
        col = YEL if i == active else WHITE
        d.text((x, 95), t, font=f, fill=col, anchor="lm", stroke_width=9, stroke_fill=(0, 0, 0, 255))
        x += w + 26
    return save(im, name)

def shade(name, top=False):
    im = Image.new("RGBA", (W, 760), (0, 0, 0, 0))
    px = im.load()
    for y in range(760):
        k = (y / 760) if not top else (1 - y / 760)
        a = int(150 * (k ** 1.6))
        for x in range(W): px[x, y] = (0, 6, 14, a)
    return save(im, name)

def nametag(name):
    im = Image.new("RGBA", (680, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 679, 149], 30, fill=(8, 14, 28, 215))
    d.rounded_rectangle([0, 0, 14, 149], 7, fill=TEAL + (255,))
    d.text((44, 50), "Felipe", font=F(54), fill=WHITE, anchor="lm")
    d.text((44, 106), "Páginas web para profesionales de la salud", font=F(27, "med"), fill=(190, 205, 220), anchor="lm")
    return save(im, name)

def endcard():
    out = {}
    out["logo"] = logo(150, "end_logo.png")
    p, h = title([[("Páginas web que ", WHITE), ("convierten", YEL)], [("y trabajan por ti", YEL)]], "end_t1.png", kicker="PARA PROFESIONALES DE LA SALUD", size=62)
    out["t1"] = (p, h)
    f = F(44, "demi")
    im = Image.new("RGBA", (W, 430), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, t in enumerate(["Diseño profesional", "Botón directo a WhatsApp", "CRM para organizar a tus pacientes", "Disponible en dos o más idiomas"]):
        y = 40 + i * 100
        d.ellipse([170, y - 30, 230, y + 30], fill=TEAL + (255,))
        d.line([(185, y + 1), (197, y + 13), (217, y - 11)], fill=WHITE, width=8, joint="curve")
        d.text((258, y), t, font=f, fill=WHITE, anchor="lm")
    out["checks"] = save(im, "end_checks.png")
    fl = F(36, "demi"); ft = F(34, "med")
    im = Image.new("RGBA", (W, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W // 2, 24), "EN DOS O MÁS IDIOMAS", font=F(30, "heavy"), fill=YEL + (255,), anchor="mm")
    for i, (code, txt) in enumerate([("EN", "Websites that convert and work for you"), ("PT", "Sites que convertem e trabalham por você"), ("FR", "Des sites qui convertissent et travaillent pour vous")]):
        y = 90 + i * 66
        wtxt = d.textlength(txt, font=ft)
        x0 = (W - (86 + wtxt)) / 2
        d.rounded_rectangle([x0, y - 24, x0 + 66, y + 24], 14, fill=TEAL + (255,))
        d.text((x0 + 33, y), code, font=fl, fill=NAVY + (255,), anchor="mm")
        d.text((x0 + 86, y), txt, font=ft, fill=(225, 235, 245, 255), anchor="lm")
    out["langs"] = save(im, "end_langs.png")
    im = Image.new("RGBA", (860, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([10, 24, 850, 134], 55, fill=WA + (170,))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 14, 850, 124], 55, fill=WA + (255,))
    d.ellipse([46, 36, 108, 98], outline=WHITE, width=7)
    d.polygon([(52, 100), (44, 118), (70, 108)], fill=WHITE)
    d.text((140, 69), "Escríbenos por WhatsApp", font=F(48), fill=WHITE, anchor="lm")
    out["cta"] = save(im, "end_cta.png")
    return out

if __name__ == "__main__":
    bg(); glow("glow_t.png", TEAL); glow("glow_v.png", (92, 80, 220)); phone()
    logo(62, "logo_s.png"); shade("shade_b.png"); shade("shade_t.png", True); nametag("nametag.png")
    print(endcard())


def ticker(text, name):
    f = F(70)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(tw(d0, text, f)) + 100; h = 112
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, w + 10, h + 10], 30, fill=(8, 14, 28, 235))
    d.rounded_rectangle([10, 10, 28, h + 10], 9, fill=YEL + (255,))
    d.text((60, 10 + h / 2 + 2), text, font=f, fill=YEL, anchor="lm")
    return save(im, name)


CX, CY, CW, CH = 60, 440, 960, 950
def card():
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([CX, CY + 24, CX + CW, CY + CH + 24], 44, fill=(0, 0, 0, 210))
    under = sh.filter(ImageFilter.GaussianBlur(36))
    d = ImageDraw.Draw(under)
    d.rounded_rectangle([CX - 4, CY - 4, CX + CW + 4, CY + CH + 4], 48, fill=(90, 105, 125, 255))
    d.rounded_rectangle([CX, CY, CX + CW, CY + CH], 44, fill=(255, 255, 255, 255))
    save(under, "card_under.png")
    m = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, CW - 1, CH - 1], 44, fill=255)
    save(m, "card_mask.png")


def google_logo(name="google_logo.png"):
    cols = {"G": (66, 133, 244), "o1": (234, 67, 53), "o2": (251, 188, 5), "g": (66, 133, 244), "l": (52, 168, 83), "e": (234, 67, 53)}
    f = F(96, "heavy")
    seq = [("G", "G"), ("o", "o1"), ("o", "o2"), ("g", "g"), ("l", "l"), ("e", "e")]
    wd = sum(ImageDraw.Draw(Image.new("RGBA", (10, 10))).textlength(ch, font=f) for ch, _ in seq)
    PW, PH = int(wd + 110), 150
    im = Image.new("RGBA", (PW + 60, PH + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([30, 40, 30 + PW, 40 + PH], 75, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 30, 30 + PW, 30 + PH], 75, fill=(255, 255, 255, 255))
    x = 30 + 55
    for ch, k in seq:
        d.text((x, 30 + PH // 2 + 4), ch, font=f, fill=cols[k], anchor="lm")
        x += d.textlength(ch, font=f)
    return save(im, name)


def callout(name, flag, l1, l2, box_y=850):
    """caja llamativa en el centro + flecha + aro sobre la bandera"""
    import math
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fx, fy = flag
    f1, f2 = F(62, "heavy"), F(44, "demi")
    bw, bh = 880, 220
    bx0 = (W - bw) // 2; by0 = box_y
    # flecha: del borde superior de la caja hacia la bandera
    sx = bx0 + (170 if fx < W / 2 else bw - 170); sy = by0
    ex, ey = fx, fy + 78
    ang = math.atan2(ey - sy, ex - sx)
    L = math.hypot(ex - sx, ey - sy)
    shaft = L - 60
    px, py = -math.sin(ang), math.cos(ang)
    def pt(d, o): return (sx + math.cos(ang) * d + px * o, sy + math.sin(ang) * d + py * o)
    poly = [pt(0, -22), pt(shaft, -22), pt(shaft, -52), pt(L, 0), pt(shaft, 52), pt(shaft, 22), pt(0, 22)]
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 8, y + 12) for x, y in poly], fill=(0, 0, 0, 190))
    ImageDraw.Draw(sh).rounded_rectangle([bx0 + 8, by0 + 14, bx0 + bw + 8, by0 + bh + 14], 54, fill=(0, 0, 0, 190))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.polygon(poly, fill=YEL + (255,), outline=NAVY + (255,), width=5)
    d.ellipse([fx - 78, fy - 62, fx + 78, fy + 62], outline=YEL + (255,), width=10)
    d.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], 54, fill=YEL + (255,), outline=WHITE + (255,), width=6)
    d.text((W // 2, by0 + 80), l1, font=f1, fill=NAVY + (255,), anchor="mm")
    d.text((W // 2, by0 + 158), l2, font=f2, fill=(60, 50, 10, 255), anchor="mm")
    return save(im, name)
