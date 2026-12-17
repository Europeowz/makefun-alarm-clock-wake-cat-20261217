#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

make.fun competition u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3
(harness program/v1).

A pure-stdlib program (no third-party packages, no network, no input files):
it draws one caption-free, text-free cartoon with a small hand-written 2D
rasterizer and writes it to /output/entry.png.

The joke, readable at a glance: a tiny red twin-bell alarm clock, standing
on tiptoes on a stool, is shouting through a huge yellow megaphone at an
enormously fat, blissfully asleep orange cat.  The sound waves bounce off
the cat's head.  The cat has one paw over its ear, a flopped nightcap, and
is so deep asleep it does not even notice.  A tipped-over bucket and puddle
on the floor show the clock already tried water.  No text anywhere in the
picture (the clock dial has tick marks, not digits).

Gate: PNG, 1024x1024, well under 1 MiB.  The render is fully deterministic:
the same bytes every run.
"""

import math
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- constants

W, H = 1024, 1024          # design / output size
SS = 2                     # supersampling factor for smooth edges
SW, SH = W * SS, H * SS

OUT_PATH = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")

# palette
WALL_TOP = (58, 66, 102)
WALL_BOT = (96, 110, 150)
FLOOR = (154, 115, 80)
FLOOR_DARK = (122, 90, 62)
BASEBOARD = (110, 82, 56)
RUG = (168, 93, 99)
WINDOW_FRAME = (239, 231, 214)
WINDOW_SKY = (38, 50, 84)
MOON = (250, 240, 200)
STAR = (255, 244, 200)
PILLOW = (242, 234, 216)
PILLOW_TOP = (247, 242, 230)
BLANKET = (62, 142, 138)
CAT = (245, 154, 62)
CAT_DARK = (222, 122, 31)
CAT_CREAM = (251, 217, 166)
NOSE = (232, 122, 122)
BLUSH = (242, 165, 148)
WHISKER = (122, 74, 33)
NIGHTCAP = (74, 127, 191)
NIGHTCAP_LIGHT = (110, 165, 220)
CLOCK_RED = (232, 75, 60)
CLOCK_DARK = (176, 48, 36)
FACE = (255, 246, 229)
DIAL = (51, 51, 51)
MEGA = (255, 201, 60)
MEGA_RIM = (214, 58, 46)
SOUND = (255, 217, 77)
SWEAT = (127, 196, 232)
BUCKET = (122, 138, 153)
PUDDLE = (168, 212, 232)
STOOL = (138, 90, 52)
BUBBLE = (220, 235, 250)

# ------------------------------------------------------------------- canvas


class Canvas:
    def __init__(self):
        self.px = bytearray(SW * SH * 3)

    def _span(self, y, x0, x1, color):
        """Fill pixels [x0, x1) on scanline y (supersampled coords)."""
        if y < 0 or y >= SH:
            return
        if x0 < 0:
            x0 = 0
        if x1 > SW:
            x1 = SW
        if x1 <= x0:
            return
        r, g, b = color
        base = (y * SW + x0) * 3
        self.px[base:base + (x1 - x0) * 3] = bytes((r, g, b)) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, color):
        x0, y0, x1, y1 = (int(round(v * SS)) for v in (x0, y0, x1, y1))
        for y in range(y0, y1):
            self._span(y, x0, x1, color)

    def circle(self, cx, cy, r, color):
        cx = int(round(cx * SS))
        cy = int(round(cy * SS))
        r = int(round(r * SS))
        if r <= 0:
            return
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            self._span(cy + dy, cx - dx, cx + dx + 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx = int(round(cx * SS))
        cy = int(round(cy * SS))
        rx = int(round(rx * SS))
        ry = int(round(ry * SS))
        if rx <= 0 or ry <= 0:
            return
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            self._span(cy + dy, cx - dx, cx + dx + 1, color)

    def poly(self, pts, color):
        """Scanline fill of a polygon (design coords)."""
        sp = [(int(round(x * SS)), int(round(y * SS))) for x, y in pts]
        if len(sp) < 3:
            return
        edges = []
        n = len(sp)
        for i in range(n):
            x0, y0 = sp[i]
            x1, y1 = sp[(i + 1) % n]
            if y0 == y1:
                continue
            if y0 > y1:
                x0, y0, x1, y1 = x1, y1, x0, y0
            edges.append((y0, y1, x0, (x1 - x0) / float(y1 - y0)))
        if not edges:
            return
        ymin = min(e[0] for e in edges)
        ymax = max(e[1] for e in edges)
        for y in range(ymin, ymax):
            xs = []
            for y0, y1, x0, slope in edges:
                if y0 <= y < y1:
                    xs.append(x0 + (y - y0) * slope)
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(round(xs[i])), int(round(xs[i + 1])) + 1, color)

    def line(self, x0, y0, x1, y1, w, color):
        """Thick line with round caps (design coords)."""
        x0, y0, x1, y1 = float(x0), float(y0), float(x1), float(y1)
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length < 0.001:
            self.circle(x0, y0, w / 2.0, color)
            return
        nx, ny = -dy / length * w / 2.0, dx / length * w / 2.0
        self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                   (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
        self.circle(x0, y0, w / 2.0, color)
        self.circle(x1, y1, w / 2.0, color)

    def arc(self, cx, cy, r, a0, a1, w, color, steps=48):
        """Thick arc; angles in degrees, 0 = east, positive clockwise
        (screen y grows downward)."""
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      w, color)
        self.circle(pts[0][0], pts[0][1], w / 2.0, color)
        self.circle(pts[-1][0], pts[-1][1], w / 2.0, color)

    def rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        self.circle(x0 + r, y0 + r, r, color)
        self.circle(x1 - r, y0 + r, r, color)
        self.circle(x0 + r, y1 - r, r, color)
        self.circle(x1 - r, y1 - r, r, color)

    def star(self, cx, cy, r, color):
        k = 0.28
        pts = []
        for i in range(8):
            ang = math.radians(-90 + i * 45)
            rr = r if i % 2 == 0 else r * k
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        self.poly(pts, color)

    def alpha_circle(self, cx, cy, r, color, alpha):
        """Translucent filled circle (alpha 0..1)."""
        cx = int(round(cx * SS))
        cy = int(round(cy * SS))
        r = int(round(r * SS))
        if r <= 0:
            return
        ar, ag, ab = color
        px = self.px
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            y = cy + dy
            if y < 0 or y >= SH:
                continue
            x0 = max(0, cx - dx)
            x1 = min(SW, cx + dx + 1)
            base = (y * SW + x0) * 3
            for x in range(x0, x1):
                i = base + (x - x0) * 3
                px[i] = int(px[i] * (1 - alpha) + ar * alpha)
                px[i + 1] = int(px[i + 1] * (1 - alpha) + ag * alpha)
                px[i + 2] = int(px[i + 2] * (1 - alpha) + ab * alpha)

    def alpha_ellipse(self, cx, cy, rx, ry, color, alpha):
        cx = int(round(cx * SS))
        cy = int(round(cy * SS))
        rx = int(round(rx * SS))
        ry = int(round(ry * SS))
        if rx <= 0 or ry <= 0:
            return
        ar, ag, ab = color
        px = self.px
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            y = cy + dy
            if y < 0 or y >= SH:
                continue
            x0 = max(0, cx - dx)
            x1 = min(SW, cx + dx + 1)
            base = (y * SW + x0) * 3
            for x in range(x0, x1):
                i = base + (x - x0) * 3
                px[i] = int(px[i] * (1 - alpha) + ar * alpha)
                px[i + 1] = int(px[i + 1] * (1 - alpha) + ag * alpha)
                px[i + 2] = int(px[i + 2] * (1 - alpha) + ab * alpha)

    def downsample(self):
        """2x2 box downsample to 1024x1024 RGB bytes."""
        src = self.px
        out = bytearray(W * H * 3)
        for oy in range(H):
            base0 = (2 * oy) * SW * 3
            base1 = base0 + SW * 3
            obase = oy * W * 3
            for ox in range(W):
                i0 = base0 + ox * 6
                i1 = base1 + ox * 6
                o = obase + ox * 3
                out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) // 4
                out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) // 4
                out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) // 4
        return bytes(out)


def encode_png(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)

    def chunk(tag, data):
        out = bytearray()
        out += struct.pack(">I", len(data))
        out += tag
        out += data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    return bytes(png)


# -------------------------------------------------------------------- scene

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_scene(c):
    # --- wall: soft vertical gradient, night bedroom
    bands = 48
    for i in range(bands):
        t = i / (bands - 1)
        c.rect(0, 820 * i / bands, W, 820 * (i + 1) / bands + 1,
               lerp(WALL_TOP, WALL_BOT, t))

    # --- window, top-left: night sky, crescent moon, stars
    c.rrect(64, 56, 306, 306, 18, WINDOW_FRAME)
    c.rrect(82, 74, 288, 288, 10, WINDOW_SKY)
    c.line(185, 74, 185, 288, 8, WINDOW_FRAME)
    c.line(82, 181, 288, 181, 8, WINDOW_FRAME)
    c.circle(140, 128, 34, MOON)
    c.circle(154, 118, 30, WINDOW_SKY)  # cut the crescent
    for sx, sy, sr in [(235, 105, 12), (255, 155, 9), (120, 225, 10),
                       (225, 240, 12), (265, 210, 8), (105, 155, 7)]:
        c.star(sx, sy, sr, STAR)
    c.rrect(52, 306, 318, 326, 6, WINDOW_FRAME)  # sill

    # a couple of faint stars on the wall, right side
    for sx, sy, sr in [(950, 120, 9), (880, 210, 7), (990, 300, 8)]:
        c.star(sx, sy, sr, (200, 208, 230))

    # --- floor + baseboard
    c.rect(0, 820, W, H, FLOOR)
    c.rect(0, 820, W, 834, BASEBOARD)
    for fy in (872, 918, 964):
        c.line(0, fy, W, fy, 3, FLOOR_DARK)
    c.line(330, 834, 330, H, 3, FLOOR_DARK)
    c.line(700, 834, 700, H, 3, FLOOR_DARK)

    # --- rug
    c.ellipse(560, 938, 445, 62, RUG)
    c.ellipse(560, 938, 400, 48, (188, 110, 116))

    # --- tipped bucket + puddle: the clock already tried water
    c.ellipse(150, 936, 96, 15, PUDDLE)
    c.alpha_ellipse(150, 936, 96, 15, (255, 255, 255), 0.25)
    c.poly([(96, 884), (152, 872), (164, 912), (104, 922)], BUCKET)
    c.line(100, 886, 150, 876, 8, (96, 110, 124))
    c.ellipse(168, 902, 16, 7, PUDDLE)

    # --- stool the clock stands on
    c.rect(238, 812, 364, 832, STOOL)
    c.line(254, 832, 246, 906, 10, STOOL)
    c.line(348, 832, 356, 906, 10, STOOL)
    c.line(250, 872, 352, 872, 7, (110, 70, 40))

    # --- pillow (big, under the cat)
    c.ellipse(640, 806, 335, 96, (214, 204, 186))
    c.ellipse(640, 796, 322, 88, PILLOW)
    c.ellipse(640, 786, 296, 72, PILLOW_TOP)
    c.arc(430, 800, 60, 300, 60, 5, (214, 204, 186), steps=24)
    c.arc(860, 800, 60, 120, 240, 5, (214, 204, 186), steps=24)

    # --- cat body: huge curled orange blob
    c.ellipse(600, 706, 292, 142, CAT)
    # back stripes
    c.arc(520, 660, 90, 200, 330, 16, CAT_DARK, steps=28)
    c.arc(640, 640, 80, 200, 330, 16, CAT_DARK, steps=28)
    c.arc(760, 660, 85, 210, 340, 16, CAT_DARK, steps=28)
    # (tail is drawn after the blanket below, lying on top of it)
    # belly patch peeking above the blanket
    c.ellipse(600, 768, 190, 62, CAT_CREAM)
    # shoulder stripes on the visible flanks
    c.arc(430, 700, 62, 200, 340, 15, CAT_DARK, steps=22)
    c.arc(868, 722, 56, 200, 340, 15, CAT_DARK, steps=22)
    # blanket draped over the lower body (narrow: the stool stays visible)
    top = [(380, 858), (500, 838), (620, 850), (740, 836), (870, 856)]
    c.poly(top + [(892, 906), (360, 906)], BLANKET)
    for i in range(len(top) - 1):
        c.line(top[i][0], top[i][1], top[i + 1][0], top[i + 1][1],
               6, (46, 110, 106))
    c.line(520, 862, 516, 896, 5, (46, 110, 106))
    c.line(720, 860, 724, 896, 5, (46, 110, 106))
    # tail curling round the front, lying on the blanket
    c.arc(830, 852, 82, -30, 150, 40, CAT, steps=36)
    c.arc(830, 852, 82, 10, 40, 42, CAT_DARK, steps=12)
    c.arc(830, 852, 82, 100, 130, 42, CAT_DARK, steps=12)

    # front paws resting on the pillow edge
    c.ellipse(520, 836, 74, 32, CAT)
    c.ellipse(700, 840, 74, 32, CAT)
    for px0 in (500, 524, 548):
        c.line(px0, 822, px0, 852, 4, CAT_DARK)
    for px0 in (680, 704, 728):
        c.line(px0, 826, px0, 856, 4, CAT_DARK)

    # --- cat head
    # ears first (behind the head circle)
    c.poly([(566, 448), (578, 372), (652, 420)], CAT)          # left ear
    c.poly([(586, 434), (592, 392), (634, 420)], NOSE)         # left inner ear
    c.poly([(758, 402), (812, 348), (848, 428)], CAT)          # right ear
    c.poly([(782, 402), (808, 372), (828, 414)], NOSE)         # right inner ear
    c.circle(690, 540, 156, CAT)                               # head
    # forehead stripes
    c.arc(640, 470, 46, 250, 290, 12, CAT_DARK, steps=14)
    c.arc(700, 455, 46, 250, 290, 12, CAT_DARK, steps=14)
    c.arc(760, 470, 46, 250, 290, 12, CAT_DARK, steps=14)

    # nightcap, flopped over to the left, pompom on the tip
    c.poly([(606, 448), (648, 332), (706, 296), (772, 352), (786, 428),
            (700, 452)], NIGHTCAP)
    c.poly([(640, 388), (668, 340), (716, 322), (742, 372), (700, 408)],
           NIGHTCAP_LIGHT)
    c.circle(706, 292, 26, (245, 240, 230))
    c.circle(700, 452, 8, NIGHTCAP_LIGHT)

    # paw pressed against the cheek, under the right ear: "can't hear you"
    c.ellipse(858, 508, 52, 30, CAT)
    c.ellipse(858, 508, 36, 18, CAT_CREAM)
    for px0 in (836, 858, 880):
        c.line(px0, 494, px0, 522, 4, CAT_DARK)

    # closed, blissful eyes (downward curves)
    c.arc(630, 528, 34, 15, 165, 9, (90, 52, 20), steps=24)
    c.arc(748, 528, 34, 15, 165, 9, (90, 52, 20), steps=24)
    # blush
    c.alpha_ellipse(606, 606, 28, 15, BLUSH, 0.55)
    c.alpha_ellipse(782, 606, 28, 15, BLUSH, 0.55)
    # nose + "w" mouth
    c.poly([(680, 584), (712, 584), (696, 606)], NOSE)
    c.arc(684, 612, 13, 15, 165, 6, (90, 52, 20), steps=14)
    c.arc(708, 612, 13, 15, 165, 6, (90, 52, 20), steps=14)
    # whiskers
    for y0, y1 in ((586, 572), (604, 606), (622, 640)):
        c.line(606, y0, 516, y1, 4, WHISKER)
    for y0, y1 in ((586, 572), (604, 606), (622, 640)):
        c.line(786, y0, 876, y1, 4, WHISKER)

    # sleep bubbles drifting up
    c.alpha_circle(884, 372, 26, (235, 242, 252), 0.5)
    c.alpha_circle(922, 312, 18, (235, 242, 252), 0.5)
    c.alpha_circle(952, 262, 12, (235, 242, 252), 0.5)

    # --- alarm clock: tiny, frantic, on the stool
    # legs in a lunge
    c.line(272, 726, 258, 812, 10, CLOCK_DARK)
    c.line(330, 726, 348, 812, 10, CLOCK_DARK)
    c.circle(256, 812, 10, CLOCK_DARK)
    c.circle(350, 812, 10, CLOCK_DARK)
    # bells (domes on top of the body)
    c.circle(232, 552, 42, CLOCK_RED)
    c.circle(368, 552, 42, CLOCK_RED)
    c.circle(232, 506, 11, CLOCK_DARK)
    c.circle(368, 506, 11, CLOCK_DARK)
    # hammer between the bells
    c.line(300, 566, 300, 522, 9, CLOCK_DARK)
    c.circle(300, 514, 13, CLOCK_DARK)
    # body + face
    c.circle(300, 640, 106, CLOCK_RED)
    c.circle(300, 640, 74, FACE)
    # tick marks only -- no digits, no text anywhere
    for i in range(12):
        a = math.radians(i * 30 - 90)
        x0 = 300 + 58 * math.cos(a)
        y0 = 640 + 58 * math.sin(a)
        x1 = 300 + 68 * math.cos(a)
        y1 = 640 + 68 * math.sin(a)
        c.line(x0, y0, x1, y1, 5, DIAL)
    # hands at 7:00
    c.line(300, 640, 272, 668, 8, DIAL)
    c.line(300, 640, 300, 586, 8, DIAL)
    c.circle(300, 640, 9, DIAL)
    # determined eyebrows above the dial
    c.line(252, 552, 284, 566, 7, DIAL)
    c.line(348, 552, 316, 566, 7, DIAL)
    # bell motion arcs (ringing)
    c.arc(232, 552, 58, 150, 250, 6, SOUND, steps=18)
    c.arc(368, 552, 58, 290, 30, 6, SOUND, steps=18)
    c.arc(232, 552, 74, 160, 240, 5, SOUND, steps=16)
    c.arc(368, 552, 74, 300, 20, 5, SOUND, steps=16)
    # shaking lines beside the body
    c.line(176, 610, 196, 610, 5, (255, 255, 255))
    c.line(172, 650, 192, 650, 5, (255, 255, 255))
    c.line(178, 690, 198, 690, 5, (255, 255, 255))
    # flailing left arm
    c.line(210, 648, 168, 576, 11, CLOCK_RED)
    c.line(168, 576, 148, 522, 11, CLOCK_RED)
    c.circle(146, 516, 13, CLOCK_RED)
    # sweat drops flying off
    for sx, sy in ((176, 592), (150, 664), (428, 556)):
        c.circle(sx, sy, 9, SWEAT)
        c.poly([(sx - 8, sy - 4), (sx + 8, sy - 4), (sx, sy - 22)], SWEAT)

    # --- megaphone: big yellow cone aimed at the cat's ear
    c.line(392, 664, 438, 648, 12, CLOCK_RED)  # arm holding it
    c.poly([(436, 612), (436, 682), (552, 712), (552, 582)], MEGA_RIM)
    c.poly([(444, 622), (444, 672), (540, 698), (540, 596)], MEGA)
    c.rect(424, 636, 442, 668, CLOCK_DARK)     # handle
    c.ellipse(548, 647, 12, 58, MEGA_RIM)      # mouth rim
    c.ellipse(548, 647, 7, 48, (255, 226, 120))
    # sound waves racing at the cat...
    c.arc(556, 647, 42, -48, 48, 8, SOUND, steps=20)
    c.arc(556, 647, 78, -48, 48, 8, SOUND, steps=20)
    c.arc(556, 647, 114, -48, 48, 8, SOUND, steps=20)
    # ...and bouncing off the cat's head, up and away (clear of the cap)
    c.arc(830, 360, 80, 200, 340, 7, SOUND, steps=24)


def main():
    c = Canvas()
    draw_scene(c)
    rgb = c.downsample()
    png = encode_png(rgb)
    out_dir = os.path.dirname(OUT_PATH)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(OUT_PATH, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes, %dx%d)" % (OUT_PATH, len(png), W, H))
    return 0


if __name__ == "__main__":
    sys.exit(main())
