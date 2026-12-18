"""M1-XTP, the cassette-tape droid, for every M1-XTP theme.

Drawn from the master SVG (viewBox 0 0 190 160) in the M1-XTP brief, 4x supersampled.
Colours come from the theme: the body is the theme's text colour on a light
background, a near-background colour with a light outline on a dark one; the label
and eye whites are the light colour; the label stripe and antenna tip are always
the brand's cobalt.
The firmware draws the same droid with the same rules (apps/m1x_m1.c).

usage:
  m1droid.py --boot OUTDIR BG FG ACCENT          start-up frames (frames.raw v2 + 01..12.bmp)
  m1droid.py --icon PATH BG FG ACCENT [W H]      eyes open, for headers and panels
  m1droid.py --icon-dim PATH BG FG ACCENT [W H]  sleepy, tip grey (paused)
  m1droid.py --pixel-icon PATH BG FG ACCENT W H  hand-placed pixels, the header mini
  m1droid.py --dj OUTDIR BG FG ACCENT [VIEWS]    the Now Playing droid view (the dj_* pictures)
  m1droid.py --sheet PATH BG FG ACCENT           every pose on one sheet (for review)
"""
import os
import struct
import sys
import math

from PIL import Image, ImageDraw, ImageFont

SS = 4
FONT_BLACK = '/Volumes/Dev/M1-XTP/downloads/fonts/extracted/Inter-Black.ttf'
FONT_MONO = '/Volumes/Dev/M1-XTP/downloads/fonts/extracted/JetBrainsMono-Bold.ttf'
COBALT = (0x2F, 0x5B, 0xFF)   # the brand's cobalt (the brief's #2F5BFF)


def hexc(s):
    """'RRGGBB' -> (r, g, b), snapped to the iPod's 16-bit colours like the other theme images"""
    def snap(v, bits):
        q = v >> (8 - bits)
        return (q << (8 - bits)) | (q >> (2 * bits - 8))
    return snap(int(s[0:2], 16), 5), snap(int(s[2:4], 16), 6), snap(int(s[4:6], 16), 5)


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def dark(c):
    return (c[0] * 299 + c[1] * 587 + c[2] * 114) / 1000 < 128


def accent_of(a):
    """the stripe and antenna tip are always cobalt, whatever the theme's accent"""
    return COBALT


def palette(bg, fg, accent):
    """the droid's colours on this theme; apps/m1x_m1.c m1_palette() is the same"""
    acc = accent_of(accent)
    if dark(bg):
        body = mix(bg, fg, .08)
        light = fg
        outline = fg
    else:
        body = fg
        light = bg
        outline = None
    return dict(bg=bg, body=body, label=light, white=light, pupil=body,
                panel=mix(body, light, .12), track=mix(light, body, .12),
                stripe=acc, tip=acc, grey=mix(fg, bg, .5), outline=outline,
                sad_white=mix(light, body, .35), red=(0xE5, 0x48, 0x4D))


# ---------------------------------------------------------------- the droid
POSES = ('open', 'closed', 'sleepy', 'blink', 'happy', 'sad', 'look-left', 'look-right',
         'low-battery', 'charging', 'reels')


