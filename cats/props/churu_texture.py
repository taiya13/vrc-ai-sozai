"""Generate a Churu-homage stick-pouch label texture (original brand, no trademark)."""
from PIL import Image, ImageDraw, ImageFont
import math, os

OUT = "/tmp/claude-0/-home-user/332065f6-7523-50ac-9dfd-a640708c8da8/scratchpad/out"
FONT = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"

W, H = 1400, 340
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

RED = (208, 32, 34)
RED_D = (170, 20, 24)
YEL = (247, 205, 46)
YEL_D = (236, 176, 30)
WHITE = (252, 250, 246)

def f(sz):
    return ImageFont.truetype(FONT, sz)

# ---- rounded-rect full red background ----
d.rounded_rectangle([0, 0, W - 1, H - 1], radius=90, fill=RED)
# subtle darker band top & bottom for a printed feel
d.rounded_rectangle([0, 0, W - 1, H - 1], radius=90, outline=RED_D, width=6)

# ---- yellow wavy "fish flow" streaks across the middle ----
def wavy(y0, amp, thick, col, phase=0.0):
    pts = []
    for x in range(-20, W + 20, 12):
        y = y0 + amp * math.sin(x * 0.011 + phase)
        pts.append((x, y))
    d.line(pts, fill=col, width=thick, joint="curve")

wavy(70, 26, 22, YEL, 0.0)
wavy(96, 26, 10, YEL_D, 0.4)
wavy(268, 24, 22, YEL, 1.6)
wavy(292, 24, 10, YEL_D, 2.0)

# small stylized fish silhouettes riding the top streak
def fish(cx, cy, s, col):
    body = [(cx - s, cy), (cx, cy - s * 0.5), (cx + s, cy), (cx, cy + s * 0.5)]
    d.polygon(body, fill=col)
    d.polygon([(cx + s * 0.8, cy), (cx + s * 1.5, cy - s * 0.5),
               (cx + s * 1.5, cy + s * 0.5)], fill=col)
for fx in (150, 500, 1150):
    fish(fx, 70, 20, YEL_D)

# ---- center white banner (cloud) behind the logo for legibility ----
def blob(cx, cy, rx, ry, col):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
bx, by = 430, 175
for (ox, oy, rx, ry) in [(-150, 0, 130, 92), (0, -8, 175, 100), (150, 0, 140, 92),
                          (-60, -40, 110, 80), (70, -40, 110, 80),
                          (-60, 46, 110, 74), (70, 46, 110, 74)]:
    blob(bx + ox, by + oy, rx, ry, WHITE)

# ---- LOGO (original brand, not CIAO/Churu) ----
# main: とろにゃ〜ん  / script: Toronyan / small brand: もぐにゃ
def text_center(cx, cy, s, font, fill, stroke=0, stroke_fill=None, anchor="mm"):
    d.text((cx, cy), s, font=font, fill=fill, anchor=anchor,
           stroke_width=stroke, stroke_fill=stroke_fill)

# small brand pill top-left of banner
d.rounded_rectangle([bx - 150, by - 118, bx - 6, by - 76], radius=20, fill=RED)
text_center(bx - 78, by - 97, "もぐにゃ", f(30), WHITE)

# main logo
text_center(bx, by - 8, "とろにゃ〜ん", f(84), RED, stroke=8, stroke_fill=WHITE)
# script accent underline
text_center(bx, by + 66, "Toronyan", f(40), YEL_D, stroke=4, stroke_fill=WHITE)
text_center(bx, by + 108, "ねこ用おやつ", f(26), RED_D)

# ---- chibi (deformed) cat in white circle on the right ----
ccx, ccy, cr = 980, 170, 132
d.ellipse([ccx - cr, ccy - cr, ccx + cr, ccy + cr], fill=WHITE, outline=YEL, width=8)

