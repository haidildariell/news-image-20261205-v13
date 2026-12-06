#!/usr/bin/env python3
"""News-image broadsheet: Saturday 5 December 2026 world news in one image.
Standard library only. All drawing is done with code below; the 5x7 bitmap
font is embedded as data; no files are read. Output: /output/entry.png
Deterministic: no randomness, no timestamps in the PNG.
"""
import os
import struct
import zlib

W, H = 2200, 3100
IMG = bytearray(W * H * 3)

# ---------------------------------------------------------------- colours
PAPER = (247, 243, 234)
INK = (20, 24, 38)
RED = (178, 34, 34)
NAVY = (24, 48, 96)
GREEN = (27, 120, 60)
BLUE = (30, 90, 180)
AMBER = (188, 128, 8)
GREY = (96, 96, 100)
LIGHT = (232, 226, 212)
WHITE = (255, 255, 255)
SKY = (178, 208, 235)
SKY_DUSK = (240, 178, 110)
GROUND = (120, 96, 66)

# ------------------------------------------------------------------- font
# 5x7 bitmap font: each glyph is 7 rows, each row a 5-bit int (MSB = left).
FONT = {
    'A': (14, 17, 17, 31, 17, 17, 17), 'B': (30, 17, 17, 30, 17, 17, 30),
    'C': (14, 17, 16, 16, 16, 17, 14), 'D': (30, 17, 17, 17, 17, 17, 30),
    'E': (31, 16, 16, 30, 16, 16, 31), 'F': (31, 16, 16, 30, 16, 16, 16),
    'G': (14, 17, 16, 23, 17, 17, 15), 'H': (17, 17, 17, 31, 17, 17, 17),
    'I': (14, 4, 4, 4, 4, 4, 14), 'J': (7, 2, 2, 2, 2, 18, 12),
    'K': (17, 18, 20, 24, 20, 18, 17), 'L': (16, 16, 16, 16, 16, 16, 31),
    'M': (17, 27, 21, 21, 17, 17, 17), 'N': (17, 25, 21, 19, 17, 17, 17),
    'O': (14, 17, 17, 17, 17, 17, 14), 'P': (30, 17, 17, 30, 16, 16, 16),
    'Q': (14, 17, 17, 17, 21, 18, 13), 'R': (30, 17, 17, 30, 20, 18, 17),
    'S': (15, 16, 16, 14, 1, 1, 30), 'T': (31, 4, 4, 4, 4, 4, 4),
    'U': (17, 17, 17, 17, 17, 17, 14), 'V': (17, 17, 17, 17, 17, 10, 4),
    'W': (17, 17, 17, 21, 21, 27, 17), 'X': (17, 17, 10, 4, 10, 17, 17),
    'Y': (17, 17, 10, 4, 4, 4, 4), 'Z': (31, 1, 2, 4, 8, 16, 31),
    '0': (14, 17, 19, 21, 25, 17, 14), '1': (4, 12, 4, 4, 4, 4, 14),
    '2': (14, 17, 1, 6, 8, 16, 31), '3': (31, 2, 4, 2, 1, 17, 14),
    '4': (2, 6, 10, 18, 31, 2, 2), '5': (31, 16, 30, 1, 1, 17, 14),
    '6': (6, 8, 16, 30, 17, 17, 14), '7': (31, 1, 2, 4, 8, 8, 8),
    '8': (14, 17, 17, 14, 17, 17, 14), '9': (14, 17, 17, 15, 1, 2, 12),
    ' ': (0, 0, 0, 0, 0, 0, 0), '.': (0, 0, 0, 0, 0, 12, 12),
    ',': (0, 0, 0, 0, 12, 4, 8), ':': (0, 12, 12, 0, 12, 12, 0),
    ';': (0, 12, 12, 0, 12, 4, 8), '!': (4, 4, 4, 4, 4, 0, 4),
    '?': (14, 17, 1, 6, 4, 0, 4), "'": (4, 4, 8, 0, 0, 0, 0),
    '"': (10, 10, 10, 0, 0, 0, 0), '-': (0, 0, 0, 14, 0, 0, 0),
    '/': (1, 2, 2, 4, 8, 8, 16), '(': (2, 4, 8, 8, 8, 4, 2),
    ')': (8, 4, 2, 2, 2, 4, 8), '%': (25, 26, 2, 4, 8, 11, 19),
    '&': (12, 18, 20, 8, 21, 18, 13), '+': (0, 4, 4, 31, 4, 4, 0),
    '=': (0, 0, 31, 0, 31, 0, 0), '$': (4, 15, 20, 14, 5, 30, 4),
    '#': (10, 10, 31, 10, 31, 10, 10), '_': (0, 0, 0, 0, 0, 0, 31),
    '*': (0, 21, 14, 21, 0, 0, 0), '>': (8, 4, 2, 1, 2, 4, 8),
    '<': (2, 4, 8, 16, 8, 4, 2), '[': (14, 8, 8, 8, 8, 8, 14),
    ']': (14, 2, 2, 2, 2, 2, 14), '@': (14, 17, 23, 21, 22, 16, 14),
}