def droid(d, ox, oy, k, pal, eye_h=1.0, pupil_dx=0, pupil_dy=0, eye_k=1.0, closed=False,
          happy=False, white=None, tip=None, stripe=1.0, stripe_col=None, reel=None,
          feet=True, antenna=True, ant_deg=0):
    """the droid with its top-left viewBox corner at (ox, oy) px, k px per unit (all in
    supersampled px). stripe: 0..1 of the label stripe filled. reel: spoke angle (degrees)
    for reel eyes, None for plain eyes."""
    def P(x, y):
        return ox + x * k, oy + y * k

    def box(x, y, w, h):
        (a, b), (c, e) = P(x, y), P(x + w, y + h)
        return [a, b, c, e]

    def rr(x, y, w, h, r, fill):
        d.rounded_rectangle(box(x, y, w, h), r * k, fill=fill)

    def circ(cx, cy, r, fill, ry=None):
        (x, y) = P(cx, cy)
        ry = r if ry is None else ry
        d.ellipse([x - r * k, y - ry * k, x + r * k, y + ry * k], fill=fill)

    o = pal['outline']
    if antenna:   # ant_deg: the antenna swaying with the music, about its foot
        a = math.radians(ant_deg)
        ex, ey = 95 + 11 * math.sin(a), 18 - 11 * math.cos(a)
        (x0, y0), (x1, y1) = P(95, 20), P(ex, ey)
        if o:   # the stem outlined too, so it shows on a dark background
            d.line([x0, y0, x1, y1], fill=o, width=round(9 * k))
        d.line([x0, y0, x1, y1], fill=pal['body'], width=round(5 * k))
        circ(ex, ey, 2.5, pal['body'])
        circ(95 + 11 * math.sin(a), 18 - 11 * math.cos(a), 6, tip or pal['tip'])
    if o:
        ow = min(8, max(3, 2 * SS / k))   # about 2 screen px, in units
        rr(15 - ow, 18 - ow, 160 + 2 * ow, 104 + 2 * ow, 16 + ow, o)
        if feet:
            for fx in (56, 114):
                rr(fx - ow, 122 - 2, 20 + 2 * ow, 16 + 2 + ow, 4 + ow, o)
    rr(15, 18, 160, 104, 16, pal['body'])
    if feet:
        for fx in (56, 114):
            rr(fx, 118, 20, 20, 4, pal['body'])
    rr(31, 32, 128, 20, 4, pal['label'])
    rr(37, 38, 116, 8, 2, pal['track'])
    if stripe > 0:
        w = max(4, 116 * stripe)
        rr(37, 38, w, 8, 2, stripe_col or pal['stripe'])
    rr(40, 62, 110, 42, 21, pal['panel'])
    for ex in (66, 124):
        if closed:
            rr(ex - 16, 81, 32, 4, 2, pal['white'])
            continue
        if happy:
            (x, y) = P(ex, 89)
            r = 13 * k
            d.arc([x - r, y - r, x + r, y + r], 200, 340, fill=pal['white'], width=round(5 * k))
            for a in (200, 340):   # round ends
                ax, ay = x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
                q = 2.5 * k
                d.ellipse([ax - q, ay - q, ax + q, ay + q], fill=pal['white'])
            continue
        r = 16 * eye_k
        ry = max(r * eye_h, 1.2)
        circ(ex, 83, r, white or pal['white'], ry)
        pr = 6 * eye_k
        pry = min(pr, ry * .9)
        if ry > 2:
            circ(ex + pupil_dx, 83 + pupil_dy, pr, pal['pupil'], pry)
        if reel is not None and ry > 8:
            (cx, cy) = P(ex, 83)
            for i in range(3):
                a = math.radians(reel + 120 * i)
                x0, y0 = cx + 8 * k * math.cos(a), cy + 8 * k * math.sin(a)
                x1, y1 = cx + 13 * k * math.cos(a), cy + 13 * k * math.sin(a)
                d.line([x0, y0, x1, y1], fill=pal['pupil'], width=round(3 * k))


def pose_args(name, pal):
    return {
        'open': {},
        'closed': dict(closed=True, tip=pal['grey']),
        'sleepy': dict(eye_h=.45, pupil_dy=3),
        'blink': dict(eye_h=.10),
        'happy': dict(happy=True),
        'sad': dict(eye_k=.8, pupil_dy=3, white=pal['sad_white'], tip=pal['grey']),
        'look-left': dict(pupil_dx=-5),
        'look-right': dict(pupil_dx=5),
        'low-battery': dict(eye_h=.45, pupil_dy=3, stripe=.2, stripe_col=pal['red']),
        'charging': dict(stripe=.6),
        'reels': dict(reel=15),
    }[name]


def render(w, h, bg, draw_fn):
    im = Image.new('RGB', (w * SS, h * SS), bg)
    draw_fn(ImageDraw.Draw(im))
    return im.resize((w, h), Image.LANCZOS)


# content bounds in units: x 15..175 (11..179 with the outline), y 1..138
CX0, CX1, CY0, CY1 = 11, 179, 0, 142


def fit(w, h, margin=0):
    """k (px per unit) and the viewBox origin that centre the droid in w x h"""
    k = min((w - 2 * margin) / (CX1 - CX0), (h - 2 * margin) / (CY1 - CY0))
    ox = (w - (CX1 - CX0) * k) / 2 - CX0 * k
    oy = (h - (CY1 - CY0) * k) / 2 - CY0 * k
    return k, ox, oy


