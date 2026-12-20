#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A deterministic, wordless cartoon drawn with only the Python standard
library: a proud guard dog helpfully serves a tray of cookies to the
raccoon raiding the kitchen counter.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# palette
INK = (43, 32, 38)
CREAM = (255, 243, 214)
WALL = (255, 226, 178)
WALL2 = (250, 205, 150)
TEAL = (38, 128, 133)
TEAL_D = (27, 96, 104)
WOOD = (171, 104, 58)
WOOD_L = (214, 151, 92)
GOLD = (238, 166, 72)
GOLD_L = (252, 199, 111)
GOLD_D = (201, 120, 45)
BROWN = (128, 72, 38)
PINK = (244, 130, 145)
GREY = (128, 137, 150)
GREY_L = (196, 203, 211)
GREY_D = (74, 82, 96)
NAVY = (38, 62, 112)
RED = (215, 69, 64)
WHITE = (255, 253, 248)
COOKIE = (205, 141, 74)
CHOC = (92, 52, 32)
GREEN = (105, 178, 96)
YELLOW = (255, 205, 64)


def put(x, y, c):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(SH, y1)):
        i = (y * SW + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    # Row-span fill: solve the rotated ellipse quadratic per scanline.
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry)
    row_c = bytes(c)
    # ((dx*cr+dy*sr)/rx)^2 + ((-dx*sr+dy*cr)/ry)^2 <= 1
    a = (cr / rx) ** 2 + (sr / ry) ** 2
    for y in range(max(0, int(cy - ext)), min(SH, int(cy + ext) + 1)):
        dy = y - cy
        b = 2 * dy * (cr * sr / rx ** 2 - sr * cr / ry ** 2)
        k = (dy * sr / rx) ** 2 + (dy * cr / ry) ** 2 - 1.0
        discr = b * b - 4 * a * k
        if discr < 0:
            continue
        root = math.sqrt(discr)
        x0 = max(0, int(cx + (-b - root) / (2 * a)))
        x1 = min(SW - 1, int(cx + (-b + root) / (2 * a)))
        if x1 >= x0:
            i = (y * SW + x0) * 3
            buf[i:i + (x1 - x0 + 1) * 3] = row_c * (x1 - x0 + 1)


def poly(pts, c):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(SH, int(max(ys)) + 1)):
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(SW, int(nodes[i + 1]) + 1)):
                put(x, y, c)


def disc(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def line(p0, p1, width, c):
    steps = max(2, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        disc(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, width / 2, c)


def curve(pts, width, c):
    # quadratic/cubic-ish smooth path through control points (Catmull-Rom)
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(p) - 2):
        for j in range(24):
            t = j / 24
            x = 0.5 * ((2 * p[i][0]) + (-p[i-1][0] + p[i+1][0]) * t +
                       (2*p[i-1][0] - 5*p[i][0] + 4*p[i+1][0] - p[i+2][0]) * t*t +
                       (-p[i-1][0] + 3*p[i][0] - 3*p[i+1][0] + p[i+2][0]) * t*t*t)
            y = 0.5 * ((2 * p[i][1]) + (-p[i-1][1] + p[i+1][1]) * t +
                       (2*p[i-1][1] - 5*p[i][1] + 4*p[i+1][1] - p[i+2][1]) * t*t +
                       (-p[i-1][1] + 3*p[i][1] - 3*p[i+1][1] + p[i+2][1]) * t*t*t)
            disc(x, y, width / 2, c)


def arc(cx, cy, rx, ry, a0, a1, width, c):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev, p, width, c)
        prev = p


