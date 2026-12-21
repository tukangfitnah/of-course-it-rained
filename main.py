#!/usr/bin/env python3
"""One image: rain starts the second the laundry goes out.

The joke is timing made visible: the left half of the yard is still
in sunshine, while one dark cloud has parked exactly over the fresh
line and opened fire. The owner is still pinching the last clothespin
when the first fat drop splashes the white shirt, so her flat
"OF COURSE." lands before she has even let go.

Standard library only; writes a deterministic 1024x1024 PNG.
"""

import math
import os
import struct
import zlib

W = H = 1024
INK = (24, 28, 38)


class Canvas:
    def __init__(self):
        self.px = [bytearray(W * 3) for _ in range(H)]

    def span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(W - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        row = self.px[y]
        if alpha >= 255:
            row[x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
        else:
            a = alpha / 255.0
            for x in range(x0, x1 + 1):
                i = x * 3
                row[i] = int(row[i] * (1 - a) + color[0] * a)
                row[i + 1] = int(row[i + 1] * (1 - a) + color[1] * a)
                row[i + 2] = int(row[i + 2] * (1 - a) + color[2] * a)

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
            self.span(y, x0, x1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if y1 == y2:
                    continue
                if min(y1, y2) <= y < max(y1, y2):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        r = width / 2.0
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy or 1.0
        for y in range(max(0, int(min(y1, y2) - r - 1)),
                       min(H, int(max(y1, y2) + r + 2))):
            lo = None
            for x in range(max(0, int(min(x1, x2) - r - 1)),
                           min(W, int(max(x1, x2) + r + 2))):
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
                ddx = x - (x1 + t * dx)
                ddy = y - (y1 + t * dy)
                if ddx * ddx + ddy * ddy <= r * r:
                    if lo is None:
                        lo = x
                    hi = x
                elif lo is not None:
                    self.span(y, lo, hi, color, alpha)
                    lo = None
            if lo is not None:
                self.span(y, lo, hi, color, alpha)

    def outline_poly(self, pts, width, color=INK):
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            self.line(x1, y1, x2, y2, width, color)

    def outlined_ellipse(self, cx, cy, rx, ry, color, width=7):
        self.ellipse(cx, cy, rx, ry, INK)
        self.ellipse(cx, cy, rx - width, ry - width, color)

    def drop(self, cx, cy, size, color=(96, 196, 255)):
        pts = [(cx, cy - size * 1.7)]
        for i in range(13):
            a = math.pi * (0.15 + 0.7 * i / 12)
            pts.append((cx + size * math.sin(a) * 0.72,
                        cy + size * math.cos(a) * 0.9))
        self.poly(pts, INK)
        inner = [(cx, cy - size * 1.45)]
        for i in range(13):
            a = math.pi * (0.15 + 0.7 * i / 12)
            inner.append((cx + size * math.sin(a) * 0.52,
                          cy + size * math.cos(a) * 0.72))
        self.poly(inner, color)
        self.ellipse(cx - size * 0.22, cy + size * 0.25,
                     size * 0.14, size * 0.24, (225, 248, 255))


FONT = {
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000",) * 7,
}


def draw_text(c, text, x, y, scale, color):
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    c.rect(x + gx * scale, y + gy * scale,
                           x + (gx + 1) * scale - 1,
                           y + (gy + 1) * scale - 1, color)
        x += 6 * scale


def pin(c, x, y):
    c.rrect(x - 9, y - 6, x + 9, y + 34, 5, INK)
    c.rrect(x - 6, y - 3, x + 6, y + 31, 4, (232, 178, 106))
    c.ellipse(x, y + 12, 4, 4, (146, 96, 52))


def clothes(c):
    # Red dress, still dry in the sun.
    dress = [(118, 318), (196, 318), (232, 560), (82, 560)]
    c.poly(dress, (238, 74, 84))
    c.outline_poly(dress, 7)
    c.poly([(118, 318), (196, 318), (188, 372), (126, 372)], (255, 214, 92))
    for x, y in ((130, 450), (180, 500), (105, 520)):
        c.ellipse(x, y, 13, 13, (255, 236, 170))
    # Striped towel.
    c.rrect(252, 322, 372, 596, 8, INK)
    c.rrect(259, 329, 365, 589, 6, (250, 250, 246))
    for i, col in enumerate(((36, 150, 190), (250, 190, 60), (36, 150, 190))):
        c.rect(259, 392 + i * 62, 365, 424 + i * 62, col)
    # Hero white shirt: first spots already on it.
    shirt = [(452, 322), (500, 300), (548, 338), (596, 300), (644, 322),
             (700, 470), (632, 500), (632, 660), (464, 660), (464, 500),
             (396, 470)]
    c.poly(shirt, (252, 253, 255))
    c.outline_poly(shirt, 8)
    c.poly([(500, 300), (548, 352), (596, 300), (572, 292), (548, 322),
            (524, 292)], (226, 236, 246))
    c.line(548, 356, 548, 648, 5, (196, 210, 224))
    for y in (400, 470, 540, 610):
        c.outlined_ellipse(548, y, 9, 9, (255, 255, 255), 4)
    c.ellipse(548, 452, 74, 58, (150, 190, 224), alpha=150)
    c.ellipse(492, 560, 34, 26, (150, 190, 224), alpha=130)
    c.ellipse(606, 586, 28, 22, (150, 190, 224), alpha=130)
    # Blue trousers.
    pants = [(716, 318), (828, 318), (838, 612), (786, 612), (772, 430),
             (758, 612), (706, 612)]
    c.poly(pants, (52, 96, 196))
    c.outline_poly(pants, 7)
    c.rect(716, 318, 828, 356, (38, 74, 158))
    # Yellow socks, the last pair being pinned.
    for x in (868, 928):
        sock = [(x, 318), (x + 44, 318), (x + 44, 452), (x + 66, 486),
                (x + 52, 522), (x, 506)]
        c.poly(sock, (252, 196, 44))
        c.outline_poly(sock, 7)
        c.rect(x, 318, x + 44, 348, (238, 116, 52))
    for x in (132, 184, 282, 342, 482, 614, 736, 808, 888, 948):
        pin(c, x, 306)


def owner(c):
    skin = (244, 178, 128)
    # Body and raised arm reaching the last sock's pin.
    c.poly([(724, 1024), (736, 790), (800, 736), (896, 748), (946, 830),
            (958, 1024)], (20, 168, 164))
    c.outline_poly([(724, 1024), (736, 790), (800, 736), (896, 748),
                    (946, 830), (958, 1024)], 8)
    c.line(884, 780, 944, 356, 62, INK)
    c.line(884, 780, 944, 356, 48, skin)
    c.poly([(846, 806), (918, 748), (946, 826), (876, 876)], (14, 138, 136))
    c.outline_poly([(846, 806), (918, 748), (946, 826), (876, 876)], 7)
    c.outlined_ellipse(946, 338, 34, 40, skin, 7)
    c.line(930, 318, 958, 306, 13, skin)
    c.line(926, 340, 956, 334, 13, skin)
    # Head, turned up at the cloud.
    c.outlined_ellipse(822, 642, 118, 126, skin, 8)
    c.ellipse(806, 540, 122, 62, (92, 52, 34))
    c.outlined_ellipse(716, 548, 48, 52, (92, 52, 34), 6)
    c.poly([(706, 590), (742, 512), (902, 512), (940, 606), (884, 566),
            (770, 560)], (92, 52, 34))
    # Sunglasses pushed up, ready for the sun that just left.
    c.rrect(748, 528, 826, 566, 12, INK)
    c.rrect(838, 528, 916, 566, 12, INK)
    c.rect(758, 536, 788, 546, (120, 210, 235))
    c.rect(848, 536, 878, 546, (120, 210, 235))
    # Eyes locked upward, brows flat with betrayal.
    for cx in (782, 866):
        c.outlined_ellipse(cx, 636, 34, 40, (255, 255, 255), 6)
        c.ellipse(cx - 6, 616, 13, 15, INK)
        c.ellipse(cx - 10, 610, 4, 5, (255, 255, 255))
    c.line(744, 588, 820, 600, 13, INK)
    c.line(904, 588, 830, 600, 13, INK)
    c.line(826, 650, 812, 690, 9, (196, 122, 82))
    c.line(782, 726, 862, 722, 12, INK)  # the flat mouth
    c.ellipse(736, 694, 24, 15, (246, 140, 120), alpha=150)
    c.ellipse(908, 694, 24, 15, (246, 140, 120), alpha=150)
    # One drop has already found her forehead.
    c.drop(742, 584, 17)
    # Empty basket under the other arm: nothing left to hang.
    c.line(756, 806, 676, 902, 56, INK)
    c.line(756, 806, 676, 902, 42, skin)
    basket = [(520, 884), (716, 884), (692, 1010), (546, 1010)]
    c.poly(basket, (204, 146, 82))
    c.outline_poly(basket, 8)
    c.rrect(506, 862, 730, 902, 16, INK)
    c.rrect(514, 869, 722, 895, 12, (226, 170, 102))
    for y in (930, 968):
        c.line(540, y, 700, y, 7, (158, 104, 56))
    c.outlined_ellipse(676, 902, 34, 30, skin, 6)


def cat(c):
    # Dry witness in the sun patch, staring at the rain boundary.
    fur = (70, 74, 88)
    c.ellipse(196, 916, 78, 58, fur)
    c.outlined_ellipse(252, 856, 46, 42, fur, 6)
    c.poly([(222, 830), (230, 786), (256, 822)], fur)
    c.poly([(258, 820), (286, 788), (292, 834)], fur)
    c.ellipse(238, 852, 7, 10, (255, 214, 92))
    c.ellipse(268, 852, 7, 10, (255, 214, 92))
    c.line(126, 946, 62, 884, 22, fur)
    c.line(268, 934, 326, 934, 20, fur)


def scene():
    c = Canvas()
    # Split sky: sunshine left, storm parked over the line right.
    for y in range(0, 836):
        t = y / 836
        sunny = (int(150 + 90 * t), int(214 + 26 * t), int(246 - 60 * t))
        storm = (int(38 + 26 * t), int(50 + 30 * t), int(76 + 34 * t))
        edge = 404 + y * 0.10
        c.span(y, 0, edge, sunny)
        c.span(y, edge, W - 1, storm)
    # Sun with rays, still shining on the dry half.
    for i in range(12):
        a = i * math.pi / 6
        c.line(148 + 104 * math.cos(a), 150 + 104 * math.sin(a),
               148 + 140 * math.cos(a), 150 + 140 * math.sin(a),
               15, (252, 196, 44))
    c.outlined_ellipse(148, 150, 92, 92, (255, 214, 64), 7)
    c.ellipse(118, 140, 10, 14, INK)
    c.ellipse(180, 140, 10, 14, INK)
    for x in range(112, 188, 8):
        c.ellipse(x, 176 + int(16 * math.sin((x - 112) / 76 * math.pi)),
                  6, 6, INK)
    # Fence and ground.
    for x in range(0, W, 92):
        c.rrect(x + 4, 706, x + 84, 850, 8, (122, 82, 52))
        c.rrect(x + 10, 712, x + 78, 844, 6, (146, 102, 64))
    c.rect(0, 836, W - 1, H - 1, (34, 104, 58))
    c.rect(0, 836, 470, H - 1, (74, 142, 66))  # dry sunlit grass
    c.ellipse(700, 962, 270, 42, (52, 110, 140), alpha=170)  # new puddle
    c.ellipse(700, 958, 190, 28, (110, 180, 214), alpha=170)
    for x, y in ((70, 930), (150, 986), (300, 950), (390, 1002)):
        c.line(x, y, x - 12, y - 30, 6, (52, 128, 62))
        c.line(x + 16, y, x + 28, y - 30, 6, (52, 128, 62))
    # Poles and sagging line.
    for x in (58, 982):
        c.rrect(x - 13, 268, x + 13, 900, 8, INK)
        c.rrect(x - 8, 273, x + 8, 895, 6, (132, 88, 52))
    for x in range(58, 983, 4):
        t = (x - 58) / 924
        y = 292 + 26 * math.sin(t * math.pi)
        c.ellipse(x, y, 5, 5, INK)
    clothes(c)
    # The cloud: one dark mass whose left edge matches the rain's edge.
    cloud = (44, 54, 78)
    for cx, cy, rx, ry in ((560, 150, 210, 118), (740, 116, 240, 132),
                           (910, 158, 190, 112), (700, 196, 330, 96)):
        c.ellipse(cx, cy, rx, ry, cloud)
    c.rect(438, 176, 1010, 252, cloud)
    c.ellipse(700, 252, 318, 44, cloud)
    # Half-lidded eyes: it waited for this.
    for cx in (640, 790):
        c.ellipse(cx, 176, 44, 24, (255, 214, 92))
        c.ellipse(cx, 184, 15, 15, INK)
        c.rect(cx - 46, 146, cx + 46, 172, cloud)
        c.line(cx - 44, 172, cx + 44, 172, 9, INK)
    c.line(688, 228, 742, 222, 9, (170, 190, 214))
    # Targeted rain: streaks and fat drops only over the line.
    drops = [(470, 330, 20), (548, 392, 30), (640, 322, 18), (716, 408, 22),
             (812, 338, 19), (902, 430, 24), (428, 470, 16), (596, 540, 17),
             (760, 560, 16), (958, 540, 18), (500, 640, 15), (880, 640, 15)]
    for i in range(46):
        x = 404 + (i * 53) % 590
        y = 286 + (i * 97) % 430
        c.line(x, y, x - 14, y + 52, 7, (150, 214, 252), alpha=190)
    for x, y, s in drops:
        c.drop(x, y, s)
    # Splash crown where the hero drop lands on the shirt: a ring of
    # satellite droplets, no spokes, so it reads as water not snow.
    for dx, dy in ((-58, -8), (-38, -34), (0, -46), (40, -32), (60, -4)):
        c.ellipse(548 + dx, 448 + dy, 10, 13, (140, 218, 255))
    owner(c)
    cat(c)
    # Speech bubble.
    c.poly([(648, 742), (724, 706), (676, 682)], (255, 255, 255))
    c.outline_poly([(648, 742), (724, 706), (676, 682)], 6)
    c.rrect(330, 656, 676, 806, 30, INK)
    c.rrect(338, 664, 668, 798, 24, (255, 255, 255))
    draw_text(c, "OF", 462, 678, 7, INK)
    draw_text(c, "COURSE.", 356, 736, 7, INK)
    return c


def png_bytes(c):
    raw = b"".join(b"\x00" + bytes(row) for row in c.px)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(scene()))
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
