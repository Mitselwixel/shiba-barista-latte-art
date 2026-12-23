#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint.

One original cartoon scene, drawn by a stdlib-only rasterizer at 2x and
box-downsampled to a 1024x1024 PNG: a very focused Shiba Inu barista --
teal bandana, bow tie, cream apron, tongue-tip out in concentration --
leans over a cafe counter and pours a thin milk stream from a steel
pitcher into an oversized ceramic cup, finishing a cream rosetta in the
coffee while one stray milk drop lands on his nose.
"""
import math
import os
import struct
import zlib

S = 2
W = 1024
CW = W * S
buf = bytearray(CW * CW * 3)


def row(y, x0, x1, color, alpha=255):
    if y < 0 or y >= CW:
        return
    x0, x1 = max(0, x0), min(CW - 1, x1)
    if x1 < x0:
        return
    r, g, b = color
    base = (y * CW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[base:base + n * 3] = bytes((r, g, b)) * n
    else:
        ia = 255 - alpha
        for i in range(base, base + n * 3, 3):
            buf[i] = (r * alpha + buf[i] * ia) // 255
            buf[i + 1] = (g * alpha + buf[i + 1] * ia) // 255
            buf[i + 2] = (b * alpha + buf[i + 2] * ia) // 255


def poly(points, color, alpha=255):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(max(0, int(min(ys))), min(CW - 1, int(max(ys)) + 1)):
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if y1 == y2:
                continue
            if min(y1, y2) <= y < max(y1, y2):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            row(y, int(xs[i]), int(xs[i + 1]), color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255, rot=0.0):
    if rot == 0.0:
        for y in range(max(0, int((cy - ry) * S)), min(CW - 1, int((cy + ry) * S) + 1)):
            dy = (y / S - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy) * S
            row(y, int(cx * S - dx), int(cx * S + dx), color, alpha)
        return
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(64):
        t = 2 * math.pi * i / 64
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    poly(pts, color, alpha)


def rect(x, y, w, h, color, alpha=255):
    poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color, alpha)


def rrect(x, y, w, h, r, color, alpha=255):
    rect(x + r, y, w - 2 * r, h, color, alpha)
    rect(x, y + r, w, h - 2 * r, color, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, color, alpha)


def stamp(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def line(p, q, width, color, alpha=255):
    dist = math.hypot(q[0] - p[0], q[1] - p[1])
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        stamp(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t,
              width / 2, color, alpha)


def curve(points, width, color, alpha=255):
    """Quadratic/cubic bezier through control points, stamped round."""
    def pt(t):
        pts = list(points)
        while len(pts) > 1:
            pts = [(pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                    pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
                   for i in range(len(pts) - 1)]
        return pts[0]
    prev = pt(0)
    for i in range(1, 81):
        cur = pt(i / 80)
        line(prev, cur, width, color, alpha)
        prev = cur


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=255):
    prev = None
    steps = 72
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        cur = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev, cur, width, color, alpha)
        prev = cur


def ring(cx, cy, rx, ry, width, color, alpha=255):
    arc(cx, cy, rx, ry, 0, 2 * math.pi, width, color, alpha)


# palette
CREAM = (250, 238, 214)
WALL = (47, 94, 88)
WALL_D = (36, 74, 70)
WOOD = (146, 92, 52)
WOOD_D = (110, 66, 38)
WOOD_L = (178, 120, 70)
ORANGE = (222, 128, 54)
ORANGE_D = (188, 98, 38)
FUR_CREAM = (252, 236, 205)
INK = (43, 32, 28)
TEAL = (24, 122, 116)
TEAL_D = (16, 92, 88)
PINK = (244, 141, 152)
COFFEE = (122, 72, 38)
COFFEE_D = (94, 52, 27)
MILK = (255, 248, 232)
STEEL = (196, 205, 210)
STEEL_D = (140, 152, 160)
RED = (196, 62, 52)
GOLD = (240, 184, 74)


def background():
    rect(0, 0, W, W, WALL)
    for i in range(26):  # soft vertical wall shading
        rect(i * 40, 0, 40, 770, WALL_D, 26 if i % 2 else 0)
    # arched window, left
    rrect(52, 92, 218, 430, 100, (38, 66, 66))
    rrect(68, 108, 186, 398, 86, (168, 205, 196))
    ellipse(150, 215, 52, 52, (250, 222, 150))
    poly([(68, 506), (68, 392), (150, 330), (224, 402), (254, 368), (254, 506)],
         (92, 140, 110))
    line((161, 112), (161, 502), 10, (38, 66, 66))
    line((70, 318), (252, 318), 10, (38, 66, 66))
    # menu board, right: chalk paw + lines, no words to garble
    rrect(782, 86, 196, 268, 14, WOOD_D)
    rrect(796, 100, 168, 240, 10, (40, 52, 50))
    ellipse(880, 158, 27, 21, CREAM)
    for dx, dy in ((-38, -22), (-14, -34), (12, -34), (36, -20)):
        ellipse(880 + dx, 158 + dy, 10, 13, CREAM)
    for i, wlen in enumerate((128, 96, 140, 82)):
        line((818, 222 + i * 34), (818 + wlen, 222 + i * 34), 7, CREAM, 190)
    # shelf with cups
    rect(742, 430, 250, 16, WOOD_D)
    for i, c in enumerate((RED, GOLD, TEAL)):
        x = 770 + i * 74
        poly([(x, 392), (x + 46, 392), (x + 40, 430), (x + 6, 430)], c)
        arc(x + 50, 410, 13, 12, -1.2, 1.2, 6, c)
    # hanging lamps
    for x in (360, 640):
        line((x, 0), (x, 84), 6, INK)
        poly([(x - 52, 132), (x + 52, 132), (x + 26, 82), (x - 26, 82)], GOLD)
        ellipse(x, 140, 20, 14, (255, 230, 160))
        ellipse(x, 190, 86, 52, (255, 220, 150), 34)
    # bunting
    curve([(0, 44), (256, 96), (512, 44)], 4, INK, 120)
    curve([(512, 44), (768, 96), (1024, 40)], 4, INK, 120)
    cols = (RED, GOLD, TEAL, PINK)
    for i in range(12):
        x = 36 + i * 84
        y = 58 + 26 * math.sin(i / 11 * math.pi * 2)
        poly([(x, y), (x + 40, y + 4), (x + 20, y + 44)], cols[i % 4])


def counter():
    rect(0, 764, W, 260, WOOD)
    rect(0, 764, W, 26, WOOD_L)
    for i in range(7):
        line((0, 812 + i * 34), (W, 806 + i * 34), 4, WOOD_D, 130)
    for x in (90, 330, 580, 850):
        line((x, 792), (x + 14, 1024), 4, WOOD_D, 110)
    ellipse(720, 946, 238, 34, (70, 40, 22), 110)   # cup shadow
    ellipse(300, 800, 250, 26, (70, 40, 22), 80)


def shiba():
    # curled tail peeking left, wag arcs
    arc(168, 640, 74, 74, 2.6, 7.6, 54, ORANGE)
    arc(168, 640, 74, 74, 2.6, 7.6, 30, ORANGE_D)
    arc(168, 640, 40, 40, 3.2, 8.4, 34, FUR_CREAM)
    for r in (118, 146):
        arc(168, 640, r, r, 3.5, 4.6, 7, CREAM, 170)
    # torso: shirt + apron
    poly([(252, 790), (268, 560), (340, 500), (520, 500), (596, 560), (612, 790)], TEAL)
    poly([(322, 790), (340, 560), (392, 522), (478, 522), (528, 560), (544, 790)], CREAM)
    line((392, 522), (430, 470), 16, CREAM)
    line((478, 522), (442, 470), 16, CREAM)
    rrect(386, 668, 104, 82, 12, (238, 222, 192))
    line((386, 692), (490, 692), 5, (205, 184, 148))
    ellipse(438, 724, 17, 13, RED)                    # pocket paw badge
    for dx, dy in ((-24, -14), (-8, -22), (9, -22), (24, -13)):
        ellipse(438 + dx, 724 + dy, 6, 8, RED)
    # bow tie
    poly([(436, 574), (372, 544), (372, 604)], RED)
    poly([(436, 574), (500, 544), (500, 604)], RED)
    ellipse(436, 574, 17, 17, (160, 44, 38))
    # ears
    poly([(268, 330), (228, 112), (398, 228)], ORANGE_D)
    poly([(606, 330), (646, 112), (476, 228)], ORANGE_D)
    poly([(286, 292), (262, 168), (358, 244)], PINK)
    poly([(588, 292), (612, 168), (516, 244)], PINK)
    # head
    ellipse(437, 378, 196, 178, ORANGE)
    ellipse(437, 452, 150, 108, FUR_CREAM)            # cream cheeks/muzzle
    ellipse(330, 420, 62, 74, FUR_CREAM)
    ellipse(544, 420, 62, 74, FUR_CREAM)
    ellipse(437, 262, 120, 54, ORANGE)                # forehead
    # bandana
    arc(437, 330, 198, 168, math.pi * 1.08, math.pi * 1.92, 62, TEAL)
    for i in range(9):
        t = math.pi * (1.14 + i * 0.09)
        stamp(437 + 198 * math.cos(t), 330 + 168 * math.sin(t), 8, CREAM, 220)
    poly([(596, 268), (668, 224), (650, 306)], TEAL_D)   # knot tails
    poly([(604, 300), (676, 306), (622, 356)], TEAL)
    ellipse(600, 282, 22, 22, TEAL_D)
    # cream brow spots (classic shiba)
    ellipse(352, 336, 30, 15, FUR_CREAM, rot=-0.25)
    ellipse(522, 336, 30, 15, FUR_CREAM, rot=0.25)
    # eyes locked down-right on the cup, raised brows = focus
    for cx in (356, 518):
        ellipse(cx, 392, 27, 31, (255, 255, 255))
        ellipse(cx + 11, 402, 15, 17, INK)
        stamp(cx + 16, 395, 5, (255, 255, 255))
    arc(356, 356, 34, 20, math.pi * 1.12, math.pi * 1.82, 9, INK)
    arc(518, 350, 34, 20, math.pi * 1.18, math.pi * 1.88, 9, INK)
    # nose + stray milk drop on it
    ellipse(437, 466, 34, 24, INK)
    ellipse(426, 458, 11, 7, (120, 104, 98))
    ellipse(466, 448, 10, 14, MILK)
    stamp(466, 436, 5, MILK)
    # mouth: tiny determined 'o', tongue tip out the side
    ellipse(437, 512, 15, 17, (120, 52, 44))
    ellipse(474, 520, 24, 13, PINK, rot=0.5)
    line((460, 508), (486, 528), 4, (214, 104, 118))
    # blush
    ellipse(302, 470, 30, 16, PINK, 120)
    ellipse(572, 470, 30, 16, PINK, 120)
    # left arm resting on counter, paw flat
    curve([(286, 580), (220, 680), (196, 758)], 74, TEAL)
    ellipse(192, 772, 52, 30, ORANGE)
    ellipse(192, 782, 40, 20, FUR_CREAM)
    for dx in (-24, 0, 24):
        line((192 + dx, 764), (192 + dx, 786), 5, ORANGE_D)
    # right arm reaching to the pitcher
    curve([(580, 580), (648, 566), (690, 540)], 72, TEAL)
    ellipse(700, 534, 44, 36, ORANGE)
    ellipse(712, 546, 30, 22, FUR_CREAM)


def pitcher_and_stream():
    # milk stream first (behind pitcher lip, into cup)
    curve([(742, 560), (736, 646), (724, 742)], 9, MILK)
    curve([(742, 560), (736, 646), (724, 742)], 4, (255, 255, 255))
    stamp(724, 752, 12, MILK, 200)
    # tilted steel pitcher
    poly([(648, 470), (748, 442), (772, 556), (700, 600), (640, 566)], STEEL)
    poly([(648, 470), (700, 458), (688, 592), (640, 566)], STEEL_D)
    ellipse(700, 458, 56, 20, STEEL_D, rot=-0.24)
    ellipse(700, 458, 44, 14, MILK, rot=-0.24)
    poly([(744, 452), (786, 500), (752, 512)], STEEL)      # spout
    arc(648, 516, 34, 44, 1.7, 4.6, 13, STEEL_D)           # handle
    line((676, 486), (668, 566), 8, (255, 255, 255), 150)
    # paw gripping over the handle
    ellipse(646, 500, 34, 30, ORANGE)
    for dy in (-16, 2, 20):
        line((626, 500 + dy), (660, 496 + dy), 5, ORANGE_D)


def cup():
    # saucer
    ellipse(722, 928, 226, 40, (238, 228, 208))
    ellipse(722, 920, 226, 40, CREAM)
    ellipse(722, 920, 150, 26, (226, 210, 184))
    # handle behind body
    arc(898, 842, 58, 62, -1.35, 1.35, 30, RED)
    arc(898, 842, 58, 62, -1.35, 1.35, 14, (226, 96, 82))
    # ceramic body
    poly([(540, 782), (904, 782), (862, 908), (722, 934), (582, 908)], RED)
    poly([(540, 782), (640, 782), (618, 920), (582, 908)], (172, 50, 42))
    ellipse(722, 782, 182, 58, (244, 232, 212))            # rim
    ellipse(722, 784, 164, 50, COFFEE)                     # coffee surface
    ellipse(722, 784, 164, 50, COFFEE_D, 60)
    # rosetta latte art: stem + layered leaves + heart tip
    curve([(722, 818), (720, 790), (722, 758)], 7, MILK)
    for i in range(5):
        y = 806 - i * 11
        spread = 62 - i * 10
        curve([(722, y), (722 - spread, y - 6), (722 - spread - 16, y - 20)], 9, MILK)
        curve([(722, y), (722 + spread, y - 6), (722 + spread + 16, y - 20)], 9, MILK)
    ellipse(708, 750, 15, 11, MILK, rot=-0.5)
    ellipse(736, 750, 15, 11, MILK, rot=0.5)
    poly([(696, 754), (748, 754), (722, 782)], MILK)
    # paw print on the cup front
    ellipse(722, 876, 26, 20, CREAM)
    for dx, dy in ((-36, -20), (-13, -30), (12, -30), (35, -19)):
        ellipse(722 + dx, 876 + dy, 9, 12, CREAM)
    # steam curls (paw-ish swirls)
    for x, ph in ((640, 0), (806, 2)):
        pts = [(x + 26 * math.sin(ph + i / 9 * math.pi), 716 - i * 17)
               for i in range(10)]
        for a, b in zip(pts, pts[1:]):
            line(a, b, 7, (230, 242, 240), 82)


def props():
    # service bell, left
    ellipse(96, 792, 54, 14, STEEL_D)
    poly([(50,792),(58,752),(80,732),(112,732),(134,752),(142,792)], GOLD)
    stamp(96, 744, 10, GOLD)
    line((70, 768), (84, 752), 7, (255, 255, 255), 170)
    # scattered coffee beans
    for x, y, rot in ((452, 842, 0.4), (502, 884, -0.7), (420, 906, 1.1),
                      (958, 884, 0.2), (986, 824, -0.5), (160, 906, 0.9)):
        ellipse(x, y, 20, 14, (92, 54, 30), rot=rot)
        line((x - 14 * math.cos(rot), y - 14 * math.sin(rot)),
             (x + 14 * math.cos(rot), y + 14 * math.sin(rot)), 4, (60, 34, 18))
    # small plant right of counter
    poly([(940, 700), (1002, 700), (992, 764), (950, 764)], (190, 96, 60))
    for dx, dy, rot in ((-24, -34, -0.7), (0, -48, 0), (24, -34, 0.7)):
        ellipse(971 + dx, 700 + dy, 15, 34, (74, 140, 84), rot=rot)
    # order ticket pinned by the bell: red heart stamp
    rrect(238, 806, 86, 108, 8, CREAM)
    ellipse(268, 846, 14, 12, RED, rot=-0.5)
    ellipse(294, 846, 14, 12, RED, rot=0.5)
    poly([(256, 852), (306, 852), (281, 882)], RED)
    stamp(281, 820, 7, GOLD)


def vignette():
    for i in range(30):
        a = int(70 * (1 - i / 30))
        rect(0, i * 2, W, 2, INK, a // 3)
        rect(0, W - i * 2 - 2, W, 2, INK, a // 2)
        rect(i * 2, 0, 2, W, INK, a // 3)
        rect(W - i * 2 - 2, 0, 2, W, INK, a // 3)


def main():
    background()
    shiba()
    counter()
    props()
    cup()
    pitcher_and_stream()
    vignette()
    # box downsample 2x -> 1024
    out = bytearray(W * W * 3)
    for y in range(W):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) // 4
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) // 4
    raw = b''.join(b'\x00' + bytes(out[y * W * 3:(y + 1) * W * 3])
                   for y in range(W))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, W, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs('/output', exist_ok=True)
    path = '/output/entry.png'
    with open(path, 'wb') as f:
        f.write(png)
    os.chmod(path, 0o644)
    print(path, len(png), 'bytes', f'{W}x{W}')


if __name__ == '__main__':
    main()