# ------------------------------------------------------------- primitives
def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        IMG[i], IMG[i + 1], IMG[i + 2] = c


def fill(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            IMG[i], IMG[i + 1], IMG[i + 2] = c


def rect(x, y, w, h, c, t=2):
    fill(x, y, w, t, c)
    fill(x, y + h - t, w, t, c)
    fill(x, y, t, h, c)
    fill(x + w - t, y, t, h, c)


def hline(x, y, w, c, t=2):
    fill(x, y, w, t, c)


def vline(x, y, h, c, t=2):
    fill(x, y, t, h, c)


def line(x0, y0, x1, y1, c, t=2):
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = x0, y0
    while True:
        fill(x - t // 2, y - t // 2, t, t, c)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy


def disc(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                px(xx, yy, c)


def ring(cx, cy, r, c, t=3):
    for yy in range(cy - r - t, cy + r + t + 1):
        for xx in range(cx - r - t, cx + r + t + 1):
            d = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
            if (r - t) * (r - t) <= d <= (r + t) * (r + t):
                px(xx, yy, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, c)


# ------------------------------------------------------------------- text
def text(x, y, s, c, string):
    string = string.upper()
    cx = x
    for ch in string:
        g = FONT.get(ch, FONT[' '])
        for r in range(7):
            row = g[r]
            for col in range(5):
                if row & (16 >> col):
                    fill(cx + col * s, y + r * s, s, s, c)
        cx += 6 * s
    return cx - x


def text_w(string, s):
    return len(string.upper()) * 6 * s


def text_centered(cx, y, s, c, string):
    return text(cx - text_w(string, s) // 2, y, s, c, string)


def wrap(s, max_chars):
    words = s.split(' ')
    lines = []
    cur = ''
    for wd in words:
        if not cur:
            cur = wd
        elif len(cur) + 1 + len(wd) <= max_chars:
            cur += ' ' + wd
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def para(x, y, w, s, c, string, lh=None):
    max_chars = max(1, w // (6 * s))
    lines = wrap(string.upper(), max_chars)
    if lh is None:
        lh = 7 * s + 4
    for ln in lines:
        text(x, y, s, c, ln)
        y += lh
    return y


# -------------------------------------------------------------- png write
def _chunk(typ, data):
    out = struct.pack('>I', len(data)) + typ + data
    out += struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff)
    return out


def save_png(path):
    raw = b''.join(b'\x00' + bytes(IMG[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    data = (b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr)
            + _chunk(b'IDAT', zlib.compress(raw, 6)) + _chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return len(data)


# ----------------------------------------------------------------- scenes
# Every scene fills its whole box: sky bands, ground, and 3+ pictorial
# elements, so no card is ever a flat empty field.

def _sky(x, y, w, h, top, bot):
    fill(x, y, w, h // 2, top)
    fill(x, y + h // 2, w, h - h // 2, bot)


def _ground(x, y, w, h, c):
    fill(x, y + int(h * 0.72), w, h - int(h * 0.72), c)


def scene_burst(x, y, w, h):
    _sky(x, y, w, h, (64, 32, 24), (140, 70, 30))
    _ground(x, y, w, h, (40, 28, 20))
    cx, cy = x + w // 2, y + h // 2
    for ang in range(0, 360, 30):
        import math
        dx = int(70 * math.cos(math.radians(ang)))
        dy = int(70 * math.sin(math.radians(ang)))
        line(cx, cy, cx + dx, cy + dy, (255, 200, 60), 5)
    disc(cx, cy, 34, (255, 220, 80))
    disc(cx - 14, cy - 8, 16, (255, 120, 20))
    disc(cx + 18, cy + 12, 12, (200, 60, 10))
    for i in range(5):
        disc(x + 20 + i * 26, y + h - 18, 14, (90, 70, 60))
    fill(x + 12, y + h - 60, 26, 42, (30, 22, 16))
    fill(x + w - 46, y + h - 70, 30, 52, (30, 22, 16))


def scene_mine(x, y, w, h):
    _sky(x, y, w, h, SKY, (220, 200, 160))
    poly([(x, y + h), (x + w // 4, y + 20), (x + w // 2, y + h)], (150, 110, 70))
    poly([(x + w // 3, y + h), (x + w * 2 // 3, y + 10), (x + w, y + h)],
         (120, 88, 55))
    _ground(x, y, w, h, (90, 66, 40))
    fill(x + w // 2 - 34, y + h - 78, 68, 78, (40, 28, 18))
    disc(x + w // 2, y + h - 78, 30, (12, 10, 8))
    fill(x + 16, y + h - 46, 40, 46, (70, 50, 30))
    fill(x + w - 60, y + h - 56, 44, 56, (70, 50, 30))
    for i in range(4):
        disc(x + w // 2 - 60 + i * 40, y + h - 12, 8, (255, 210, 60))


def scene_flag(x, y, w, h):
    for i in range(7):
        fill(x, y + i * h // 7, w, h // 7 + 1,
             (178, 34, 34) if i % 2 == 0 else WHITE)
    fill(x, y, w // 2, h * 4 // 7, (24, 48, 96))
    for r in range(4):
        for c in range(6):
            disc(x + 14 + c * 30, y + 14 + r * 26, 4, WHITE)
    _ground(x, y, w, h, (60, 60, 60))
    fill(x + w // 2 - 6, y + 10, 12, h - 10, (80, 60, 30))


def scene_rocket(x, y, w, h):
    _sky(x, y, w, h, (10, 16, 44), (30, 50, 100))
    for i, (sx, sy) in enumerate([(18, 14), (w - 30, 22), (30, 60),
                                 (w - 44, 70), (w // 2, 12), (60, 30)]):
        disc(x + sx, y + sy, 3, WHITE)
    cx = x + w // 2
    poly([(cx, y + 16), (cx - 22, y + 90), (cx + 22, y + 90)], (200, 40, 30))
    fill(cx - 20, y + 88, 40, 70, (220, 220, 225))
    disc(cx, y + 120, 10, (30, 90, 180))
    poly([(cx - 20, y + 150), (cx - 40, y + 185), (cx - 20, y + 168)], RED)
    poly([(cx + 20, y + 150), (cx + 40, y + 185), (cx + 20, y + 168)], RED)
    poly([(cx - 10, y + 158), (cx, y + 200), (cx + 10, y + 158)],
         (255, 180, 40))
    _ground(x, y, w, h, (70, 60, 50))
    disc(x + 30, y + h - 24, 12, (140, 140, 140))
    disc(x + w - 40, y + h - 20, 9, (140, 140, 140))


def scene_vote(x, y, w, h):
    _sky(x, y, w, h, (200, 220, 240), (240, 235, 220))
    _ground(x, y, w, h, (150, 120, 80))
    fill(x + w // 2 - 46, y + h // 2 - 10, 92, 70, (24, 48, 96))
    fill(x + w // 2 - 46, y + h // 2 - 22, 92, 14, (180, 40, 40))
    fill(x + w // 2 - 20, y + h // 2 - 26, 40, 6, INK)
    for i, col in enumerate([(220, 60, 60), (40, 120, 220), (40, 180, 80),
                             (240, 200, 40), (160, 80, 200)]):
        disc(x + w // 2 - 70 + i * 36, y + 26, 13, col)
    for i in range(6):
        disc(x + 18 + i * 24, y + h - 22, 9, (220, 60, 60) if i % 2 else (40, 120, 220))
    fill(x + 14, y + 18, 34, 44, (120, 90, 60))
    fill(x + w - 52, y + 22, 36, 40, (120, 90, 60))


def scene_storm(x, y, w, h):
    _sky(x, y, w, h, (90, 100, 115), (140, 150, 165))
    for i in range(4):
        disc(x + 30 + i * 46, y + 18, 18, (70, 78, 92))
    for i in range(14):
        line(x + 12 + i * 28, y + 46, x + 4 + i * 28, y + 78, (180, 200, 220), 3)
    _ground(x, y, w, h, (110, 100, 80))
    poly([(x + 20, y + h - 20), (x + 70, y + h - 90), (x + 120, y + h - 20)],
         (200, 120, 60))
    poly([(x + w - 130, y + h - 20), (x + w - 80, y + h - 96), (x + w - 30, y + h - 20)],
         (60, 120, 180))
    fill(x + w // 2 - 40, y + h - 30, 80, 10, (150, 200, 230))
    disc(x + w // 2, y + 30, 22, (240, 220, 80))


def scene_shield(x, y, w, h):
    _sky(x, y, w, h, (30, 60, 120), (120, 170, 220))
    cx, cy = x + w // 2, y + h // 2 + 6
    poly([(cx - 52, cy - 46), (cx + 52, cy - 46), (cx + 52, cy + 6),
          (cx, cy + 56), (cx - 52, cy + 6)], (20, 90, 160))
    poly([(cx - 38, cy - 34), (cx + 38, cy - 34), (cx + 38, cy + 2),
          (cx, cy + 42), (cx - 38, cy + 2)], (240, 200, 60))
    line(x + 16, y + 18, cx - 30, cy - 40, (255, 120, 40), 4)
    disc(x + 16, y + 18, 8, (255, 120, 40))
    disc(cx - 30, cy - 40, 10, (255, 220, 80))
    _ground(x, y, w, h, (60, 70, 50))
    for i in range(3):
        disc(x + 24 + i * 30, y + h - 16, 10, (40, 90, 60))


def scene_sea(x, y, w, h):
    _sky(x, y, w, h, (150, 190, 225), (210, 225, 240))
    disc(x + w - 40, y + 24, 20, (250, 210, 90))
    fill(x, y + int(h * 0.55), w, h - int(h * 0.55), (20, 70, 120))
    for i in range(4):
        line(x + 10 + i * 8, y + int(h * 0.62) + i * 12,
             x + w - 10 - i * 8, y + int(h * 0.62) + i * 12, (140, 200, 240), 3)
    fill(x + w // 2 - 70, y + h // 2 - 6, 140, 34, (120, 40, 30))
    fill(x + w // 2 - 20, y + h // 2 - 30, 26, 26, (200, 200, 200))
    fill(x + w // 2 - 20, y + h // 2 - 40, 8, 12, (60, 60, 60))
    disc(x + w // 2 + 60, y + h // 2 - 30, 16, (255, 140, 30))
    disc(x + w // 2 + 78, y + h // 2 - 18, 10, (255, 200, 60))


def scene_crowd(x, y, w, h):
    _sky(x, y, w, h, (210, 190, 160), (240, 225, 200))
    _ground(x, y, w, h, (120, 100, 80))
    for r in range(3):
        for c in range(7):
            hx = x + 22 + c * 30 + (r % 2) * 12
            hy = y + 30 + r * 34
            disc(hx, hy, 10, (240, 200, 160))
            fill(hx - 12, hy + 10, 24, 18, (40 + r * 30, 70, 110))
    fill(x + w // 2 - 60, y + h - 66, 120, 40, (30, 60, 120))
    fill(x + w // 2 - 44, y + h - 86, 88, 22, (200, 220, 240))
    for i in range(3):
        disc(x + w // 2 - 50 + i * 50, y + 16, 6, (100, 100, 100))


def scene_bus(x, y, w, h):
    _sky(x, y, w, h, SKY, (225, 225, 210))
    _ground(x, y, w, h, (70, 70, 70))
    fill(x, y + int(h * 0.72), w, 8, WHITE)
    fill(x + 14, y + 30, 120, 54, (230, 180, 40))
    for i in range(3):
        fill(x + 24 + i * 36, y + 40, 26, 22, (180, 220, 240))
    disc(x + 40, y + 92, 12, INK)
    disc(x + 110, y + 92, 12, INK)
    fill(x + w - 130, y + 46, 100, 38, (240, 240, 240))
    fill(x + w - 120, y + 54, 22, 16, (180, 220, 240))
    fill(x + w - 92, y + 54, 22, 16, (180, 220, 240))
    disc(x + w - 108, y + 88, 10, INK)
    disc(x + w - 48, y + 88, 10, INK)
    disc(x + w // 2, y + 34, 14, (255, 200, 60))
    disc(x + w // 2 + 12, y + 26, 8, (255, 120, 20))


def scene_ball(x, y, w, h):
    _sky(x, y, w, h, (140, 200, 240), (200, 230, 250))
    fill(x, y + int(h * 0.55), w, h - int(h * 0.55), (40, 140, 60))
    for i in range(3):
        line(x + 10, y + int(h * 0.62) + i * 18, x + w - 10,
             y + int(h * 0.62) + i * 18, (220, 240, 220), 2)
    fill(x + 18, y + 26, 8, 60, WHITE)
    fill(x + w - 26, y + 26, 8, 60, WHITE)
    fill(x + 18, y + 26, w - 36, 8, WHITE)
    disc(x + w // 2, y + h // 2, 30, WHITE)
    disc(x + w // 2, y + h // 2, 12, INK)
    for i in range(5):
        disc(x + w // 2 - 20 + i * 10, y + h // 2 - 24, 3, INK)
    disc(x + 30, y + h - 26, 12, (255, 255, 255))


def scene_race(x, y, w, h):
    _sky(x, y, w, h, (60, 80, 130), (150, 180, 220))
    for i in range(12):
        fill(x + i * (w // 12), y + 14, w // 12, 16,
             WHITE if i % 2 == 0 else INK)
    _ground(x, y, w, h, (50, 50, 55))
    line(x, y + int(h * 0.72), x + w, y + int(h * 0.72), WHITE, 4)
    fill(x + w // 2 - 70, y + h - 78, 140, 34, (200, 30, 30))
    fill(x + w // 2 - 50, y + h - 96, 100, 20, (220, 220, 220))
    disc(x + w // 2 - 40, y + h - 40, 14, INK)
    disc(x + w // 2 + 40, y + h - 40, 14, INK)
    disc(x + 26, y + 30, 16, (250, 210, 90))
    for i in range(3):
        disc(x + w - 30 - i * 24, y + h - 20, 7, (255, 220, 80))


def scene_skyline(x, y, w, h):
    _sky(x, y, w, h, (240, 180, 100), (250, 220, 160))
    disc(x + w - 44, y + 26, 22, (255, 240, 180))
    _ground(x, y, w, h, (60, 55, 50))
    heights = [90, 130, 70, 150, 100, 120, 80]
    bw = w // 7
    for i, hh in enumerate(heights):
        bx = x + i * bw + 4
        fill(bx, y + h - hh - 20, bw - 8, hh, (40, 44, 60))
        for r in range(3):
            for c in range(2):
                fill(bx + 8 + c * 14, y + h - hh - 8 + r * 22, 8, 10,
                     (255, 220, 120))
    disc(x + w // 2, y + 34, 12, (255, 120, 40))


def scene_chart(x, y, w, h):
    _sky(x, y, w, h, (230, 235, 245), (210, 215, 230))
    _ground(x, y, w, h, (200, 200, 195))
    line(x + 20, y + 20, x + 20, y + h - 30, INK, 3)
    line(x + 20, y + h - 30, x + w - 16, y + h - 30, INK, 3)
    pts = [(x + 24, y + 30), (x + w // 3, y + 52), (x + w // 2, y + 44),
           (x + w * 2 // 3, y + 90), (x + w - 24, y + 120)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], RED, 4)
    for p in pts:
        disc(p[0], p[1], 6, RED)
    disc(x + w - 40, y + 26, 20, (240, 200, 60))
    text(x + w - 48, y + 16, 2, INK, 'B')
    disc(x + 44, y + 30, 14, (240, 200, 60))
    text(x + 38, y + 22, 2, INK, '$')


def scene_ai(x, y, w, h):
    _sky(x, y, w, h, (16, 20, 44), (40, 60, 110))
    nodes = [(x + 30, y + 30), (x + w // 2, y + 24), (x + w - 34, y + 40),
             (x + 50, y + 80), (x + w - 50, y + 90), (x + w // 2, y + 70),
             (x + 34, y + h - 30), (x + w - 40, y + h - 24)]
    for i in range(len(nodes) - 1):
        line(nodes[i][0], nodes[i][1], nodes[i + 1][0], nodes[i + 1][1],
             (80, 160, 255), 2)
    line(nodes[0][0], nodes[0][1], nodes[5][0], nodes[5][1], (80, 160, 255), 2)
    for nx, ny in nodes:
        disc(nx, ny, 7, (120, 200, 255))
    fill(x + w // 2 - 26, y + h // 2 - 6, 52, 40, (20, 40, 90))
    rect(x + w // 2 - 26, y + h // 2 - 6, 52, 40, (120, 200, 255), 2)
    text(x + w // 2 - 12, y + h // 2 + 4, 2, WHITE, 'AI')


SCENES = {
    'burst': scene_burst, 'mine': scene_mine, 'flag': scene_flag,
    'rocket': scene_rocket, 'vote': scene_vote, 'storm': scene_storm,
    'shield': scene_shield, 'sea': scene_sea, 'crowd': scene_crowd,
    'bus': scene_bus, 'ball': scene_ball, 'race': scene_race,
    'skyline': scene_skyline, 'chart': scene_chart, 'ai': scene_ai,
}


# ------------------------------------------------------------- story data
CHIP_COLORS = {'CONFIRMED': GREEN, 'OFFICIAL': BLUE, 'REPORTED': AMBER,
               'CLAIM': RED}

LEGEND_LABELS = {'CONFIRMED': 'VERIFIED BY 2+ SOURCES',
                 'OFFICIAL': 'GOVERNMENT OR ARMY STATEMENT',
                 'REPORTED': 'ONE NEWSROOM REPORT',
                 'CLAIM': 'UNVERIFIED CLAIM'}

# 13 illustrated cards: (num, title, scene, chip, source, why, lat, lon, place)
CARDS = [
    (1, 'RUSSIAN STRIKES KILL 12 AS 148 PROJECTILES HIT UKRAINE',
     'burst', 'CONFIRMED', 'KYIV INDEPENDENT',
     'BIGGEST SINGLE-DAY TOLL THIS WEEK. KANIV DAM SHUT, POWER GRID HIT.',
     50.4, 30.5, 'KYIV, UKRAINE'),
    (2, 'REKO DIQ SIEGE ENDS: 8 HOSTAGES DEAD, 950+ RESCUED',
     'mine', 'CONFIRMED', 'DAWN',
     'ENDS A THREE-DAY STANDOFF AT THE COPPER-GOLD MINE.',
     29.0, 62.0, 'REKO DIQ, PAKISTAN'),
    (3, 'FORT HOOD GUNMAN EXECUTED BY FIRING SQUAD',
     'flag', 'OFFICIAL', 'US ARMY',
     'FIRST US MILITARY EXECUTION SINCE 1961.',
     31.1, -97.8, 'FORT HOOD, TEXAS'),
    (4, 'TIANWEN-2 COLLECTS ASTEROID SAMPLES AT 03:59 UTC',
     'rocket', 'REPORTED', 'CNSA', '', 39.9, 116.4, 'CHINA'),
    (5, 'GAMBIA VOTES WITH MARBLES AS BARROW SEEKS THIRD TERM',
     'vote', 'CONFIRMED', 'AFP', '', 13.4, -16.6, 'BANJUL, GAMBIA'),
    (6, 'DRONE STRIKES KILL 35 CIVILIANS IN KORDOFAN',
     'burst', 'REPORTED', 'SUDAN TRIBUNE', '', 13.0, 30.0, 'KORDOFAN, SUDAN'),
    (7, 'STORMS FLOOD TENT CAMPS; 570 MENINGITIS CASES SINCE OCT',
     'storm', 'CONFIRMED', 'UN OCHA', '', 31.5, 34.5, 'GAZA'),
    (8, 'SAUDIS DOWN HOUTHI MISSILE AIMED AT RIYADH',
     'shield', 'OFFICIAL', 'SPA', '', 24.7, 46.7, 'RIYADH, SAUDI ARABIA'),
    (9, 'IRAN CLAIMS 5 TANKERS EXPLODED IN THE GULF',
     'sea', 'CLAIM', 'IRAN STATE TV', '', 26.0, 52.0, 'PERSIAN GULF'),
    (10, 'STONES THROWN AT MACHADO CONVOY; LEADER UNHURT',
     'crowd', 'REPORTED', 'EL NACIONAL', '', 10.5, -66.9, 'CARACAS, VENEZUELA'),
    (11, 'BUS AND TAXI COLLIDE; 10 KILLED IN UGANDA',
     'bus', 'CONFIRMED', 'DAILY MONITOR', '', 0.3, 32.6, 'UGANDA'),
    (12, 'CHELSEA BEAT LIVERPOOL 3-0',
     'ball', 'CONFIRMED', 'PREMIER LEAGUE', '', 51.5, -0.1, 'LONDON, ENGLAND'),
    (13, 'HADJAR TAKES FIRST POLE: 1:23.956 IN ABU DHABI',
     'race', 'CONFIRMED', 'FORMULA 1', '', 24.5, 54.4, 'ABU DHABI, UAE'),
]

# Also-on strip: stories 14-30, each with a source.
ALSO_ON = [
    (14, 'INDIA', 'SPICEJET GROUNDS ALL FLIGHTS', 'REUTERS'),
    (15, 'MARKETS', 'BITCOIN HITS LOW OF $40,833', 'BLOOMBERG'),
    (16, 'TECH', 'AI FINDS CRYPTO WEAK SPOTS', 'WIRED'),
    (17, 'BOLIVIA', 'FUEL STRIKE ENTERS DAY 6', 'LA RAZON'),
    (18, 'QATAR', 'DOHA FORUM OPENS', 'AL JAZEERA'),
    (19, 'SPAIN', 'BARCELONA BEAT CELTA 4-1', 'LA LIGA'),
    (20, 'SPAIN', 'RAPHINHA SCORES 100TH GOAL', 'LA LIGA'),
    (21, 'AUSTRALIA', 'EXTREME FIRE DANGER NEAR SYDNEY', 'ABC'),
    (22, 'AUSTRALIA', 'SYDNEY REACHES 40C', 'BOM'),
    (23, 'VATICAN', 'POPE HOSTS CONCERT FOR THE POOR', 'VATICAN NEWS'),
    (24, 'MYANMAR', 'MONKS RALLY IN THE STREETS', 'IRRAWADDY'),
    (25, 'CRYPTO', 'BITCOIN CLOSES AT $41,400', 'COINDESK'),
    (26, 'US', "MANGIONE: 'CERTAINLY NOT A HERO'", 'AP'),
    (27, 'GREECE', 'PORT OFFLINE AFTER CYBERATTACK', 'KATHIMERINI'),
    (28, 'UKRAINE', 'KANIV DAM SHUT AFTER STRIKES', 'UKRINFORM'),
    (29, 'PAKISTAN', '950+ RESCUED AS SIEGE ENDS', 'DAWN'),
    (30, 'US', 'FIRST MILITARY EXECUTION SINCE 1961', 'US ARMY'),
]

NUMBERS = [
    ('12', 'KILLED', 'RUSSIAN STRIKES, UKRAINE'),
    ('35', 'KILLED', 'DRONE STRIKES, SUDAN'),
    ('10', 'KILLED', 'BUS CRASH, UGANDA'),
    ('950+', 'RESCUED', 'REKO DIQ SIEGE'),
    ('148', 'PROJECTILES', 'FIRED AT UKRAINE'),
    ('570', 'CASES', 'MENINGITIS IN GAZA SINCE OCT'),
]

TIMELINE = [
    ('03:59', 'TIANWEN-2 COLLECTS ASTEROID SAMPLES'),
    ('08:00', 'GAMBIA POLLS OPEN, MARBLE VOTING'),
    ('MORNING', 'SUDAN DRONE STRIKES HIT KORDOFAN'),
    ('AFTERNOON', 'FORT HOOD EXECUTION CARRIED OUT'),
    ('17:00', 'GAMBIA POLLS CLOSE'),
    ('EVENING', 'CHELSEA BEAT LIVERPOOL 3-0'),
]

# Simplified continent outlines as (lon, lat) polygons.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 80),
     (-80, 73), (-70, 62), (-55, 52), (-60, 47), (-70, 42), (-75, 35),
     (-80, 32), (-85, 30), (-90, 29), (-97, 26), (-105, 22), (-110, 24),
     (-115, 30), (-125, 40), (-125, 49), (-135, 58), (-155, 58), (-165, 60)],
    [(-55, 60), (-45, 60), (-40, 65), (-30, 68), (-25, 70), (-35, 76),
     (-55, 76), (-60, 70)],
    [(-80, 10), (-75, 5), (-80, -5), (-80, -15), (-75, -25), (-70, -35),
     (-65, -45), (-60, -55), (-55, -40), (-45, -30), (-35, -15), (-35, -5),
     (-45, 0), (-55, 5), (-65, 10), (-75, 12)],
    [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (32, 31), (35, 28),
     (40, 15), (48, 11), (51, 12), (44, 0), (40, -10), (35, -20), (32, -28),
     (25, -34), (18, -35), (15, -25), (12, -15), (9, 4), (-8, 4), (-15, 10)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 58), (28, 60), (30, 70), (40, 68), (45, 60),
     (40, 55), (35, 50), (30, 46), (28, 44), (23, 40), (19, 42), (12, 44),
     (8, 44), (3, 42), (0, 38), (-9, 37)],
    [(30, 70), (40, 68), (55, 70), (70, 72), (90, 75), (110, 76), (130, 72),
     (150, 70), (160, 65), (160, 60), (155, 55), (140, 45), (135, 40),
     (127, 38), (122, 32), (120, 25), (110, 20), (105, 10), (100, 8),
     (95, 15), (90, 22), (85, 20), (80, 10), (75, 8), (70, 20), (65, 25),
     (60, 25), (55, 26), (50, 28), (48, 30), (45, 30), (40, 35), (35, 36),
     (30, 36)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (130, -32), (135, -35),
     (140, -38), (145, -38), (150, -37), (153, -30), (150, -22), (145, -15),
     (142, -11), (137, -12), (135, -15), (132, -12), (130, -13), (126, -14),
     (122, -17), (118, -20)],
]

M = 40  # margin


# ------------------------------------------------------------------ cards
def draw_chip(x, y, label, s=2):
    col = CHIP_COLORS[label]
    w = text_w(label, s) + 16
    h = 7 * s + 12
    fill(x, y, w, h, col)
    text(x + 8, y + 6, s, WHITE, label)
    return w


def draw_card_header(x, y, w, card):
    """Number badge + status chip + source line at the top of a card."""
    num, _title, _scene, chip, source, _why, _lat, _lon, _place = card
    disc(x + 26, y + 26, 18, RED)
    text_centered(x + 26, y + 15, 2, WHITE, str(num))
    draw_chip(x + 52, y + 12, chip, 2)
    text(x + w - text_w(source, 2) - 12, y + 16, 2, GREY, source)


def draw_card(x, y, w, h, card, hero=False):
    num, title, scene, chip, source, why, _lat, _lon, place = card
    fill(x, y, w, h, WHITE)
    rect(x, y, w, h, INK, 3)
    draw_card_header(x, y, w, card)
    scene_h = 300 if hero else 190
    SCENES[scene](x + 6, y + 52, w - 12, scene_h)
    ty = y + 52 + scene_h + 14
    tsc = 4 if hero else 3
    ty = para(x + 14, ty, w - 28, tsc, INK, title)
    if hero and why:
        ty += 6
        ty = para(x + 14, ty, w - 28, 3, RED, 'WHY IT MATTERS: ' + why)
    else:
        ty += 4
        text(x + 14, ty, 2, GREY, 'SOURCE: ' + source)
    hline(x + 14, y + h - 36, w - 28, LIGHT, 2)
    text(x + 14, y + h - 28, 2, NAVY, place)
    return ty


# --------------------------------------------------------------- sections
def masthead():
    y = M
    fill(M, y, W - 2 * M, 190, NAVY)
    text(M + 24, y + 16, 3, (255, 210, 90), 'THE WORLD IN ONE IMAGE')
    text(M + 24, y + 52, 7, WHITE, 'SATURDAY 5 DECEMBER 2026')
    text(M + 24, y + 128, 3, (200, 210, 235),
         'EVERY STORY HAPPENED OR WAS FIRST REPORTED ON SAT 5 DEC 2026, TIMES UTC')
    # story-count badge
    bw = 340
    bx = W - M - bw - 24
    fill(bx, y + 20, bw, 76, RED)
    text_centered(bx + bw // 2, y + 30, 5, WHITE, '30 STORIES')
    text_centered(bx + bw // 2, y + 68, 2, WHITE, '13 ILLUSTRATED + 17 MORE')
    hline(M, y + 204, W - 2 * M, RED, 6)


def draw_stat(cx, y, col_w, big, unit, label):
    """One column of the day-in-numbers strip: big figure + unit + label."""
    text(cx + 10, y, 6, INK, big)
    text(cx + 10 + text_w(big, 6) + 8, y + 14, 2, RED, unit)
    para(cx + 10, y + 52, col_w - 24, 2, GREY, label)


def numbers_strip(y):
    text(M, y, 3, RED, 'THE DAY IN NUMBERS')
    y += 40
    col_w = (W - 2 * M) // 6
    for i, (big, unit, label) in enumerate(NUMBERS):
        cx = M + i * col_w
        if i:
            vline(cx - 6, y, 96, LIGHT, 3)
        draw_stat(cx, y, col_w, big, unit, label)
    return y + 110


def timeline_strip(y):
    text(M, y, 3, RED, 'THE DAY IN UTC — SIX MOMENTS')
    y += 38
    col_w = (W - 2 * M) // 6
    line_y = y + 12
    hline(M + 10, line_y, W - 2 * M - 20, INK, 3)
    for i, (tm, ev) in enumerate(TIMELINE):
        cx = M + i * col_w
        disc(cx + col_w // 2, line_y, 9, RED)
        text_centered(cx + col_w // 2, y + 28, 3, NAVY, tm)
        para(cx + 8, y + 56, col_w - 16, 2, INK, ev)
    return y + 104


def heroes_row(y):
    cw = (W - 2 * M - 16) // 3
    for i in range(3):
        draw_card(M + i * (cw + 8), y, cw, 580, CARDS[i], hero=True)
    return y + 580


def grid_rows(y):
    cw = (W - 2 * M - 32) // 5
    for r in range(2):
        for c in range(5):
            idx = 3 + r * 5 + c
            draw_card(M + c * (cw + 8), y + r * 446, cw, 430, CARDS[idx])
    return y + 2 * 446 - 16


def map_section(y):
    text(M, y, 3, RED, 'WHERE IT HAPPENED — 13 STORIES, NUMBERED')
    y += 40
    mx, my, mw, mh = M, y, W - 2 * M, 300
    fill(mx, my, mw, mh, (214, 228, 240))
    rect(mx, my, mw, mh, INK, 3)
    for cont in CONTINENTS:
        pts = []
        for lon, lat in cont:
            px_ = mx + int((lon + 180) / 360.0 * mw)
            py_ = my + int((80 - lat) / 140.0 * mh)
            pts.append((px_, py_))
        poly(pts, (190, 178, 150))
    for num, _t, _s, _c, _src, _w, lat, lon, _place in CARDS:
        px_ = mx + int((lon + 180) / 360.0 * mw)
        py_ = my + int((80 - lat) / 140.0 * mh)
        disc(px_, py_, 15, RED)
        ring(px_, py_, 15, WHITE, 2)
        text_centered(px_, py_ - 7, 2, WHITE, str(num))
    return my + mh


def also_on_section(y):
    text(M, y, 3, RED, 'ALSO ON SATURDAY — STORIES 14-30')
    y += 40
    col_w = (W - 2 * M) // 3
    rows = 6
    for i, (num, place, headline, source) in enumerate(ALSO_ON):
        col = i // rows
        row = i % rows
        ex = M + col * col_w
        ey = y + row * 34
        disc(ex + 12, ey + 8, 11, NAVY)
        text_centered(ex + 12, ey + 1, 2, WHITE, str(num))
        text(ex + 30, ey, 2, INK, place + ' - ' + headline + ' (' + source + ')')
    return y + rows * 34 + 6


def date_check_section(y):
    fill(M, y, W - 2 * M, 92, (255, 244, 200))
    rect(M, y, W - 2 * M, 92, AMBER, 3)
    text(M + 16, y + 12, 3, AMBER, 'DATE CHECK — WHAT WE LEFT OUT')
    para(M + 16, y + 44, W - 2 * M - 32, 2, INK,
         'FIGURES COUNTED SINCE OCTOBER (MENINGITIS) AND SINCE 1961 '
         '(EXECUTION) ARE CONTEXT, NOT TODAY. ITEMS DATED 4 DEC OR EARLIER '
         'WERE EXCLUDED. EVERY STORY ABOVE IS 5 DECEMBER 2026.')
    return y + 92


def legend_footer(y):
    x = M
    for label in ('CONFIRMED', 'OFFICIAL', 'REPORTED', 'CLAIM'):
        w = draw_chip(x, y, label, 2)
        x += w + 14
        text(x, y + 4, 2, GREY, LEGEND_LABELS[label])
        x += text_w(LEGEND_LABELS[label], 2) + 30
    y += 44
    hline(M, y, W - 2 * M, INK, 3)
    y += 14
    text_centered(W // 2, y, 4, INK, 'A RECORD, NOT A FORECAST')
    y += 44
    text_centered(W // 2, y, 2, GREY,
                  'THE SATURDAY RECORD - 5 DECEMBER 2026 - 30 STORIES - '
                  'ALL TIMES UTC - SOURCES NAMED ON EVERY STORY')
    return y + 30


def main():
    fill(0, 0, W, H, PAPER)
    masthead()
    y = numbers_strip(300)
    y = timeline_strip(y + 16)
    y = heroes_row(y + 16)
    y = grid_rows(y + 16)
    y = map_section(y + 16)
    y = also_on_section(y + 16)
    y = date_check_section(y + 16)
    legend_footer(y + 16)
    size = save_png('/output/entry.png')
    print('wrote /output/entry.png', size, 'bytes, canvas', W, 'x', H)


if __name__ == '__main__':
    main()