def icon(path, bg, fg, accent, w=18, h=24, dim=False):
    pal = palette(bg, fg, accent)
    k, ox, oy = fit(w, h)
    args = dict(eye_h=.45, pupil_dy=3, tip=pal['grey'], stripe=0) if dim else {}
    render(w, h, bg, lambda d: droid(d, ox * SS, oy * SS, k * SS, pal, **args)).save(path)


# the header mini, pixel by pixel: B body, L label, A accent, E eye, . background
PIXEL_M1 = [
    '.....A.....',
    '.....B.....',
    '.BBBBBBBBB.',
    'BBLLLLLLLBB',
    'BBLAAAAALBB',
    'BBBBBBBBBBB',
    'BBEEBBBEEBB',
    'BBEEBBBEEBB',
    '.BBBBBBBBB.',
    '..BB...BB..',
]


def pixel_icon(path, bg, fg, accent, w, h):
    pal = palette(bg, fg, accent)
    body = pal['body'] if not dark(bg) else mix(bg, fg, .45)   # no room for an outline
    cols = {'B': body, 'L': pal['label'], 'A': pal['stripe'], 'E': pal['white']}
    if dark(bg):
        cols['L'] = cols['E'] = fg
    out = Image.new('RGB', (w, h), bg)
    pw, ph = len(PIXEL_M1[0]), len(PIXEL_M1)
    ox, oy = (w - pw) // 2, (h - ph) // 2
    for y, row in enumerate(PIXEL_M1):
        for x, c in enumerate(row):
            if c != '.':
                out.putpixel((ox + x, oy + y), cols[c])
    out.save(path)


# ---------------------------------------------------------------- start-up
BOOT_W, BOOT_H = 150, 150
BOOT_K = 0.5                      # the droid ~95 x 80 px, as in the brief
WORD_PX, SUB_PX = 30, 10


def boot_layout():
    droid_h = (CY1 - CY0) * BOOT_K
    word_h, sub_h = 24, 12
    block = droid_h + 10 + word_h + 4 + sub_h
    top = (BOOT_H - block) / 2
    ox = (BOOT_W - 190 * BOOT_K) / 2
    oy = top - CY0 * BOOT_K
    return ox, oy, top + droid_h + 10, top + droid_h + 10 + word_h + 4


def boot_frame(pal, bg, fg, eye_h=1.0, closed=False, tip=None, stripe=1.0, word=0.0, rise=0.0):
    ox, oy, wy, sy = boot_layout()
    ox, oy = round(ox), round(oy)

    def draw(d):
        droid(d, ox * SS, oy * SS, BOOT_K * SS, pal, eye_h=eye_h, closed=closed, tip=tip, stripe=stripe)
        if word > 0:
            dy = rise * SS
            f = ImageFont.truetype(FONT_BLACK, WORD_PX * SS)
            track = -0.04 * WORD_PX * SS
            text = 'M1-XTP'
            width = sum(f.getlength(c) + track for c in text) - track
            x = (BOOT_W * SS - width) / 2
            col = mix(bg, fg, word)
            base = wy * SS + dy + f.getbbox('M', anchor='ls')[1] * -1   # one baseline for all
            for c in text:
                d.text((x, base), c, font=f, fill=col, anchor='ls')
                x += f.getlength(c) + track
            m = ImageFont.truetype(FONT_MONO, SUB_PX * SS)
            sub = 'by bonus track'
            grey = mix(bg, mix(fg, bg, .45), word)
            sw = m.getlength(sub)
            d.text(((BOOT_W * SS - sw) / 2, sy * SS + dy), sub, font=m, fill=grey, anchor='lt')
    return render(BOOT_W, BOOT_H, bg, draw)


def stripe_rect():
    """the label stripe in frame pixels: x, y, w, h (the firmware fills it as start-up goes)"""
    ox, oy, _, _ = boot_layout()
    ox, oy = round(ox), round(oy)
    x0, y0 = ox + 37 * BOOT_K, oy + 38 * BOOT_K
    return round(x0), round(y0), round(116 * BOOT_K), round(8 * BOOT_K)


