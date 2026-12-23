#!/usr/bin/env python3
"""The Midnight Crumb: a cat caught secretly running a Christmas bakery.

Stdlib only, deterministic. Draws flat storybook shapes on a 2x
supersampled raster, box-downsamples, writes one 1024x1024 PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (else /output/entry.png).
"""
import math, os, struct, zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

def C(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))

INK    = C("#38220f")
WALL_T = C("#173f3d")
WALL_B = C("#2a5a4c")
FLOOR  = C("#8a5a33")
FLOORD = C("#71471f")
WOOD   = C("#a9743f")
WOODD  = C("#7c4f24")
CREAM  = C("#fff3d6")
PAPER  = C("#f7e3b8")
CAT    = C("#f29a38")
CATD   = C("#cf741c")
CATL   = C("#ffb75e")
BELLY  = C("#fff0d2")
PINK   = C("#f28ba8")
RED    = C("#c73e33")
REDD   = C("#9c2a24")
GREEN  = C("#2f7d43")
GREEND = C("#1f5c30")
GREENL = C("#57a85e")
GOLD   = C("#f2b63c")
GINGER = C("#b06a2c")
GINGERD= C("#8a4f1c")
BRICK  = C("#9c4a32")
BRICKD = C("#7c3722")
FIRE   = C("#ff8a2a")
FIREY  = C("#ffd23c")
NIGHT  = C("#16324f")
SNOW   = C("#eef6ff")
MOON   = C("#ffe9a8")
TEAL   = C("#2e8b84")
WHITE  = C("#fffaf0")
GREY   = C("#9aa3a8")
MOUSE  = C("#b9bec4")

def span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    x, y, w, h = int(x * SS), int(y * SS), int(w * SS), int(h * SS)
    for yy in range(y, y + h):
        span(yy, x, x + w - 1, col)

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry)
    for yy in range(int(cy - ext), int(cy + ext) + 1):
        dy = yy - cy
        # solve |rotated point| <= 1 along this row
        # point (dx,dy); u = dx*cr+dy*sr, v = -dx*sr+dy*cr
        a = (cr / rx) ** 2 + (sr / ry) ** 2
        b = 2 * dy * (cr * sr / rx ** 2 - sr * cr / ry ** 2)
        c = (dy * sr / rx) ** 2 + (dy * cr / ry) ** 2 - 1
        disc = b * b - 4 * a * c
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        x0 = int(cx + (-b - sq) / (2 * a)); x1 = int(cx + (-b + sq) / (2 * a))
        span(yy, x0, x1, col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def poly(pts, col):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i]), int(xs[i + 1]), col)

def line(x0, y0, x1, y1, w, col):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col)

def arc(cx, cy, r, a0, a1, w, col):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, col)

def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)

def outline_ellipse(cx, cy, rx, ry, w, col, rot=0.0):
    ellipse(cx, cy, rx, ry, col, rot)
    ellipse(cx, cy, rx - w, ry - w, WALL_B, rot)  # caller repaints inside if needed

# ---- tiny 5x7 bitmap font (uppercase) ----
FONT = {
'A': ".###.#...##...#######...##...#",
'B': "####.#...#####.#...##...#####.",
'C': ".#####....#....#....#.....####",
'D': "###..#..#.#...##...##..#.###..",
'E': "######....####.#....#....#####",
'F': "######....####.#....#....#....",
'G': ".#####....#....#.####...#.###.",
'H': "#...##...#######...##...##...#",
'I': ".###...#....#....#....#...###.",
'J': "..###...#....#....#.#..#..##..",
'K': "#...##..#.#.#..##...#..#.#...#",
'L': "#....#....#....#....#....#####",
'M': "#...###.###.#.##...##...##...#",
'N': "#...###..##.#.##..###...##...#",
'O': ".###.#...##...##...##...#.###.",
'P': "####.#...#####.#....#....#....",
'Q': ".###.#...##...##.#.##..#..##.#",
'R': "####.#...#####.#.#..#..#.#...#",
'S': ".#####.....###.....#....#####.",
'T': "#####..#....#....#....#....#..",
'U': "#...##...##...##...##...#.###.",
'V': "#...##...##...##...#.#.#...#..",
'W': "#...##...##...##.#.###.###...#",
'X': "#...#.#.#...#....#...#.#.#...#",
'Y': "#...#.#.#...#....#....#....#..",
'Z': "#####....#...#...#...#...#####",
'0': ".###.#..###.#.###..##...#.###.",
'1': "..#...##....#....#....#...###.",
'2': ".###.#...#....#...#...#..#####",
'3': "####.....#.###.....#....#####.",
'4': "...#...##..#.#.#####...#....#.",
'5': "######....####.....#....#####.",
'6': ".###.#....####.#...##...#.###.",
'7': "#####....#...#...#....#....#..",
'8': ".###.#...#.###.#...##...#.###.",
'9': ".###.#...##...#.####....#.###.",
' ': "..............................",
'-': "..........#####...............",
':': "......##...##........##...##..",
'!': "..#....#....#....#.........#..",
"'": "..#....#...#..................",
'.': "..........................##..",
'/': "....#....#...#...#...#...#....",
}
FONT["x"] = FONT["X"]

