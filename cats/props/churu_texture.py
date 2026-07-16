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

def chibi_cat(cx, cy, s):
    # s ~ head radius
    fur = (250, 248, 244)
    line = (70, 55, 50)
    pink = (240, 150, 160)
    # ears
    for sgn in (-1, 1):
        ex = cx + sgn * s * 0.72
        ey = cy - s * 0.62
        d.polygon([(ex - s * 0.34, ey + s * 0.28), (ex + s * 0.30, ey + s * 0.30),
                   (ex + sgn * 0.05 * s, ey - s * 0.5)], fill=fur, outline=line)
        d.polygon([(ex - s * 0.16, ey + s * 0.18), (ex + s * 0.16, ey + s * 0.19),
                   (ex + sgn * 0.03 * s, ey - s * 0.24)], fill=pink)
    # head
    d.ellipse([cx - s, cy - s * 0.88, cx + s, cy + s * 0.95], fill=fur, outline=line, width=4)
    # cheeks blush
    d.ellipse([cx - s * 0.78, cy + s * 0.12, cx - s * 0.36, cy + s * 0.42], fill=pink)
    d.ellipse([cx + s * 0.36, cy + s * 0.12, cx + s * 0.78, cy + s * 0.42], fill=pink)
    # eyes (big, happy)
    for sgn in (-1, 1):
        ex = cx + sgn * s * 0.42
        ey = cy - s * 0.02
        d.ellipse([ex - s * 0.22, ey - s * 0.30, ex + s * 0.22, ey + s * 0.30],
                  fill=(45, 40, 40))
        d.ellipse([ex - s * 0.02, ey - s * 0.24, ex + s * 0.14, ey - s * 0.06],
                  fill=WHITE)
    # nose
    d.polygon([(cx - s * 0.1, cy + s * 0.28), (cx + s * 0.1, cy + s * 0.28),
               (cx, cy + s * 0.42)], fill=pink)
    # mouth
    d.arc([cx - s * 0.22, cy + s * 0.34, cx, cy + s * 0.6], 20, 160, fill=line, width=3)
    d.arc([cx, cy + s * 0.34, cx + s * 0.22, cy + s * 0.6], 20, 160, fill=line, width=3)
    # whiskers
    for sgn in (-1, 1):
        for k in range(3):
            yy = cy + s * (0.14 + k * 0.14)
            d.line([(cx + sgn * s * 0.5, yy), (cx + sgn * s * 1.05, yy - s * 0.06 + k * s * 0.05)],
                   fill=line, width=2)

chibi_cat(ccx, ccy, 96)

# ---- flavor badge (tuna, generic word) far right ----
bx2, by2 = 1260, 170
d.ellipse([bx2 - 96, by2 - 78, bx2 + 96, by2 + 78], fill=YEL, outline=WHITE, width=7)
d.ellipse([bx2 - 96, by2 - 78, bx2 + 96, by2 + 78], outline=YEL_D, width=3)
text_center(bx2, by2 - 22, "まぐろ", f(52), RED)
text_center(bx2, by2 + 34, "とろり仕立て", f(24), RED_D)

img.save(os.path.join(OUT, "Prop_Churu_Albedo.png"))
print("saved texture", os.path.join(OUT, "Prop_Churu_Albedo.png"), img.size)