def tabby_cat(cx, cy, s):
    """茶キジトラ白の似顔絵(正面向き)。写真の猫がモデル。"""
    fur = (180, 148, 108)       # brown tabby base
    fur_d = (120, 92, 60)       # darker stripe
    fur_l = (214, 190, 150)     # light highlight
    white = (250, 248, 244)     # white muzzle/chest
    line = (74, 56, 44)
    pink = (226, 150, 150)
    nose = (196, 118, 120)
    green = (150, 176, 92)      # green eyes
    from PIL import Image as _I
    from PIL import ImageDraw as _ID
    # draw on an oversampled layer then paste (smoother)
    S = 3
    lw, lh = int(s * 3.2 * S), int(s * 3.4 * S)
    lay = _I.new("RGBA", (lw, lh), (0, 0, 0, 0))
    p = _ID.Draw(lay)
    def L(x, y): return (int((x - (cx - s * 1.6)) * S), int((y - (cy - s * 1.7)) * S))
    def ell(bb, **k): p.ellipse([L(bb[0], bb[1]), L(bb[2], bb[3])], **k)
    def poly(pts, **k): p.polygon([L(x, y) for x, y in pts], **k)
    def ln(pts, **k):
        k = dict(k); k["width"] = int(k.get("width", 1) * S)
        p.line([L(x, y) for x, y in pts], **k)

    # ears (outer brown, inner pink)
    for sgn in (-1, 1):
        ex = cx + sgn * s * 0.66
        ey = cy - s * 0.72
        poly([(ex - s * 0.42, ey + s * 0.30), (ex + s * 0.40, ey + s * 0.32),
              (ex + sgn * 0.06 * s, ey - s * 0.44)], fill=fur, outline=line)
        poly([(ex - s * 0.20, ey + s * 0.20), (ex + s * 0.20, ey + s * 0.21),
              (ex + sgn * 0.03 * s, ey - s * 0.16)], fill=pink)
        # ear tufts
        poly([(ex - s * 0.42, ey + s * 0.30), (ex - s * 0.30, ey + s * 0.30),
              (ex - s * 0.30, ey - s * 0.10)], fill=fur_l)

    # head (round-ish, brown)
    ell([cx - s, cy - s * 0.9, cx + s, cy + s], fill=fur, outline=line, width=3)
    # cheek fur bumps (fluffy sides)
    ell([cx - s * 1.06, cy + s * 0.05, cx - s * 0.5, cy + s * 0.75], fill=fur, outline=line, width=2)
    ell([cx + s * 0.5, cy + s * 0.05, cx + s * 1.06, cy + s * 0.75], fill=fur, outline=line, width=2)

    # forehead M-stripes (tabby)
    for k, sgn in ((0, -1), (1, -1), (0, 1), (1, 1)):
        x0 = cx + sgn * s * (0.14 + k * 0.22)
        ln([(x0, cy - s * 0.82), (x0 + sgn * s * 0.06, cy - s * 0.3)], fill=fur_d, width=6)
    # vertical center stripe
    ln([(cx, cy - s * 0.86), (cx, cy - s * 0.5)], fill=fur_d, width=5)
    # side cheek stripes
    for sgn in (-1, 1):
        for k in range(3):
            ln([(cx + sgn * s * (0.55 + 0.14 * k), cy - s * 0.15),
                (cx + sgn * s * (0.78 + 0.14 * k), cy + s * 0.25)], fill=fur_d, width=5)

    # white muzzle + chin (heart-ish)
    ell([cx - s * 0.5, cy + s * 0.08, cx + s * 0.5, cy + s * 0.92], fill=white)
    ell([cx - s * 0.34, cy + s * 0.3, cx + s * 0.02, cy + s * 0.86], fill=white)
    ell([cx - s * 0.02, cy + s * 0.3, cx + s * 0.34, cy + s * 0.86], fill=white)

    # eyes (green, almond, alert but friendly)
    for sgn in (-1, 1):
        ex = cx + sgn * s * 0.4
        ey = cy - s * 0.06
        ew, eh = s * 0.3, s * 0.26
        # eye white/rim
        ell([ex - ew, ey - eh, ex + ew, ey + eh], fill=green, outline=line, width=3)
        # upper lid shading
        p.chord([L(ex - ew, ey - eh), L(ex + ew, ey + eh)], 180, 360, fill=fur_d)
        # pupil (vertical slit)
        ell([ex - s * 0.08, ey - eh * 0.9, ex + s * 0.08, ey + eh * 0.95], fill=(40, 38, 36))
        # highlight
        ell([ex - s * 0.02, ey - eh * 0.5, ex + s * 0.1, ey - eh * 0.05], fill=WHITE)

    # nose (pink triangle) + bridge shading
    poly([(cx - s * 0.11, cy + s * 0.24), (cx + s * 0.11, cy + s * 0.24),
          (cx, cy + s * 0.4)], fill=nose, outline=line)
    ln([(cx, cy + s * 0.4), (cx, cy + s * 0.5)], fill=line, width=3)
    # mouth
    p.arc([L(cx - s * 0.24, cy + s * 0.44), L(cx + s * 0.02, cy + s * 0.66)], 20, 160,
          fill=line, width=3 * S)
    p.arc([L(cx - s * 0.02, cy + s * 0.44), L(cx + s * 0.24, cy + s * 0.66)], 20, 160,
          fill=line, width=3 * S)
    # whisker dots + whiskers
    for sgn in (-1, 1):
        for k in range(3):
            yy = cy + s * (0.34 + k * 0.11)
            ln([(cx + sgn * s * 0.32, yy), (cx + sgn * s * 0.95, yy - s * 0.08 + k * s * 0.07)],
               fill=(150, 150, 150), width=2)

    lay = lay.resize((lay.width // S, lay.height // S), _I.LANCZOS)
    img.alpha_composite(lay, (int(cx - s * 1.6), int(cy - s * 1.7)))

tabby_cat(ccx, ccy - 6, 104)

# ---- flavor badge (tuna, generic word) far right ----
bx2, by2 = 1260, 170
d.ellipse([bx2 - 96, by2 - 78, bx2 + 96, by2 + 78], fill=YEL, outline=WHITE, width=7)
d.ellipse([bx2 - 96, by2 - 78, bx2 + 96, by2 + 78], outline=YEL_D, width=3)
text_center(bx2, by2 - 22, "まぐろ", f(52), RED)
text_center(bx2, by2 + 34, "とろり仕立て", f(24), RED_D)

img.save(os.path.join(OUT, "Prop_Churu_Albedo.png"))
print("saved texture", os.path.join(OUT, "Prop_Churu_Albedo.png"), img.size)