def outlined_ellipse(cx, cy, rx, ry, fill, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def cookie(cx, cy, r):
    outlined_ellipse(cx, cy, r, r * 0.92, COOKIE, ow=5)
    for dx, dy in [(-0.4, -0.3), (0.25, -0.45), (0.45, 0.25), (-0.15, 0.35), (0.05, -0.05)]:
        disc(cx + dx * r, cy + dy * r, r * 0.14, CHOC)


def heart(cx, cy, s, c=PINK):
    disc(cx - s * 0.45, cy - s * 0.25, s * 0.55, c)
    disc(cx + s * 0.45, cy - s * 0.25, s * 0.55, c)
    poly([(cx - s, cy), (cx + s, cy), (cx, cy + s * 1.25)], c)


def sparkle(cx, cy, s, c=YELLOW):
    poly([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
          (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
          (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
          (cx - s * 0.28, cy - s * 0.28)], c)


def draw():
    # ---- kitchen ----
    rect(0, 0, W, H, WALL)
    rect(0, 760, W, H, (232, 183, 128))
    for i in range(-2, 10):  # floor boards
        line((i * 160, 1024), (i * 160 + 190, 760), 5, (205, 152, 96))
    line((0, 762), (1024, 762), 8, INK)
    # window with moon, top-left
    rect(52, 52, 292, 300, INK)
    rect(66, 66, 278, 286, (52, 74, 122))
    disc(222, 122, 34, (255, 238, 170))
    disc(208, 112, 30, (52, 74, 122))
    for x, y in [(105, 105), (150, 190), (96, 240), (245, 225), (180, 92)]:
        sparkle(x, y, 11, WHITE)
    line((172, 66), (172, 286), 10, INK)
    line((66, 176), (278, 176), 10, INK)
    # hanging lamp
    line((560, 0), (560, 74), 7, INK)
    poly([(492, 138), (628, 138), (586, 70), (534, 70)], TEAL_D)
    disc(560, 146, 24, YELLOW)
    # wall shelf with jars (blank, wordless)
    rect(700, 118, 990, 136, WOOD)
    line((700, 136), (990, 136), 6, INK)
    for x, c in [(742, RED), (812, GREEN), (882, YELLOW), (946, PINK)]:
        rect(x - 24, 58, x + 24, 118, c)
        rect(x - 24, 58, x + 24, 74, INK)

    # ---- counter (right) ----
    rect(452, 428, 1024, 772, TEAL)
    rect(430, 396, 1024, 440, WOOD_L)
    line((430, 396), (1024, 396), 8, INK)
    line((430, 440), (1024, 440), 8, INK)
    for x in (560, 760, 930):  # cabinet doors
        rect(x - 82, 478, x + 82, 724, TEAL_D)
        rect(x - 68, 492, x + 68, 710, TEAL)
        disc(x + 48, 600, 11, YELLOW)
    # one cabinet door swung open, snack stash inside
    poly([(452, 478), (372, 520), (372, 742), (452, 724)], TEAL_D)
    cookie(414, 610, 30)
    cookie(414, 672, 26)

    # tipped cookie jar spilling on the counter
    ellipse(958, 356, 58, 46, INK, -0.5)
    ellipse(958, 356, 50, 38, (178, 220, 226), -0.5)
    ellipse(916, 372, 30, 20, INK, -0.5)
    ellipse(916, 372, 23, 14, CREAM, -0.5)
    cookie(872, 386, 24)
    cookie(908, 394, 20)
    # chip bag, plain zigzag, no lettering
    poly([(596, 396), (606, 312), (676, 312), (688, 396)], RED)
    poly([(606, 312), (676, 312), (670, 334), (646, 320), (628, 336), (612, 322)], YELLOW)
    disc(642, 362, 20, YELLOW)

    # ---- dog tail wagging (behind body) ----
    curve([(168, 760), (70, 720), (52, 610), (104, 540)], 46, INK)
    curve([(168, 760), (70, 720), (52, 610), (104, 540)], 32, GOLD)
    arc(120, 620, 118, 150, 2.5, 4.1, 9, INK)
    arc(96, 620, 150, 190, 2.6, 4.0, 9, INK)

    # ---- dog body: big, seated, chest out with pride ----
    outlined_ellipse(322, 706, 196, 238, GOLD, ow=8)
    outlined_ellipse(356, 742, 118, 168, GOLD_L, ow=0)
    # hind feet
    outlined_ellipse(176, 930, 92, 42, GOLD, ow=7)
    outlined_ellipse(472, 930, 92, 42, GOLD, ow=7)
    for x in (140, 182, 436, 478):
        line((x, 908), (x, 944), 7, INK)
    # spot
    ellipse(228, 660, 52, 76, GOLD_D, 0.4)

    # extended front leg offering the tray up to the raccoon
    line((452, 640), (636, 500), 92, INK)
    line((452, 640), (636, 500), 74, GOLD)
    # tray piled with cookies
    ellipse(676, 478, 118, 26, INK)
    ellipse(676, 472, 110, 20, GREY_L)
    cookie(606, 446, 34)
    cookie(668, 428, 40)
    cookie(728, 446, 34)
    cookie(668, 462, 30)
    disc(642, 496, 34, GOLD)  # paw under tray
    arc(642, 496, 34, 30, 0.2, 2.9, 7, INK)

    # other paw: enthusiastic thumbs-up at his chest
    line((308, 712), (212, 624), 84, INK)
    line((308, 712), (212, 624), 66, GOLD)
    line((196, 596), (176, 528), 52, INK)   # thumb, short and chunky
    line((196, 596), (176, 528), 36, GOLD_L)
    outlined_ellipse(204, 606, 50, 54, GOLD_L, ow=7)
    arc(204, 618, 36, 32, 0.3, 2.8, 6, INK)
    # red collar with a plain gold tag: on duty, technically
    arc(336, 520, 150, 74, 0.35, math.pi - 0.35, 30, INK)
    arc(336, 520, 150, 74, 0.35, math.pi - 0.35, 19, RED)
    disc(336, 606, 24, YELLOW)
    sparkle(336, 606, 14, (255, 240, 180))

    # ---- dog head ----
    outlined_ellipse(150, 356, 62, 132, BROWN, rot=0.35, ow=8)   # far ear
    outlined_ellipse(336, 336, 196, 176, GOLD, ow=8)
    outlined_ellipse(512, 372, 58, 124, BROWN, rot=-0.3, ow=8)   # near ear
    ellipse(336, 238, 120, 62, GOLD_L)                            # forehead sheen
    # muzzle, huge grin, tongue out
    outlined_ellipse(352, 436, 118, 78, CREAM, ow=7)
    outlined_ellipse(352, 392, 46, 32, INK, ow=0)                 # nose
    ellipse(336, 380, 16, 10, (110, 96, 104))
    arc(352, 420, 92, 62, 0.25, math.pi - 0.25, 11, INK)          # grin
    poly([(318, 472), (392, 472), (384, 548), (330, 548)], INK)   # tongue outline
    poly([(326, 472), (384, 472), (378, 538), (336, 538)], PINK)
    line((356, 486), (356, 528), 6, (214, 96, 112))
    # square teeth peeking over the grin
    rect(272, 452, 306, 486, WHITE)
    rect(398, 452, 432, 486, WHITE)
    line((272, 486), (306, 486), 6, INK)
    line((398, 486), (432, 486), 6, INK)
    # eyes glancing up at his partner in crime, brows raised in delight
    for cx in (262, 430):
        outlined_ellipse(cx, 322, 40, 48, WHITE, ow=7)
        disc(cx + 16, 306, 17, INK)
        disc(cx + 22, 298, 6, WHITE)
        arc(cx, 262, 46, 30, math.pi * 1.15, math.pi * 1.85, 11, INK)
    # rosy cheeks
    ellipse(196, 420, 34, 22, PINK)
    ellipse(500, 420, 34, 22, PINK)
    # guard cap, askew, plain gold badge (no lettering)
    poly([(196, 226), (470, 176), (492, 116), (250, 92), (196, 150)], INK)
    poly([(206, 218), (460, 170), (480, 122), (254, 100), (206, 150)], NAVY)
    poly([(440, 172), (566, 196), (560, 226), (446, 212)], INK)   # brim
    poly([(446, 180), (552, 200), (548, 218), (450, 206)], NAVY)
    disc(340, 150, 27, YELLOW)
    disc(340, 150, 27, YELLOW)
    sparkle(340, 150, 17, (255, 240, 180))

    # ---- raccoon on the counter ----
    # ringed tail curling out behind
    curve([(884, 356), (972, 330), (986, 238), (918, 196)], 58, INK)
    curve([(884, 356), (972, 330), (986, 238), (918, 196)], 44, GREY)
    for x, y in [(946, 322), (972, 268), (950, 216)]:
        disc(x, y, 23, GREY_D)
        disc(x, y, 12, GREY)
    # sack of loot over the shoulder, snacks poking out
    outlined_ellipse(884, 300, 66, 80, (150, 108, 66), rot=0.35, ow=7)
    cookie(856, 222, 26)
    poly([(906, 238), (934, 186), (962, 238)], RED)
    line((838, 252), (892, 236), 16, BROWN)
    # body + feet on the counter
    outlined_ellipse(788, 322, 92, 86, GREY, ow=8)
    outlined_ellipse(788, 348, 56, 54, GREY_L, ow=0)
    outlined_ellipse(726, 402, 42, 18, GREY_D, ow=6)
    outlined_ellipse(842, 402, 42, 18, GREY_D, ow=6)
    # arm reaching down for the dog's tray
    line((724, 330), (668, 412), 38, INK)
    line((724, 330), (668, 412), 25, GREY)
    disc(664, 420, 20, GREY_D)
    for dx in (-14, 0, 14):  # grabby fingers
        line((664 + dx, 428), (660 + dx, 448), 9, GREY_D)
    # other arm hugging a cookie bigger than its head
    cookie(884, 352, 52)
    line((842, 318), (876, 352), 40, INK)
    line((842, 318), (876, 352), 27, GREY)
    disc(880, 356, 20, GREY_D)
    # head with mask, stuffed cheeks, smug grin
    poly([(716, 196), (736, 128), (786, 168)], INK)
    poly([(724, 188), (740, 142), (776, 168)], GREY)
    poly([(856, 196), (838, 128), (788, 168)], INK)
    poly([(848, 188), (832, 142), (796, 168)], GREY)
    outlined_ellipse(786, 222, 88, 76, GREY_L, ow=8)
    ellipse(716, 262, 34, 30, GREY_L)   # bulging cheeks
    ellipse(856, 262, 34, 30, GREY_L)
    arc(716, 262, 34, 30, 1.2, 4.4, 6, INK)
    arc(856, 262, 34, 30, -1.3, 1.9, 6, INK)
    # bandit mask
    poly([(700, 206), (872, 206), (860, 252), (786, 236), (712, 252)], INK)
    for cx in (748, 824):  # gleeful eyes in the mask
        disc(cx, 226, 15, WHITE)
        disc(cx - 4, 230, 8, INK)
        disc(cx - 1, 226, 3, WHITE)
    outlined_ellipse(786, 262, 20, 14, INK, ow=0)  # nose
    arc(786, 268, 40, 30, 0.35, math.pi - 0.35, 8, INK)  # smug grin
    cookie(786, 306, 22)  # one more, mid-stuff

    # string of sausages dangling off the counter front, loot in transit
    pts = [(896, 404), (884, 486), (842, 552), (786, 576)]
    curve(pts, 9, INK)
    for x, y, r in [(890, 448, 1.35), (866, 518, 1.0), (814, 564, 0.45)]:
        outlined_ellipse(x, y, 36, 17, (196, 92, 70), rot=r, ow=5)

    # crumbs, hearts, sparkles: pure wordless delight
    for x, y in [(560, 560), (612, 606), (700, 560), (520, 640), (760, 620)]:
        disc(x, y, 7, COOKIE)
    heart(600, 210, 26)
    heart(676, 150, 19)
    heart(120, 470, 20)
    sparkle(540, 300, 20)
    sparkle(958, 120, 18)
    sparkle(84, 660, 16)


def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    draw()
    data = encode_png()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as fh:
            fh.write(data)
    except OSError:
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as fh:
            fh.write(data)


if __name__ == "__main__":
    main()
