#!/usr/bin/env python3
"""Check a landscape screenshot for the PS2X touch overlay (see runtime/ps2_android_runtime.cpp).

Samples the centre of a few overlay controls and compares them with the dark game
frame next to them; the overlay draws translucent white discs with outlines.
Pure Python PNG reader (8-bit RGB/RGBA, non-interlaced), no dependencies.
"""
import struct
import sys
import zlib


def read_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, idat, w = 8, b"", 0
    while pos < len(data):
        ln, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
            assert depth == 8 and ctype in (2, 6) and inter == 0, "unsupported PNG"
            bpp = 3 if ctype == 2 else 4
        elif typ == b"IDAT":
            idat += body
        pos += 12 + ln
    raw = zlib.decompress(idat)
    stride = w * bpp
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line)); prev = line
    return w, h, bpp, rows


# raylib keeps the window's logical size (640x448, the PS2 frame) and letterboxes
# it into the display, so overlay fractions are relative to that centred area.
LOGICAL = (640, 448)


def lum(img, fx, fy):
    w, h, bpp, rows = img
    cw = min(w, h * LOGICAL[0] / LOGICAL[1])
    ch = min(h, w * LOGICAL[1] / LOGICAL[0])
    x = int((w - cw) / 2 + fx * cw)
    y = int((h - ch) / 2 + fy * ch)
    r, g, b = rows[y][x * bpp:x * bpp + 3]
    return (r + g + b) / 3


img = read_png(sys.argv[1])
w, h = img[0], img[1]
# coarse luminance map of the whole screenshot, for reading CI logs
shades = " .:-=+*#%@"
for gy in range(20):
    row = ""
    for gx in range(64):
        r, g, b = img[3][int((gy + 0.5) * h / 20)][int((gx + 0.5) * w / 64) * img[2]:][:3]
        row += shades[min(9, (r + g + b) // 3 * 10 // 256)]
    print("|" + row + "|")
if w < h:
    print(f"screenshot is portrait ({w}x{h}); overlay layout is landscape")
    sys.exit(1)
# Stick knobs are drawn at the stick centres in the outline colour (white, 45 %),
# the strongest overlay element; the reference point has no control on it.
REF = (0.40, 0.50)
checks = {"left stick": ((0.135, 0.78), REF),
          "right stick": ((0.700, 0.80), REF)}
ok = 0
for name, (c, bg) in checks.items():
    lc, lb = lum(img, *c), lum(img, *bg)
    seen = lc > lb + 20
    ok += seen
    print(f"{name:10s} centre={lc:6.1f} background={lb:6.1f} -> {'overlay' if seen else 'nothing'}")
print(f"overlay controls detected: {ok}/{len(checks)} ({w}x{h})")
sys.exit(0 if ok == len(checks) else 1)