def text(s, cx, y, scale, col):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for gy in range(6):
            for gx in range(5):
                if glyph[gy * 5 + gx] == "#":
                    rect(x + gx * scale, y + gy * scale, scale, scale, col)
        x += 6 * scale
    return w

def star(cx, cy, r, col):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, col)

def gingerbread(cx, cy, s, col=GINGER):
    circle(cx, cy - 26 * s, 15 * s, col)
    ellipse(cx, cy + 8 * s, 16 * s, 24 * s, col)
    line(cx - 12 * s, cy - 8 * s, cx - 34 * s, cy + 8 * s, 13 * s, col)
    line(cx + 12 * s, cy - 8 * s, cx + 34 * s, cy + 8 * s, 13 * s, col)
    line(cx - 8 * s, cy + 24 * s, cx - 20 * s, cy + 48 * s, 14 * s, col)
    line(cx + 8 * s, cy + 24 * s, cx + 20 * s, cy + 48 * s, 14 * s, col)
    circle(cx - 5 * s, cy - 29 * s, 2.4 * s, WHITE)
    circle(cx + 5 * s, cy - 29 * s, 2.4 * s, WHITE)
    arc(cx, cy - 24 * s, 6 * s, 0.3, math.pi - 0.3, 2.2 * s, WHITE)
    for i, c in enumerate((RED, GREENL, GOLD)):
        circle(cx, cy - 2 * s + i * 11 * s, 3 * s, c)

def cupcake(cx, cy, s, top):
    poly([(cx - 20 * s, cy), (cx + 20 * s, cy),
          (cx + 14 * s, cy + 30 * s), (cx - 14 * s, cy + 30 * s)], RED)
    for dx in (-10, 0, 10):
        line(cx + dx * s, cy + 3 * s, cx + dx * 0.7 * s, cy + 27 * s, 3 * s, REDD)
    ellipse(cx, cy - 4 * s, 23 * s, 14 * s, top)
    ellipse(cx, cy - 14 * s, 15 * s, 11 * s, top)
    circle(cx, cy - 26 * s, 6 * s, RED)
    circle(cx - 2 * s, cy - 28 * s, 2 * s, WHITE)

def pie(cx, cy, s):
    ellipse(cx, cy, 34 * s, 16 * s, GREY)
    ellipse(cx, cy - 4 * s, 30 * s, 14 * s, C("#d99a4a"))
    for dx in (-16, 0, 16):
        line(cx + (dx - 8) * s, cy - 12 * s, cx + (dx + 8) * s, cy + 4 * s, 5 * s, C("#b9742c"))
        line(cx + (dx + 8) * s, cy - 12 * s, cx + (dx - 8) * s, cy + 4 * s, 5 * s, C("#b9742c"))

def pawprint(cx, cy, s, col, rot=0.0):
    ellipse(cx, cy + 6 * s, 11 * s, 9 * s, col, rot)
    for dx, dy in ((-13, -6), (-5, -11), (4, -11), (12, -6)):
        ca, sa = math.cos(rot), math.sin(rot)
        ellipse(cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s,
                4.5 * s, 6 * s, col, rot)

# ================= scene =================
# wall gradient + floor
for yy in range(0, 800, 4):
    t = yy / 800
    col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
    rect(0, yy, W, 4, col)
rect(0, 800, W, 224, FLOOR)
for i in range(7):
    rect(0, 800 + i * 34, W, 3, FLOORD)
for i in range(9):
    rect(i * 128 + (40 if i % 2 else 0), 800, 3, 224, FLOORD)
