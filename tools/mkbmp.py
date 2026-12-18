"""Write the small 24-bit BMP images M1-XTP skins use. Usage: mkbmp.py <outdir> <accent> <bg> <track> <battfill> <fg>"""
import struct, sys
def bmp(path, w, h, px):  # px(x, y) -> (r, g, b), y=0 at top
    row = (w * 3 + 3) & ~3
    data = bytearray()
    for y in range(h - 1, -1, -1):
        line = bytearray()
        for x in range(w):
            r, g, b = px(x, y); line += bytes((b, g, r))
        data += line + b'\0' * (row - len(line))
    hdr = struct.pack('<2sIHHI', b'BM', 54 + len(data), 0, 0, 54)
    dib = struct.pack('<IiiHHIIiiII', 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    open(path, 'wb').write(hdr + dib + data)
def _snap(v, bits):
    q = v >> (8 - bits)
    return (q << (8 - bits)) | (q >> (2 * bits - 8))
# snapped to the screen's 16-bit colour with the top bits repeated, so the
# image loader (rounds) and flat fills (truncate) land on the same colour
hexc = lambda s: (_snap(int(s[0:2], 16), 5), _snap(int(s[2:4], 16), 6), _snap(int(s[4:6], 16), 5))
out, accent, bg, track, battfill, fg = sys.argv[1], *map(hexc, sys.argv[2:7])
# play triangle 10x10, pointing right
bmp(f'{out}/play.bmp', 10, 10, lambda x, y: accent if x < (5 - abs(y - 4.5)) * 2 else bg)
# battery outline 26x12: body 0..22 with 2px stroke, nub 23..25 rows 4..7
MAGENTA = (255, 0, 255)  # Rockbox treats this as transparent
def batt(x, y):  # interior transparent so the %bl fill bar shows through
    if x <= 22: return fg if (x < 2 or x > 20 or y < 2 or y > 9) else MAGENTA
    return fg if (x >= 23 and 4 <= y <= 7) else MAGENTA
bmp(f'{out}/batt.bmp', 26, 12, batt)
bmp(f'{out}/rule.bmp', 320, 2, lambda x, y: accent)
bmp(f'{out}/battfill.bmp', 17, 6, lambda x, y: battfill)
bmp(f'{out}/pbfill.bmp', 294, 6, lambda x, y: accent)
bmp(f'{out}/pbtrack.bmp', 294, 6, lambda x, y: track)
# no-art tile: accent square with a white cassette (label stripe, two reels)
def noart(x, y):
    cx, cy = x + .5, y + .5
    def rr(x0, y0, x1, y1, r):          # inside a rounded rectangle
        px, py = min(max(cx, x0 + r), x1 - r), min(max(cy, y0 + r), y1 - r)
        return (cx - px) ** 2 + (cy - py) ** 2 <= r * r
    if not rr(17, 29, 89, 77, 6):
        return accent
    if 35 <= cy <= 40 and 25 <= cx <= 81:
        return accent                    # the label's stripe
    for rx in (38, 68):
        d2 = (cx - rx) ** 2 + (cy - 60) ** 2
        if 6.5 ** 2 <= d2 <= 9.5 ** 2 or d2 <= 2.5 ** 2:
            return accent                # a reel: rim and hub
    return bg
bmp(f'{out}/noart.bmp', 106, 106, noart)
# Blank 12x12 iconset (32 icons, transparent): indents list text 12 px like the design.
bmp(f'{out}/m1x-indent.12x12.bmp', 12, 12 * 32, lambda x, y: MAGENTA)
# Volume bar (Now Playing, shown while the wheel changes volume)
def speaker(waves):
    # 16x12 speaker in the text colour on transparent: box + cone, plus sound waves
    def px(x, y):
        if 2 <= x <= 4 and 4 <= y <= 7: return fg                 # box
        if 5 <= x <= 8 and abs(y - 5.5) <= (x - 3) + 0.5: return fg  # cone
        if waves >= 1 and x in (10, 11) and 3 <= y <= 8 and not (x == 11 and y in (3, 8)): return fg
        if waves >= 2 and x in (13, 14) and 1 <= y <= 10 and not (x == 14 and y in (1, 10)): return fg
        return MAGENTA
    return px
bmp(f'{out}/spk_lo.bmp', 16, 12, speaker(0))
bmp(f'{out}/spk_hi.bmp', 16, 12, speaker(2))
bmp(f'{out}/vfill.bmp', 254, 6, lambda x, y: accent)
bmp(f'{out}/vtrack.bmp', 254, 6, lambda x, y: track)
