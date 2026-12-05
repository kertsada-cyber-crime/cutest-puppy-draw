#!/usr/bin/env python3
"""Draw the Cutest Puppy -- procedural puppy portrait, stdlib only.

Draws one cute puppy (golden fur, floppy ears, huge glossy eyes, tongue
out) on a soft peach meadow background and writes it to /output/entry.png.

No third-party libraries: the PNG encoder is hand-written with zlib and
struct, and every shape is rasterised pixel by pixel from scratch.
Deterministic: running twice produces byte-identical output.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------------------
# Pixel buffer
# ---------------------------------------------------------------------------
buf = bytearray(W * H * 3)


def put(x, y, rgb):
    """Set one pixel (bounds checked)."""
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = rgb[0]
        buf[i + 1] = rgb[1]
        buf[i + 2] = rgb[2]


def blend(x, y, rgb, a):
    """Alpha-blend one pixel over the buffer (a in 0..1)."""
    if 0 <= x < W and 0 <= y < H and a > 0.0:
        i = (y * W + x) * 3
        buf[i] = int(rgb[0] * a + buf[i] * (1.0 - a))
        buf[i + 1] = int(rgb[1] * a + buf[i + 1] * (1.0 - a))
        buf[i + 2] = int(rgb[2] * a + buf[i + 2] * (1.0 - a))


def hline(y, x0, x1, rgb):
    """Fill a horizontal span on row y (clipped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    span = x1 - x0 + 1
    row = bytes(rgb) * span
    buf[i:i + span * 3] = row


def ellipse(cx, cy, rx, ry, rgb):
    """Filled axis-aligned ellipse by scanline."""
    for y in range(int(cy - ry), int(cy + ry) + 1):
        dy = (y - cy) / ry
        if abs(dy) > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        hline(y, cx - dx, cx + dx, rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def ellipse_alpha(cx, cy, rx, ry, rgb, a):
    """Soft (alpha-blended) filled ellipse, e.g. shadows and blush."""
    for y in range(int(cy - ry), int(cy + ry) + 1):
        dy = (y - cy) / ry
        if abs(dy) > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        for x in range(int(cx - dx), int(cx + dx) + 1):
            blend(x, y, rgb, a)


def poly(points, rgb):
    """Filled polygon by scanline (even-odd edge intersections)."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for k in range(n):
            x1, y1p = points[k]
            x2, y2p = points[(k + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            hline(y, xs[k], xs[k + 1], rgb)


def rot_ellipse(cx, cy, rx, ry, angle_deg, rgb, steps=72):
    """Filled ellipse rotated by angle_deg (sampled as a polygon)."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for k in range(steps):
        t = 2.0 * math.pi * k / steps
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    poly(pts, rgb)


def stamp_line(x0, y0, x1, y1, r, rgb):
    """Thick line drawn as a chain of circles (for tails, mouths)."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(1.0, r * 0.6)))
    for k in range(steps + 1):
        t = k / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, rgb)


def arc_line(cx, cy, rx, ry, a0_deg, a1_deg, r, rgb, steps=48):
    """Thick arc (degrees) drawn as a chain of circles."""
    prev = None
    for k in range(steps + 1):
        t = a0_deg + (a1_deg - a0_deg) * k / steps
        rad = math.radians(t)
        p = (cx + rx * math.cos(rad), cy + ry * math.sin(rad))
        if prev is not None:
            stamp_line(prev[0], prev[1], p[0], p[1], r, rgb)
        prev = p


def lerp(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


# ---------------------------------------------------------------------------
# Minimal PNG encoder (zlib + struct, stdlib only)
# ---------------------------------------------------------------------------
def _chunk(ctype, data):
    out = struct.pack(">I", len(data)) + ctype + data
    out += struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
SKY_TOP = (255, 233, 196)
SKY_MID = (255, 214, 165)
SKY_BOT = (255, 196, 143)
SUN = (255, 244, 200)
CLOUD = (255, 251, 242)
GRASS = (168, 213, 162)
GRASS_DARK = (140, 196, 138)
GRASS_LIGHT = (190, 226, 178)
FUR = (240, 178, 92)          # golden fur
FUR_DARK = (214, 148, 62)      # fur shading / outline tone
FUR_LIGHT = (255, 214, 150)    # light fur
CREAM = (255, 241, 214)        # muzzle / chest / belly
EAR = (146, 96, 48)            # floppy ears
EAR_INNER = (120, 76, 36)
DARK = (58, 36, 21)            # eyes / nose outline
NOSE = (107, 58, 42)
TONGUE = (247, 143, 167)
TONGUE_DARK = (232, 110, 138)
BLUSH = (246, 168, 160)
WHITE = (255, 255, 255)


def draw_background():
    # Sky: warm vertical gradient (peach golden-hour).
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            c = lerp(SKY_TOP, SKY_MID, t / 0.55)
        else:
            c = lerp(SKY_MID, SKY_BOT, (t - 0.55) / 0.45)
        hline(y, 0, W - 1, c)

    # Soft sun glow, upper right.
    for r, a in ((150, 0.55), (110, 0.7), (72, 0.9)):
        ellipse_alpha(838, 168, r, r, SUN, a)
    circle(838, 168, 62, (255, 248, 214))

    # Fluffy clouds.
    for cx, cy, s in ((180, 150, 1.0), (880, 330, 0.8), (120, 330, 0.65)):
        circle(cx, cy, int(52 * s), CLOUD)
        circle(cx - int(48 * s), cy + int(14 * s), int(38 * s), CLOUD)
        circle(cx + int(50 * s), cy + int(12 * s), int(40 * s), CLOUD)
        ellipse(cx, cy + int(16 * s), int(72 * s), int(26 * s), CLOUD)

    # Rolling grass hill.
    ellipse(512, 1080, 760, 300, GRASS)
    ellipse(512, 1120, 700, 260, GRASS_DARK)
    # Light grass tufts along the hill crest.
    for cx in (120, 260, 430, 640, 800, 920):
        for dx, h in ((-16, 26), (0, 36), (16, 26)):
            poly([(cx + dx - 5, 838), (cx + dx, 838 - h),
                  (cx + dx + 5, 838)], GRASS_LIGHT)

    # Floating hearts (tiny, soft) in the sky.
    for cx, cy, s in ((150, 470, 13), (880, 470, 11), (905, 610, 9)):
        circle(cx - s * 0.45, cy - s * 0.25, int(s * 0.55), (244, 150, 158))
        circle(cx + s * 0.45, cy - s * 0.25, int(s * 0.55), (244, 150, 158))
        poly([(cx - s, cy), (cx + s, cy), (cx, cy + s * 1.1)],
             (244, 150, 158))

    # Sparkles.
    for cx, cy, s in ((240, 260, 12), (790, 250, 10), (930, 180, 8)):
        poly([(cx, cy - s), (cx + 3, cy - 3), (cx + s, cy), (cx + 3, cy + 3),
              (cx, cy + s), (cx - 3, cy + 3), (cx - s, cy), (cx - 3, cy - 3)],
             (255, 248, 220))


def draw_daisy(cx, cy, s):
    """Small white daisy with a sunny centre, on the grass."""
    for k in range(8):
        a = math.radians(k * 45)
        px, py = cx + int(15 * s * math.cos(a)), cy + int(15 * s * math.sin(a))
        rot_ellipse(px, py, int(11 * s), int(6 * s), math.degrees(a), WHITE)
    circle(cx, cy, int(9 * s), (255, 205, 92))
    circle(cx - 2, cy - 2, int(3 * s), (255, 226, 140))


def draw_puppy():
    # Soft ground shadow.
    ellipse_alpha(512, 912, 305, 40, (90, 60, 30), 0.20)
    ellipse_alpha(512, 912, 250, 30, (90, 60, 30), 0.15)

    # Wagging tail behind the body (right side), clearly a tail: thick at
    # the base, tapering up, same fur colour as the body.
    stamp_line(700, 852, 758, 800, 30, FUR_DARK)
    stamp_line(758, 800, 796, 726, 26, FUR_DARK)
    stamp_line(700, 852, 752, 802, 23, FUR)
    stamp_line(752, 802, 790, 732, 19, FUR)
    circle(790, 732, 20, FUR_LIGHT)

    # Body (sitting) with a darker outline rim.
    ellipse(512, 762, 222, 172, FUR_DARK)
    ellipse(512, 758, 212, 162, FUR)
    # Cream chest / belly patch.
    ellipse(512, 800, 128, 108, CREAM)

    # Hind paw peeking out on the right.
    ellipse(694, 884, 72, 42, FUR_DARK)
    ellipse(694, 880, 64, 36, FUR)

    # Front paws with toe lines.
    for cx in (418, 606):
        ellipse(cx, 888, 66, 44, FUR_DARK)
        ellipse(cx, 884, 58, 38, FUR)
        for dx in (-18, 0, 18):
            stamp_line(cx + dx, 872, cx + dx, 902, 3, FUR_DARK)

    # Floppy ears (behind the head so the head overlaps their tops).
    rot_ellipse(296, 470, 80, 158, 16, EAR)
    rot_ellipse(296, 490, 52, 118, 16, EAR_INNER)
    rot_ellipse(728, 470, 80, 158, -16, EAR)
    rot_ellipse(728, 490, 52, 118, -16, EAR_INNER)

    # Head: big round, with a thin darker rim.
    ellipse(512, 428, 260, 236, FUR_DARK)
    ellipse(512, 428, 250, 226, FUR)

    # Forehead tuft.
    rot_ellipse(478, 214, 16, 34, -24, FUR_LIGHT)
    rot_ellipse(512, 202, 16, 38, 0, FUR_LIGHT)
    rot_ellipse(546, 214, 16, 34, 24, FUR_LIGHT)

    # Cream muzzle (two cheeks + chin).
    ellipse(452, 522, 98, 72, CREAM)
    ellipse(572, 522, 98, 72, CREAM)
    ellipse(512, 566, 74, 46, CREAM)

    # Nose with a glossy highlight.
    ellipse(512, 494, 44, 30, NOSE)
    ellipse(500, 486, 14, 8, (255, 255, 255))

    # Smiling mouth: two arcs dropping from under the nose.
    arc_line(470, 528, 46, 34, 15, 105, 6, DARK)
    arc_line(554, 528, 46, 34, 75, 165, 6, DARK)

    # Tongue sticking out, happy and pink.
    ellipse(512, 606, 42, 52, TONGUE_DARK)
    ellipse(512, 602, 38, 48, TONGUE)
    stamp_line(512, 572, 512, 636, 3, TONGUE_DARK)

    # Huge glossy eyes (the "aww" focus).
    for cx in (412, 612):
        circle(cx, 398, 60, DARK)
        circle(cx - 18, 378, 21, WHITE)
        circle(cx + 20, 420, 9, WHITE)
        circle(cx - 26, 356, 6, WHITE)
    # Eyebrows.
    arc_line(412, 322, 52, 30, 195, 345, 7, FUR_DARK)
    arc_line(612, 322, 52, 30, 195, 345, 7, FUR_DARK)

    # Rosy cheeks.
    ellipse_alpha(326, 502, 44, 26, BLUSH, 0.55)
    ellipse_alpha(698, 502, 44, 26, BLUSH, 0.55)

    # Daisies by the paws.
    draw_daisy(296, 922, 1.0)
    draw_daisy(734, 928, 0.85)


def main():
    draw_background()
    draw_puppy()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    print("wrote /output/entry.png (%d bytes, %dx%d)" % (size, W, H))


if __name__ == "__main__":
    main()