# warm glow behind cat
for r, a in ((430, 0.10), (350, 0.12), (270, 0.14)):
    for yy in range(0, H, 2):
        pass
    ellipse(512, 470, r, r * 0.92,
            tuple(int(c + (255 - c) * a * 0.55) for c in WALL_B))

# ---- snowy window, left ----
rrect(52, 118, 252, 330, 90, WOODD)
rrect(68, 134, 220, 298, 76, NIGHT)
circle(228, 196, 34, MOON)
circle(214, 186, 30, NIGHT)
for sx, sy in ((104, 176), (140, 226), (96, 282), (248, 292), (196, 330), (120, 368), (258, 378)):
    star(sx, sy, 7, SNOW)
# snowy rooftops + tree outside
poly([(68, 432), (68, 372), (150, 338), (232, 372), (288, 348), (288, 432)], C("#274b6b"))
poly([(68, 380), (150, 344), (232, 378), (222, 386), (150, 356), (78, 388)], SNOW)
for i, (tx, ty, tw) in enumerate(((112, 300, 54), (112, 332, 68), (112, 366, 82))):
    poly([(tx, ty), (tx - tw / 2, ty + 44), (tx + tw / 2, ty + 44)], GREEND)
    poly([(tx, ty), (tx - tw / 2 + 8, ty + 40), (tx + tw / 2 - 8, ty + 40)], SNOW)
rect(172, 134, 10, 298, WOODD)
rect(68, 272, 220, 10, WOODD)
rrect(40, 440, 276, 20, 8, WOOD)
# CLOSED sign hanging on window
line(150, 300, 178, 336, 3, INK); line(238, 300, 210, 336, 3, INK)
rrect(128, 334, 132, 56, 10, PAPER)
rrect(136, 342, 116, 40, 7, CREAM)
text("CLOSED", 194, 352, 3, REDD)

# ---- chalkboard orders, left ----
rrect(58, 492, 238, 168, 12, WOODD)
rrect(70, 504, 214, 144, 8, C("#23403a"))
text("TONIGHT", 177, 516, 3, GOLD)
text("SANTA x12", 158, 552, 2, CREAM)
text("REINDEER x9", 158, 582, 2, CREAM)
text("NO HUMANS!", 158, 612, 2, PINK)
line(78, 556, 90, 568, 4, GREENL); line(90, 568, 108, 542, 4, GREENL)

# ---- brick oven, right ----
rrect(716, 238, 264, 430, 26, BRICK)
for yy in range(268, 650, 42):
    rect(724, yy, 248, 4, BRICKD)