def boot_frames(bg, fg, accent):
    """(frames, durations ms). Frame 1: eyes closed, empty stripe (the firmware fills
    it with the real start-up progress); frame 2: the same with the antenna tip off
    (two blinks while filling); then, the stripe full, the wake-up as in the brief."""
    pal = palette(bg, fg, accent)
    off = mix(pal['tip'], bg, .75)
    frames, ms = [], []

    def add(im, t):
        frames.append(im)
        ms.append(t)
    add(boot_frame(pal, bg, fg, closed=True, tip=pal['tip'], stripe=0), 0)
    add(boot_frame(pal, bg, fg, closed=True, tip=off, stripe=0), 0)
    # stripe 100%: eyes open 10% -> 110% -> 100% over 250 ms
    for h, t in ((.10, 60), (.55, 60), (1.10, 70), (1.0, 360)):
        add(boot_frame(pal, bg, fg, eye_h=h), t)
    # +550 ms: one blink, 150 ms
    for h, t in ((.45, 50), (.10, 50), (.45, 50)):
        add(boot_frame(pal, bg, fg, eye_h=h), t)
    # +700 ms: the wordmark fades in while rising 6 px, 400 ms ease-out
    steps = 5
    for i in range(1, steps + 1):
        u = i / steps
        e = 1 - (1 - u) ** 3
        add(boot_frame(pal, bg, fg, word=e, rise=6 * (1 - e)), 80)
    ms[-1] = 400   # then the menu (the firmware holds the last frame this long)
    return frames, ms


def write_raw2(path, frames, ms, stripe, colours):
    """'M1XTANI2', count, width, height, stripe x, y, w, h, stripe fill RGB565,
    tip-blink frame count (2), then count durations (ms), all uint16 LE; then the
    frames as RGB565 LE pixels. Older firmware doesn't know the magic and plays
    the stills (01..12.bmp) instead."""
    w, h = frames[0].size

    def c565(c):
        return ((c[0] >> 3) << 11) | ((c[1] >> 2) << 5) | (c[2] >> 3)
    with open(path, 'wb') as f:
        f.write(b'M1XTANI2' + struct.pack('<HHH', len(frames), w, h))
        f.write(struct.pack('<HHHHHH', *stripe, c565(colours['stripe']), 2))
        f.write(struct.pack('<%dH' % len(ms), *ms))
        for im in frames:
            px = im.convert('RGB').tobytes()
            f.write(b''.join(struct.pack('<H', ((px[i] >> 3) << 11) | ((px[i + 1] >> 2) << 5) | (px[i + 2] >> 3))
                             for i in range(0, len(px), 3)))


def boot(out, bg, fg, accent):
    os.makedirs(out, exist_ok=True)
    frames, ms = boot_frames(bg, fg, accent)
    pal = palette(bg, fg, accent)
    write_raw2(f'{out}/frames.raw', frames, ms, stripe_rect(), pal)
    # the 12 stills: older firmware plays these; 12.bmp is also the About logo
    stills = [boot_frame(pal, bg, fg, closed=True, stripe=s) for s in (0, .2, .4, .6, .8, 1)]
    stills += [frames[i] for i in (2, 4, 7, 9, 11)] + [frames[-1]]
    for i, im in enumerate(stills):
        im.save(f'{out}/{i + 1:02d}.bmp')


# ---------------------------------------------------------------- Now Playing droid view
DJ_W, DJ_HEAD_H, DJ_REC_H = 75, 41, 57
DJ_K = 0.44
DJ_SPLIT = 57                     # viewBox y where the head image ends (plain body)
LEVELS = [(.2, 0), (.4, -12), (.6, 12), (.8, -20), (1.0, 20)]   # stripe, antenna sway (degrees)
RATE = (33, 18)


def dj_piece(bg, pal, top, h, y0_units, **args):
    """the part of the droid from viewBox y0_units, h px tall"""
    k = DJ_K * SS
    ox = (DJ_W * SS - 190 * k) / 2

    def draw(d):
        droid(d, ox, -y0_units * k, k, pal, **args)
    return render(DJ_W, h, bg, draw)


