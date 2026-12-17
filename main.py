#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard — original procedural cartoon.

Stdlib only. Renders at 2x and box-downsamples for anti-aliasing, then
writes a 1024x1024 PNG to /output/entry.png (fallback ./output/entry.png).

Scene: a grey cat sits squarely on a big keyboard, caught mid-crime.
One paw is still planted on the keys (keycaps popped and flying), the
other is raised in a shrug, a crooked halo floats over its head, and its
huge eyes look up and away in exaggerated innocence — while the glowing
monitor behind it is covered in the gibberish it just typed, ending in a
row of paw prints.
"""
import math, os, struct, zlib

W = H = 1024
SS = 2
IW, IH = W * SS, H * SS

INK     = (38, 34, 52)
ROOM    = (52, 48, 84)
ROOM2   = (44, 40, 72)
DESK    = (122, 84, 58)
DESK2   = (104, 70, 48)
SCREEN  = (24, 42, 54)
SCREEN2 = (18, 34, 46)
GLOW    = (120, 255, 170)
GLOW2   = (255, 214, 110)
BEZEL   = (30, 30, 44)
KB      = (70, 74, 104)
KB_D    = (54, 58, 86)
KEY     = (226, 230, 244)
KEY_D   = (188, 194, 216)
KEY_POP = (255, 196, 84)
CAT     = (148, 156, 178)
CAT_L   = (176, 184, 204)
CAT_D   = (112, 120, 144)
CREAM   = (244, 240, 230)
PINK    = (248, 150, 158)
WHITE   = (255, 255, 255)
GOLD    = (255, 206, 84)
RED     = (216, 56, 56)
SWEAT   = (110, 200, 240)


class Canvas:
    def __init__(self):
        self.buf = bytearray(IW * IH * 3)

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= IH:
            return
        x0 = max(0, x0); x1 = min(IW - 1, x1)
        if x1 < x0:
            return
        i = (y * IW + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(col) * n

    def rect(self, x0, y0, x1, y1, col):
        x0, y0, x1, y1 = [int(v * SS) for v in (x0, y0, x1, y1)]
        for y in range(y0, y1 + 1):
            self._span(y, x0, x1, col)

    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, int(cx - dx), int(cx + dx), col)

    def ellipse_o(self, cx, cy, rx, ry, col, ow=5):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK)
        self.ellipse(cx, cy, rx, ry, col)

    def rrect(self, x0, y0, x1, y1, r, col):
        self.rect(x0 + r, y0, x1 - r, y1, col)
        self.rect(x0, y0 + r, x1, y1 - r, col)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, col)

    def rrect_o(self, x0, y0, x1, y1, r, col, ow=5):
        self.rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK)
        self.rrect(x0, y0, x1, y1, r, col)

    def poly(self, pts, col):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x0, y0 = p[i]; x1, y1 = p[(i + 1) % len(p)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i]), int(xs[i + 1]), col)

    def poly_o(self, pts, col, ow=9):
        self.path(pts, ow, INK, closed=True)
        self.poly(pts, col)

    def rellipse(self, cx, cy, rx, ry, ang, col):
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for i in range(48):
            t = 2 * math.pi * i / 48
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.poly(pts, col)

    def rellipse_o(self, cx, cy, rx, ry, ang, col, ow=5):
        self.rellipse(cx, cy, rx + ow, ry + ow, ang, INK)
        self.rellipse(cx, cy, rx, ry, ang, col)

    def line(self, x0, y0, x1, y1, wdt, col):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
        for i in range(n + 1):
            t = i / n
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                         wdt / 2, wdt / 2, col)

    def path(self, pts, wdt, col, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], wdt, col)

    def arc(self, cx, cy, rx, ry, a0, a1, wdt, col):
        n = 60
        prev = None
        for i in range(n + 1):
            t = a0 + (a1 - a0) * i / n
            p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], wdt, col)
            prev = p

    def ring(self, cx, cy, rx, ry, wdt, col):
        self.arc(cx, cy, rx, ry, 0, 2 * math.pi, wdt, col)


# deterministic pseudo-random for gibberish glyphs
_seed = 1234567
def rnd():
    global _seed
    _seed = (_seed * 1103515245 + 12345) & 0x7FFFFFFF
    return _seed / 0x7FFFFFFF


def glyph(c, x, y, s, col):
    """One gibberish character: random strokes in a cell, like typed junk."""
    kind = int(rnd() * 6)
    if kind == 0:      # vertical + crossbar
        c.line(x + s * .5, y, x + s * .5, y + s, 5, col)
        c.line(x, y + s * .4, x + s, y + s * .4, 5, col)
    elif kind == 1:    # zigzag
        c.path([(x, y + s), (x + s * .35, y), (x + s * .65, y + s),
                (x + s, y)], 5, col)
    elif kind == 2:    # loop
        c.ring(x + s * .5, y + s * .5, s * .42, s * .48, 5, col)
    elif kind == 3:    # slash pair
        c.line(x, y + s, x + s * .6, y, 5, col)
        c.line(x + s * .45, y + s, x + s, y + s * .3, 5, col)
    elif kind == 4:    # arch
        c.arc(x + s * .5, y + s * .55, s * .45, s * .5, math.pi, 2 * math.pi, 5, col)
        c.line(x + s * .05, y + s * .55, x + s * .05, y + s, 5, col)
        c.line(x + s * .95, y + s * .55, x + s * .95, y + s, 5, col)
    else:              # dot + stem
        c.ellipse(x + s * .5, y + s * .15, 5, 5, col)
        c.line(x + s * .5, y + s * .4, x + s * .5, y + s, 5, col)


def paw_print(c, x, y, s, col):
    c.ellipse(x, y + s * .25, s * .42, s * .34, col)
    for dx, dy in ((-0.45, -0.25), (-0.16, -0.45), (0.16, -0.45), (0.45, -0.25)):
        c.ellipse(x + dx * s, y + dy * s, s * .17, s * .23, col)


def draw():
    c = Canvas()
    # room + desk
    c.rect(0, 0, 1023, 1023, ROOM)
    for i in range(6):
        c.rect(0, i * 170, 1023, i * 170 + 84, ROOM2)
    c.rect(0, 800, 1023, 1023, DESK)
    c.rect(0, 800, 1023, 826, DESK2)

    # ---- monitor with gibberish ----
    c.rrect_o(96, 52, 928, 556, 26, BEZEL, 6)
    c.rrect(126, 82, 898, 526, 14, SCREEN)
    c.poly([(126, 82), (520, 82), (300, 526), (126, 526)], SCREEN2)
    # gibberish lines
    for row in range(6):
        y = 116 + row * 62
        x = 162
        col = GLOW if row % 2 == 0 else GLOW2
        while x < 800:
            if rnd() < 0.16:
                x += 34
                continue
            glyph(c, x, y, 30, col)
            x += 42
    # paw prints the cat "typed", kept clear of the head
    for x, y in ((196, 492), (828, 492), (828, 420)):
        paw_print(c, x, y, 46, GLOW)
    c.ellipse(880, 540, 7, 7, GLOW)          # power light
    # stand
    c.poly_o([(452, 556), (572, 556), (600, 640), (424, 640)], BEZEL, 6)

    # ---- keyboard (big foreground trapezoid) ----
    c.poly_o([(70, 1023), (150, 700), (874, 700), (954, 1023)], KB, 7)
    c.poly([(150, 700), (874, 700), (900, 780), (124, 780)], KB_D)
    # key rows in perspective
    for row in range(4):
        y0 = 716 + row * 74
        inset = 176 - row * 26
        n = 11
        kw = (1024 - 2 * inset) / n
        for i in range(n):
            x0 = inset + i * kw + 6
            x1 = inset + (i + 1) * kw - 6
            if row == 3 and 3 <= i <= 7:     # spacebar zone
                continue
            c.rrect_o(x0, y0, x1, y0 + 56, 10, KEY, 4)
            c.rrect(x0 + 8, y0 + 8, x1 - 8, y0 + 26, 7, KEY_D)
    inset = 176 - 3 * 26
    kw = (1024 - 2 * inset) / 11
    c.rrect_o(inset + 3 * kw + 6, 716 + 3 * 74, inset + 8 * kw - 6,
              716 + 3 * 74 + 56, 10, KEY, 4)  # spacebar
    draw_cat(c)
    return c


def write_png(c, path):
    raw = bytearray()
    buf = c.buf
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * IW * 3
        r1 = (2 * y + 1) * IW * 3
        for x in range(W):
            i0 = r0 + 2 * x * 3
            i1 = r1 + 2 * x * 3
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch]) // 4)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    c = draw()
    for base in ("/output", os.path.join(os.getcwd(), "output")):
        try:
            os.makedirs(base, exist_ok=True)
            n = write_png(c, os.path.join(base, "entry.png"))
            print("wrote", os.path.join(base, "entry.png"), n, "bytes")
            return
        except OSError:
            continue
    raise SystemExit("no writable output directory")





def draw_cat(c):
    # tail curling out to the right, tip up like a question mark
    c.path([(660, 830), (800, 860), (880, 800), (872, 690), (812, 648)],
           54, INK)
    c.path([(660, 830), (800, 860), (880, 800), (872, 690), (812, 648)],
           40, CAT)
    for x, y in ((838, 838), (878, 760), (858, 682)):
        c.ellipse(x, y, 24, 15, CAT_D)
    c.ellipse_o(812, 648, 27, 27, CREAM, 5)

    # body sitting on the keyboard
    c.ellipse_o(512, 800, 215, 190, CAT, 7)
    c.ellipse(512, 852, 128, 118, CREAM)                    # belly
    for dx in (-120, 0, 120):                               # back stripes
        c.arc(512 + dx, 700, 34, 26, 0.25 * math.pi, 0.75 * math.pi, 13, CAT_D)
    # feet planted on keys
    c.rellipse_o(330, 952, 92, 46, -0.15, CAT_L, 6)
    c.rellipse_o(694, 952, 92, 46, 0.15, CAT_L, 6)
    for fx in (330, 694):
        for dx in (-38, 0, 38):
            c.line(fx + dx, 922, fx + dx, 946, 6, INK)

    # LEFT arm: paw still planted on the keys, pressing hard
    c.path([(356, 760), (268, 856), (238, 918)], 78, INK)
    c.path([(356, 760), (268, 856), (238, 918)], 62, CAT)
    c.ellipse_o(232, 934, 62, 48, CAT_L, 6)
    for dx in (-34, 0, 34):                                 # toe beans spread
        c.ellipse(232 + dx, 962, 15, 12, PINK)
    # keycaps popped off around the planted paw + impact stars
    for x, y, a in ((128, 872, 0.5), (168, 796, -0.4), (330, 872, 0.9),
                    (112, 958, 0.2)):
        ca, sa = math.cos(a), math.sin(a)
        pts = [(x + dx * ca - dy * sa, y + dx * sa + dy * ca)
               for dx, dy in ((-30, -22), (30, -22), (30, 22), (-30, 22))]
        c.poly_o(pts, KEY_POP, 5)
        inner = [(x + dx * ca - dy * sa, y + dx * sa + dy * ca)
                 for dx, dy in ((-18, -12), (18, -12), (18, 12), (-18, 12))]
        c.poly(inner, KEY)
    for x, y in ((140, 700), (368, 806)):
        c.path([(x, y - 30), (x + 9, y - 9), (x + 30, y), (x + 9, y + 9),
                (x, y + 30), (x - 9, y + 9), (x - 30, y), (x - 9, y - 9)],
               7, GOLD)

    # RIGHT arm: raised shrug, paw open — "wasn't me"
    c.path([(668, 748), (786, 668), (838, 566)], 78, INK)
    c.path([(668, 748), (786, 668), (838, 566)], 62, CAT)
    c.ellipse_o(848, 538, 56, 62, CAT_L, 6)
    c.ellipse(848, 552, 26, 22, PINK)                       # main pad
    for dx, dy in ((-38, -34), (-13, -48), (13, -48), (38, -34)):
        c.ellipse(848 + dx, 538 + dy, 13, 17, PINK)         # toe beans

    # ears (one folded flat in fake innocence)
    c.poly_o([(330, 470), (300, 300), (452, 392)], CAT, 7)
    c.poly([(348, 438), (332, 344), (420, 398)], PINK)
    c.poly_o([(694, 470), (762, 392), (600, 372)], CAT, 7)  # folded ear
    c.poly([(668, 438), (716, 404), (612, 392)], PINK)

    # head — big, close-up
    c.ellipse_o(512, 540, 232, 196, CAT, 7)
    c.ellipse(512, 616, 150, 104, CREAM)                    # muzzle patch
    for dx in (-84, 0, 84):                                 # forehead stripes
        c.line(512 + dx, 362, 512 + dx, 412, 15, CAT_D)
    c.ellipse(338, 590, 44, 30, PINK)                       # blush
    c.ellipse(686, 590, 44, 30, PINK)

    # crooked halo of innocence
    c.rellipse(512, 300, 118, 30, -0.16, INK)
    c.rellipse(512, 300, 118, 30, -0.16, GOLD)
    c.rellipse(512, 300, 84, 17, -0.16, ROOM)

    # huge eyes looking up and away — denying everything
    for ex in (420, 604):
        c.ellipse_o(ex, 516, 62, 76, WHITE, 6)
        c.ellipse(ex - 26, 478, 30, 38, INK)                # pupil up-left
        c.ellipse(ex - 36, 462, 11, 14, WHITE)
        c.ellipse(ex - 14, 496, 6, 8, WHITE)
    # raised innocent brows
    c.arc(420, 440, 56, 30, 1.15 * math.pi, 1.85 * math.pi, 11, INK)
    c.arc(604, 440, 56, 30, 1.15 * math.pi, 1.85 * math.pi, 11, INK)
    # tiny nose + flat "who, me?" mouth, slight whistle
    c.poly_o([(492, 592), (532, 592), (512, 616)], PINK, 4)
    c.arc(486, 612, 28, 22, 0.1 * math.pi, 0.9 * math.pi, 8, INK)
    c.arc(540, 612, 28, 22, 0.1 * math.pi, 0.9 * math.pi, 8, INK)
    c.ellipse_o(648, 648, 17, 13, CREAM, 5)                 # whistle pucker
    # whiskers
    for dy, tilt in ((-16, -14), (6, 2), (28, 18)):
        c.line(372, 606 + dy, 252, 606 + dy + tilt, 6, INK)
        c.line(652, 606 + dy, 772, 606 + dy + tilt, 6, INK)
    # one guilty sweat drop
    c.poly_o([(756, 452), (728, 512), (784, 512)], SWEAT, 5)
    c.ellipse(756, 512, 28, 24, SWEAT)
    c.ellipse(744, 502, 8, 11, WHITE)


if __name__ == "__main__":
    main()