for yy in range(248, 650, 42):
    off = 40 if (yy // 42) % 2 else 0
    for xx in range(760 + off, 970, 80):
        rect(xx, yy, 4, 38, BRICKD)
rrect(700, 214, 296, 40, 14, WOODD)
# oven mouth + fire
ellipse(848, 470, 104, 128, INK)
ellipse(848, 478, 90, 112, C("#4a1e08"))
ellipse(848, 548, 72, 40, C("#c65a12"))
ellipse(848, 556, 48, 28, FIRE)
for fx, fh in ((800, 74), (848, 96), (896, 70)):
    poly([(fx - 24, 566), (fx, 566 - fh), (fx + 24, 566)], FIRE)
    poly([(fx - 12, 566), (fx, 566 - fh * 0.62), (fx + 12, 566)], FIREY)
rect(770, 556, 156, 12, WOODD)
# tray of rolls inside oven top
rect(786, 420, 124, 10, GREY)
for rx in (806, 838, 870, 896):
    ellipse(rx, 414, 15, 11, C("#e0a050"))
    arc(rx, 412, 8, math.pi + 0.4, 2 * math.pi - 0.4, 3, C("#b9742c"))
# dial + thermometer on oven
circle(770, 300, 26, CREAM); circle(770, 300, 26, CREAM)
arc(770, 300, 26, 0, 2 * math.pi, 5, INK)
line(770, 300, 786, 284, 5, RED)
circle(770, 300, 5, INK)
text("HOT!", 848, 286, 3, GOLD)
rrect(902, 272, 22, 84, 10, CREAM)
rect(908, 300, 10, 48, RED)
circle(913, 352, 13, RED)
# wreath on oven
for i in range(14):
    a = i / 14 * 2 * math.pi
    circle(848 + 44 * math.cos(a), 650 + 44 * math.sin(a) * 0.55, 17, GREEN)
    if i % 3 == 0:
        circle(848 + 44 * math.cos(a), 650 + 44 * math.sin(a) * 0.55, 6, RED)
poly([(848, 622), (824, 606), (826, 632)], RED)
poly([(848, 622), (872, 606), (870, 632)], RED)
circle(848, 622, 8, REDD)

# ---- top sign ----
rrect(262, 26, 500, 84, 16, WOODD)
rrect(274, 38, 476, 60, 12, C("#5d3a1a"))
text("THE MIDNIGHT CRUMB", 512, 52, 4, GOLD)
circle(292, 68, 6, RED); circle(732, 68, 6, RED)
# string lights
for sag, y0 in ((46, 124),):
    pts = []
    for i in range(41):
        t = i / 40
        x = 20 + t * 984
        y = y0 + sag * 4 * t * (1 - t)
        pts.append((x, y))
    for (x0, yy0), (x1, yy1) in zip(pts, pts[1:]):
        line(x0, yy0, x1, yy1, 3, INK)
    bulb_cols = (RED, GOLD, GREENL, PINK, TEAL)
    for i in range(1, 16):
        t = i / 16
        x = 20 + t * 984
        y = y0 + sag * 4 * t * (1 - t)
        line(x, y, x, y + 12, 3, INK)
        circle(x, y + 22, 13, bulb_cols[i % 5])
        circle(x - 4, y + 17, 4, WHITE)
# garland swags on wall
for gx in (180, 512, 844):
    for i in range(11):
        t = i / 10
        x = gx - 130 + t * 260
        y = 196 + 40 * 4 * t * (1 - t) * 0.6
        circle(x, y, 15, GREEN if i % 2 else GREEND)
        if i % 3 == 1:
            circle(x, y + 8, 6, RED)

# ---- shelves with jars, centre-left/right of cat head height ----
for sx in (330, 612):
    rect(sx, 252, 92, 12, WOOD)
    for jx, jc in ((sx + 18, RED), (sx + 48, GOLD), (sx + 76, TEAL)):
        rrect(jx - 12, 210, 24, 42, 6, C("#cfe4e2"))
        rect(jx - 12, 228, 24, 24, jc)
        rect(jx - 13, 204, 26, 9, WOODD)

# ================= THE CAT =================
# tail curling out left, striped
arc(338, 640, 92, math.pi * 0.55, math.pi * 1.55, 44, CAT)
arc(338, 640, 92, math.pi * 0.55, math.pi * 1.55, 44, CAT)
for ta in (2.0, 2.5, 3.0, 3.5, 4.0):
    tx, ty = 338 + 92 * math.cos(ta), 640 + 92 * math.sin(ta)
    line(tx - 14, ty - 14, tx + 14, ty + 14, 10, CATD)
circle(338 + 92 * math.cos(4.75), 640 + 92 * math.sin(4.75), 24, BELLY)
# body
ellipse(512, 640, 168, 190, CAT)
ellipse(512, 672, 112, 140, BELLY)
# apron
poly([(428, 540), (596, 540), (632, 800), (392, 800)], TEAL)
poly([(428, 540), (596, 540), (606, 620), (418, 620)], C("#37a198"))
rect(392, 690, 240, 16, RED)
rrect(462, 716, 100, 66, 12, C("#257068"))
text("HEAD BAKER", 512, 572, 2, CREAM)
pawprint(512, 748, 1.5, CREAM, 0.2)
line(452, 540, 478, 452, 14, TEAL)
line(572, 540, 546, 452, 14, TEAL)
# left arm raised: caught in the act
line(392, 580, 300, 470, 62, CAT)
for ta in (0.2, 0.45):
    px, py = 392 + (300 - 392) * ta, 580 + (470 - 580) * ta
    line(px - 20, py + 16, px + 20, py - 16, 11, CATD)
circle(292, 452, 42, CAT)
for dx, dy in ((-30, -26), (-8, -38), (16, -34), (32, -16)):
    line(292 + dx * 0.5, 452 + dy * 0.5, 292 + dx, 452 + dy, 20, CAT)
    circle(292 + dx, 452 + dy, 11, CAT)
ellipse(292, 458, 20, 16, PINK)
for dx, dy in ((-26, -30), (0, -40), (26, -30)):
    ellipse(292 + dx, 452 + dy, 8, 10, PINK)
# right arm holding tray high
line(632, 580, 724, 512, 62, CAT)
circle(732, 504, 38, CAT)
ellipse(732, 510, 17, 13, PINK)
# tray with gingerbread men
ellipse(752, 468, 108, 20, GREY)
ellipse(752, 462, 108, 20, C("#c7ced4"))
gingerbread(692, 412, 0.85)
gingerbread(756, 402, 0.95)
gingerbread(818, 414, 0.8)
# head
circle(512, 372, 152, CAT)
# ears
poly([(396, 292), (372, 158), (486, 228)], CAT)
poly([(628, 292), (652, 158), (538, 228)], CAT)
poly([(404, 272), (392, 196), (458, 238)], PINK)
poly([(620, 272), (632, 196), (566, 238)], PINK)
# forehead stripes
for dx in (-52, 0, 52):
    line(512 + dx, 232, 512 + dx * 0.8, 282, 13, CATD)
for sx in (-1, 1):
    line(512 + sx * 128, 350, 512 + sx * 92, 362, 11, CATD)
    line(512 + sx * 126, 402, 512 + sx * 94, 402, 11, CATD)
# muzzle + cheeks
ellipse(512, 448, 92, 62, BELLY)
ellipse(414, 430, 34, 24, C("#f7b26a"))
ellipse(610, 430, 34, 24, C("#f7b26a"))
# wide caught eyes, looking straight at viewer
for ex in (452, 572):
    ellipse(ex, 368, 40, 48, WHITE)
    ellipse(ex, 372, 24, 34, C("#2e7d43"))
    ellipse(ex, 374, 12, 24, INK)
    circle(ex - 9, 352, 8, WHITE)
    circle(ex + 8, 388, 4, WHITE)
    arc(ex, 330, 44, math.pi + 0.5, 2 * math.pi - 0.5, 9, CATD)
# raised brows
line(416, 306, 486, 292, 10, CATD)
line(608, 306, 538, 292, 10, CATD)
# nose, open "o" mouth, fang
poly([(492, 430), (532, 430), (512, 452)], PINK)
ellipse(512, 478, 17, 21, C("#7c2d2d"))
ellipse(512, 488, 11, 9, PINK)
poly([(498, 462), (510, 462), (504, 478)], WHITE)
# flour dust on nose + cheek
circle(512, 424, 9, WHITE)
for fx, fy, fr in ((452, 452, 7), (470, 468, 5), (574, 456, 6), (556, 472, 4)):
    circle(fx, fy, fr, WHITE)
# whiskers
for sx in (-1, 1):
    for dy, tilt in ((-16, -14), (0, 0), (16, 14)):
        line(512 + sx * 62, 446 + dy, 512 + sx * 168, 446 + dy + tilt, 5, WHITE)
# chef hat, tilted, with holly
ellipse(512, 216, 118, 34, WHITE)
for hx, hy, hr in ((428, 182, 52), (512, 158, 62), (596, 182, 52), (470, 196, 48), (554, 196, 48)):
    circle(hx, hy, hr, WHITE)
    arc(hx, hy, hr - 4, math.pi * 0.9, math.pi * 1.7, 5, C("#e3d9c8"))
rrect(402, 204, 220, 44, 14, WHITE)
rect(402, 238, 220, 10, C("#e3d9c8"))
for lx, ly, lr in ((606, 196, -0.6), (630, 212, 0.4)):
    ellipse(lx, ly, 24, 11, GREEN, lr)
for bx, by in ((612, 214), (628, 226), (600, 228)):
    circle(bx, by, 8, RED)
    circle(bx - 2, by - 3, 2.5, WHITE)
# bow tie
poly([(512, 522), (462, 500), (462, 544)], RED)
poly([(512, 522), (562, 500), (562, 544)], RED)
circle(512, 522, 13, REDD)

# ---- counter ----
rect(120, 712, 784, 26, WOOD)
rect(120, 712, 784, 8, C("#c98d4e"))
rrect(140, 738, 744, 196, 14, C("#6d4423"))
# glass display
rrect(176, 762, 472, 140, 12, C("#bfe0dc"))
rrect(188, 774, 448, 116, 10, C("#e8f4ee"))
rect(188, 832, 448, 8, WOOD)
gingerbread(248, 800, 0.62)
cupcake(340, 796, 0.9, PINK)
pie(438, 812, 0.95)
cupcake(540, 796, 0.9, CREAM)
gingerbread(592, 802, 0.58)
# gingerbread house in display
rect(262, 852, 74, 42, GINGER)
poly([(252, 852), (299, 818), (346, 852)], GINGERD)
rect(288, 866, 20, 28, GINGERD)
circle(299, 848, 7, RED)
for wx in (272, 322):
    rect(wx, 864, 13, 13, GOLD)
pie(438, 876, 0.85)
cupcake(548, 858, 0.8, C("#a8d8a8"))
# glass shine
# repaint shine softly by overlaying display items edge is fine (flat style)
# till / register right of display
rrect(676, 762, 168, 140, 14, TEAL)
rrect(700, 726, 120, 52, 10, C("#257068"))
rrect(712, 736, 96, 32, 6, CREAM)
text("MEOW", 760, 742, 3, REDD)
for ry in range(3):
    for rx in range(4):
        circle(706 + rx * 36, 800 + ry * 32, 11, CREAM if (rx + ry) % 3 else GOLD)
# stockings hanging on counter front
for sx, sc in ((138, RED), (884, GREEN)):
    rect(sx, 744, 34, 62, sc)
    ellipse(sx + 26, 812, 26, 18, sc)
    rect(sx - 4, 738, 42, 16, WHITE)
    star(sx + 17, 778, 10, GOLD)
# items on counter top: rolling pin, flour bowl, milk
line(196, 700, 300, 700, 22, C("#d9a860"))
line(176, 700, 198, 700, 12, WOODD)
line(298, 700, 320, 700, 12, WOODD)
ellipse(392, 700, 52, 20, TEAL)
ellipse(392, 690, 44, 16, WHITE)
circle(378, 682, 12, WHITE); circle(404, 684, 10, WHITE)
rrect(636, 648, 34, 64, 8, C("#cfe4e2"))
rect(636, 672, 34, 40, WHITE)
rect(644, 636, 18, 14, RED)
# tiny mouse assistant on counter, tasting with a spoon
ellipse(856, 688, 40, 26, MOUSE)
circle(822, 672, 24, MOUSE)
circle(806, 650, 14, MOUSE); circle(806, 650, 8, PINK)
circle(832, 648, 13, MOUSE); circle(832, 648, 7, PINK)
circle(814, 668, 5, INK)
circle(800, 680, 5, PINK)
line(892, 696, 940, 716, 6, PINK)
line(838, 690, 806, 656, 10, MOUSE)
ellipse(800, 648, 12, 7, GREY, -0.7)
circle(800, 646, 6, CREAM)
# mouse chef hat
ellipse(820, 640, 22, 9, WHITE)
circle(820, 628, 15, WHITE)

# ---- floor details: flour sacks, pawprint trail, crate ----
for sx, sy in ((72, 856), (158, 888)):
    ellipse(sx, sy, 52, 62, PAPER)
    ellipse(sx, sy - 52, 30, 16, C("#e8d0a0"))
    text("FLOUR", sx, sy - 8, 2, WOODD)
    pawprint(sx, sy + 26, 0.9, C("#d9c090"), 0.3)
rrect(872, 852, 112, 82, 8, WOOD)
for yy in (876, 902):
    rect(872, yy, 112, 5, WOODD)
for bx in (896, 928, 956):
    ellipse(bx, 848, 17, 13, C("#e0a050"))
for px, py, pr in ((300, 958, 0.4), (392, 928, 0.2), (486, 962, 0.5),
                   (584, 930, 0.3), (676, 964, 0.45), (764, 934, 0.25)):
    pawprint(px, py, 1.15, C("#e9dcc2"), pr)
# scattered flour dust near counter
for fx, fy, fr in ((330, 884, 16), (640, 900, 13), (520, 876, 10), (240, 922, 9)):
    ellipse(fx, fy, fr * 1.8, fr * 0.55, C("#e9dcc2"))
# little Christmas tree far right edge
for i, (ty, tw) in enumerate(((560, 60), (606, 84), (656, 108))):
    poly([(986, ty), (986 - tw / 2, ty + 62), (986 + tw / 2, ty + 62)], GREEN if i % 2 else GREEND)
star(986, 548, 14, GOLD)
for ox, oy, oc in ((966, 620, RED), (1002, 646, GOLD), (978, 692, PINK), (1006, 716, TEAL)):
    circle(ox, oy, 8, oc)

# vignette corners (soft dark)
for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
    for r in range(240, 0, -40):
        pass

# ================= PNG out =================
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j]     = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)

def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))

def write_png(path, pixels):
    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get("OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    n = write_png(path, downsample())
    print(f"wrote {path} {W}x{H} {n} bytes")

if __name__ == "__main__":
    main()