def dj(out, bg, fg, accent, views=2):
    os.makedirs(out, exist_ok=True)
    pal = palette(bg, fg, accent)
    # the head image shows viewBox y DJ_SPLIT - (41 px / k) .. DJ_SPLIT
    y0 = DJ_SPLIT - DJ_HEAD_H / DJ_K
    heads = [dj_piece(bg, pal, 0, DJ_HEAD_H, y0, stripe=level, ant_deg=deg) for level, deg in LEVELS]
    strip(heads).save(f'{out}/dj_head.bmp')
    dj_piece(bg, pal, 0, DJ_HEAD_H, y0, stripe=0, tip=pal['grey']).save(f'{out}/dj_head_dim.bmp')
    recs = [dj_piece(bg, pal, 0, DJ_REC_H, DJ_SPLIT, reel=20 * i) for i in range(6)]
    strip(recs).save(f'{out}/dj_rec.bmp')
    dim = mix(bg, fg, .25)
    dots(bg, pal['stripe'], dim, views).save(f'{out}/dj_dots.bmp')
    rw, rh = RATE
    lit = Image.new('RGB', (rw, rh), bg)
    k, ox, oy = fit(rw, rh)
    lit = render(rw, rh, bg, lambda d: droid(d, ox * SS, oy * SS, k * SS, pal))
    dpal = dict(pal, body=mix(bg, fg, .3), label=mix(bg, fg, .12), white=mix(bg, fg, .12),
                panel=mix(bg, fg, .3), track=mix(bg, fg, .12), stripe=mix(bg, fg, .3),
                tip=mix(bg, fg, .3), pupil=mix(bg, fg, .3), outline=None)
    off = render(rw, rh, bg, lambda d: droid(d, ox * SS, oy * SS, k * SS, dpal))
    strip([lit, off]).save(f'{out}/dj_rate.bmp')


def strip(frames):
    w, h = frames[0].size
    out = Image.new('RGB', (w, h * len(frames)))
    for i, f in enumerate(frames):
        out.paste(f, (0, i * h))
    return out


def dots(bg, on, off, views):
    frames = []
    for lit in range(views):
        im = Image.new('RGB', ((views * 12 - 6) * SS, 6 * SS), bg)
        d = ImageDraw.Draw(im)
        for i in range(views):
            x = i * 12 * SS
            d.ellipse((x, 0, x + 6 * SS - 1, 6 * SS - 1), fill=on if i == lit else off)
        frames.append(im.resize((views * 12 - 6, 6), Image.LANCZOS))
    return strip(frames)


# ---------------------------------------------------------------- review sheet
def sheet(path, bg, fg, accent):
    pal = palette(bg, fg, accent)
    cw, ch, cols = 130, 130, 6
    names = list(POSES)
    rows = (len(names) + cols - 1) // cols
    im = Image.new('RGB', (cw * cols, ch * rows), bg)
    m = ImageFont.truetype(FONT_MONO, 11)
    for i, n in enumerate(names):
        k, ox, oy = fit(cw - 20, ch - 34)
        cell = render(cw - 20, ch - 34, bg, lambda d: droid(d, ox * SS, oy * SS, k * SS, pal, **pose_args(n, pal)))
        x, y = (i % cols) * cw, (i // cols) * ch
        im.paste(cell, (x + 10, y + 8))
        ImageDraw.Draw(im).text((x + cw / 2, y + ch - 16), n.upper(), font=m, fill=mix(fg, bg, .4), anchor='mm')
    im.save(path)


def main(argv):
    mode = argv[0]
    if mode == '--boot':
        boot(argv[1], *map(hexc, argv[2:5]))
    elif mode in ('--icon', '--icon-dim'):
        size = tuple(int(v) for v in argv[5:7]) if len(argv) > 6 else (18, 24)
        icon(argv[1], *map(hexc, argv[2:5]), *size, dim=mode == '--icon-dim')
    elif mode == '--pixel-icon':
        pixel_icon(argv[1], *map(hexc, argv[2:5]), int(argv[5]), int(argv[6]))
    elif mode == '--dj':
        dj(argv[1], *map(hexc, argv[2:5]), int(argv[5]) if len(argv) > 5 else 2)
    elif mode == '--sheet':
        sheet(argv[1], *map(hexc, argv[2:5]))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
