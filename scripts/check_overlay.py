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


# The Android window uses the full display (PS2X-PORT fullscreen patch), so the
# overlay's screen fractions map directly onto the screenshot.
def lum(img, fx, fy):
    w, h, bpp, rows = img
    x, y = int(fx * w), int(fy * h)
    r, g, b = rows[y][x * bpp:x * bpp + 3]
    return (r + g + b) / 3


def ascii_map(img):
    w, h, bpp, rows = img
    shades = " .:-=+*#%@"
    for gy in range(20):
        row = ""
        for gx in range(64):
            r, g, b = rows[int((gy + 0.5) * h / 20)][int((gx + 0.5) * w / 64) * bpp:][:3]
            row += shades[min(9, (r + g + b) // 3 * 10 // 256)]
        print("|" + row + "|")


# Two screenshots: right after start (overlay fully visible) and after >6 s idle
# (overlay faded to 25 %). Only overlay pixels change between them; the guest
# frame is static. Stick knobs are the brightest overlay element.
fresh, faded = read_png(sys.argv[1]), read_png(sys.argv[2])
ascii_map(fresh)
w, h = fresh[0], fresh[1]
if w < h:
    print(f"screenshot is portrait ({w}x{h}); overlay layout is landscape")
    sys.exit(1)
points = {"left stick": (0.135, 0.78), "right stick": (0.700, 0.80), "reference (no control)": (0.40, 0.45)}
ok = True
for name, (fx, fy) in points.items():
    a, b = lum(fresh, fx, fy), lum(faded, fx, fy)
    changed = abs(a - b) > 15
    expect = not name.startswith("reference")
    ok &= changed == expect
    print(f"{name:24s} fresh={a:6.1f} faded={b:6.1f} -> {'changed' if changed else 'same'}"
          f" ({'ok' if changed == expect else 'UNEXPECTED'})")
print("overlay check:", "PASS" if ok else "FAIL", f"({w}x{h})")
sys.exit(0 if ok else 1)
