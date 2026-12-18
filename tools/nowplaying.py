"""Now Playing parts shared by every M1-XTP style (Classic, Modern, Cassette).

Header like the menus: play/pause state left; the tiny droid (eyes open while
playing, sleepy when paused) and "Now Playing" centred as a pair; shuffle and repeat
icons (only when on) and the battery right. Below: "3 of 12", title (bold,
scrolls when long), artist and album in grey, a high-contrast format chip, a
progress bar with a playhead dot, elapsed left / remaining right, and a grey
"Next: <song>" line at the bottom.

Image labels used here are lower case (p z s r u d e b o q t), so they never
clash with a style's own upper-case labels.
"""
import os
import subprocess

import fntwidth
from mkmodern import bmp, coverage, in_rrect, mix, MAGENTA

TOOLS = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(os.path.dirname(TOOLS), 'fonts')
VENV_PY = '/Volumes/Dev/M1-XTP/venv/bin/python'  # Pillow, for the droid


def text_width(font, text):
    return fntwidth.width(os.path.join(FONTS, font), text)


def font_height(font):
    return fntwidth.height(os.path.join(FONTS, font))


def _shape(path, w, h, inside, colour, bg):
    """anti-aliased shape on the known page colour"""
    bmp(path, w, h, lambda x, y: mix(bg, colour, coverage(inside, x, y)))


def _seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** .5


def _tri(ax, ay, bx, by, cx, cy):
    def f(px, py):
        d1 = (px - bx) * (ay - by) - (ax - bx) * (py - by)
        d2 = (px - cx) * (by - cy) - (bx - cx) * (py - cy)
        d3 = (px - ax) * (cy - ay) - (cx - ax) * (py - ay)
        neg = d1 < 0 or d2 < 0 or d3 < 0
        pos = d1 > 0 or d2 > 0 or d3 > 0
        return not (neg and pos)
    return f


BATT_W, BATT_H = 24, 10   # a little taller than the digits beside it


def batt_colour(accent, bg):
    """the battery's fill: green, or orange when the theme's accent is itself green or teal"""
    import colorsys
    h, l, sat = colorsys.rgb_to_hls(*(c / 255 for c in accent))
    dark = sum(bg) < 384
    if sat > .25 and 70 <= h * 360 <= 200:
        return (0xF5, 0x8A, 0x1F) if dark else (0xE0, 0x6C, 0x00)
    return (0x34, 0xC7, 0x59) if dark else (0x1E, 0x9E, 0x4A)


def battery_images(img, prefix, fg, bg, fill):
    """a plain block (no tip): 2 px outline with rounded corners, the fill inside it,
    and a lightning bolt drawn over it while the charger is in (halo in bg colour)"""
    def outline(x, y):
        if x in (0, BATT_W - 1) and y in (0, BATT_H - 1):
            return MAGENTA
        return fg if (x < 2 or x > BATT_W - 3 or y < 2 or y > BATT_H - 3) else MAGENTA
    bmp(f'{img}/{prefix}batt.bmp', BATT_W, BATT_H, outline)
    bmp(f'{img}/{prefix}battfill.bmp', BATT_W - 4, BATT_H - 4, lambda x, y: fill)
    poly = [(x, y * BATT_H / 12) for x, y in [(6.5, 0), (1, 6.8), (4.6, 6.8), (3.4, 12), (9, 4.9), (5.4, 4.9), (7.4, 0)]]

    def inside(px, py):
        c = False
        for i in range(len(poly)):
            (ax, ay), (bx, by) = poly[i], poly[i - 1]
            if (ay > py) != (by > py) and px < (bx - ax) * (py - ay) / (by - ay) + ax:
                c = not c
        return c

    def bolt(x, y):
        if inside(x + .5, y + .5):
            return fg
        if any(inside(x + .5 + dx, y + .5 + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            return bg
        return MAGENTA
    bmp(f'{img}/{prefix}bolt.bmp', 10, BATT_H, bolt)


def battery_lines(x, y, outline_id, bolt_id, fill_name):
    """skin lines: the block, its fill, and the bolt on top while charging"""
    return (f'%V({x},{y},{BATT_W},{BATT_H},-)\n'
            f'%xd({outline_id})%bl(2,2,{BATT_W - 4},{BATT_H - 4},{fill_name})%?bp<%xd({bolt_id})|>')


def scrub_images(img, bg, accent, track, bar_w):
    """Scrub: a thicker 8 px band in a 16 px strip, and a bigger knob"""
    def sband(px, py):
        return in_rrect(bar_w, 8, 4)(px, py - 4)
    _shape(f'{img}/np_strack.bmp', bar_w, 16, sband, track, bg)
    _shape(f'{img}/np_sfill.bmp', bar_w, 16, sband, accent, bg)
    _shape(f'{img}/np_sknob.bmp', 16, 16, lambda px, py: (px - 8) ** 2 + (py - 8) ** 2 <= 7.6 ** 2, accent, bg)


PIXEL_REPEAT = [
    '.........#....',
    '..........#...',
    '..##########..',
    '.#........#...',
    '.#.......#....',
    '.#..........#.',
    '.#..........#.',
    '....#.......#.',
    '...#........#.',
    '..##########..',
    '...#..........',
    '....#.........',
]
PIXEL_REPEAT_ONE = [
    '.........#....',
    '..........#...',
    '..##########..',
    '.#........#...',
    '.#.....#.#....',
    '.#....##....#.',
    '.#.....#....#.',
    '....#..#....#.',
    '...#........#.',
    '..##########..',
    '...#..........',
    '....#.........',
]
PIXEL_SHUFFLE = [
    '..........#...',
    '...........#..',
    '###......####.',
    '...#....#..#..',
    '....#..#..#...',
    '.....##.......',
    '.....##.......',
    '....#..#..#...',
    '...#....#..#..',
    '###......####.',
    '...........#..',
    '..........#...',
]


def _pixels(rows):
    """a hand-drawn bitmap as a shape: every sample inside a pixel agrees, so
    the coverage is 0 or 1 and nothing blurs"""
    h, w = len(rows), len(rows[0])
    return lambda px, py: rows[min(h - 1, int(py))][min(w - 1, int(px))] == '#'



def images(img, bg, fg, accent, track, bar_w, droid, batt=True):
    """every image the shared parts draw, in the style's image folder"""
    # play / pause state, 10x10, accent
    _shape(f'{img}/np_play.bmp', 10, 10, _tri(1.5, .5, 9.5, 5, 1.5, 9.5), accent, bg)
    _shape(f'{img}/np_pause.bmp', 10, 10,
           lambda x, y: .5 <= y <= 9.5 and (1.5 <= x <= 4 or 6 <= x <= 8.5), accent, bg)
    # shuffle, repeat and repeat one: hand-placed pixels (at 14 x 12 the
    # computed shapes blurred: the arrowhead became a blob and the "1" a stray
    # bar, which read as a leftover glitch beside the battery %)
    _shape(f'{img}/np_shuf.bmp', 14, 12, _pixels(PIXEL_SHUFFLE), fg, bg)
    _shape(f'{img}/np_rep.bmp', 14, 12, _pixels(PIXEL_REPEAT), fg, bg)
    _shape(f'{img}/np_rep1.bmp', 14, 12, _pixels(PIXEL_REPEAT_ONE), fg, bg)
    # progress: a 4 px band in a 10 px strip (room for the dot), and the dot
    def band(px, py):
        return in_rrect(bar_w, 4, 2)(px, py - 3)
    _shape(f'{img}/np_track.bmp', bar_w, 10, band, track, bg)
    _shape(f'{img}/np_fill.bmp', bar_w, 10, band, accent, bg)
    _shape(f'{img}/np_dot.bmp', 10, 10, lambda px, py: (px - 5) ** 2 + (py - 5) ** 2 <= 4.6 ** 2, accent, bg)
    scrub_images(img, bg, accent, track, bar_w)
    # droid, eyes open (playing) and sleepy (paused or stopped)
    hexs = ['%02X%02X%02X' % c for c in (bg, fg, accent)]
    w, h = droid
    for flag, name in (('--icon', 'np_droid'), ('--icon-dim', 'np_droid_dim')):
        subprocess.run([VENV_PY, f'{TOOLS}/m1droid.py', flag, f'{img}/{name}.bmp', *hexs, str(w), str(h)],
                       check=True)
    if batt:  # the battery block, its fill colour, the charging bolt
        battery_images(img, 'np_', fg, bg, batt_colour(accent, bg))


def loads(bar_w, batt=True):
    s = ('%xl(p,np_play.bmp,0,0)\n%xl(z,np_pause.bmp,0,0)\n%xl(s,np_shuf.bmp,0,0)\n'
         '%xl(r,np_rep.bmp,0,0)\n%xl(u,np_rep1.bmp,0,0)\n%xl(d,np_droid.bmp,0,0)\n'
         '%xl(e,np_droid_dim.bmp,0,0)\n%xl(t,np_track.bmp,0,0)\n%xl(o,np_dot.bmp,0,0)\n'
         '%xl(k,np_strack.bmp,0,0)\n%xl(g,np_sknob.bmp,0,0)\n')
    if batt:
        s += '%xl(b,np_batt.bmp,0,0)\n%xl(w,np_bolt.bmp,7,0)\n'
    return s


def header(font, slot, height, droid, fg, pct_slot, pct_font, battery=None, batt_x=287, rule=None):
    """battery: skin lines for the style's own battery (at batt_x), or None for the
    shared one; the battery % is drawn just left of it in font slot pct_slot"""
    dw, dh = droid
    tw = text_width(font, 'Now Playing')
    fh = font_height(font)
    pct_h = font_height(pct_font)
    pw = text_width(pct_font, '100%') + 2
    px = batt_x - 3 - pw
    gap = 6
    x0 = (320 - (dw + gap + tw)) // 2
    mid = (height - (2 if rule else 0)) // 2
    if battery is None:
        battery = battery_lines(286, mid - 5, 'b', 'w', 'np_battfill.bmp')
    s = f'''#
# Header like the menus: play state, droid + "Now Playing" centred, shuffle/repeat, battery
'''
    if rule:
        s += f'%V(0,{height - 2},320,2,-)\n%xd({rule})\n'
    s += f'''%V(12,{mid - 5},10,10,-)
%?mp<|%xd(p)|%xd(z)>
%V(27,{mid - pct_h // 2},44,{pct_h},{pct_slot})%Vf({fg})
%al%?St(m1x_np_clock)<%?cf<%cH|%cl>:%cM|>
%V({x0},{mid - dh // 2},{dw},{dh},-)
%?mp<%xd(e)|%xd(d)|%xd(e)>
%V({x0 + dw + gap},{mid - fh // 2},{tw + 4},{fh},{slot})%Vf({fg})
%alNow Playing
# shuffle and repeat, only when on: repeat before the battery %, shuffle before it
%?mm<%Vd(sa)|%Vd(ra)|%Vd(ra)|%Vd(ra)|%Vd(ra)>
%Vl(sa,{px - 16},{mid - 6},14,12,-)
%?ps<%xd(s)|>
%Vl(ra,{px - 16},{mid - 6},14,12,-)
%?mm<|%xd(r)|%xd(u)|%xd(r)|%xd(r)>
%Vl(ra,{px - 34},{mid - 6},14,12,-)
%?ps<%xd(s)|>
# battery %, then the battery
%V({px},{mid - pct_h // 2},{pw},{pct_h},{pct_slot})%Vf({fg})
%ar%?St(m1x_batt_pct)<%bl%%|>
{battery}
'''
    return s


def info(x, y, w, fonts, slots, fg, muted, chip):
    """'3 of 12', title, artist, album, format chip. fonts/slots: count, title, artist, chip.
    chip: (draw(x, y) -> skin lines, height); returns (skin, height)"""
    fc, ft, fa, fch = fonts
    sc, st, sa, sch = slots
    hc, ht, ha = font_height(fc), font_height(ft), font_height(fa)
    lines = []
    yy = y
    lines.append(f'%V({x},{yy},{w},{hc},{sc})%Vf({muted})\n%al%pp of %pe')
    yy += hc + 2
    lines.append(f'%V({x},{yy},{w},{ht},{st})%Vf({fg})\n%s%al%?it<%it|%fn>')
    yy += ht + 1
    lines.append(f'%V({x},{yy},{w},{ha},{sa})%Vf({muted})\n%s%al%?ia<%ia|%?iA<%iA>>')
    yy += ha
    lines.append(f'%V({x},{yy},{w},{ha},{sa})%Vf({muted})\n%s%al%?id<%id>')
    yy += ha + 6
    draw, chh = chip
    lines.append(draw(x, yy))
    yy += chh
    return '#\n# "3 of 12", title (scrolls when long), artist and album in grey, format chip\n' + \
        '\n'.join(lines) + '\n', yy - y


def info_height(fonts, chip_h):
    fc, ft, fa, _ = fonts
    return font_height(fc) + 2 + font_height(ft) + 1 + 2 * font_height(fa) + 6 + chip_h


def footer(bar_x, bar_y, bar_w, times_font, times_slot, fg, next_font, next_slot, muted, volume):
    """progress bar with a playhead dot, times under it, then 'Next:'.
    volume: the style's volume-bar viewport lines (label v), shown while the wheel turns"""
    th = font_height(times_font)
    nh = font_height(next_font)
    ty = bar_y + 12
    ny = ty + th + 4
    return f'''#
# Progress with a playhead dot, elapsed left and remaining right under it;
# the volume bar instead while the wheel changes the volume
{control('%?mv(1.5)<%Vd(v)|%?rm<%Vd(q)|%Vd(sc)|%Vd(rt)|%Vd(q)>>')}%Vl(q,{bar_x},{bar_y},{bar_w},10,-)
%pb(0,0,{bar_w},10,np_fill.bmp,backdrop,t,slider,o)
%Vl(q,{bar_x},{ty},{bar_w},{th},{times_slot})%Vf({fg})
%al%pc%ar-%pr
{volume}
#
# Next song, in grey
%V({bar_x},{ny},{bar_w},{nh},{next_slot})%Vf({muted})
%s%al%?Fn<Next: %?It<%It|%Fn>%?Ia< · %Ia>|>
''', ny + nh


# ---------------------------------------------------------------- Droid view
# The centre button cycles the Now Playing views (setting m1x_np_view: 1 art,
# 2 Droid, as %?St counts them). The label stripe follows the music level and
# the antenna sways (%pL picks one of 5 frames, refreshed 10 times a second by
# the firmware, which pushes only viewports labelled "dj..." to the screen); the
# reel eyes turn while playing (%rz picks their frame); paused, it is sleepy.
VIEWS = 2
DJ_W, DJ_HEAD_H, DJ_REC_H = 75, 41, 57
DJ_H = DJ_HEAD_H + DJ_REC_H


EYES_ON_NEUTRAL = '3F7FE0'   # the original iPod blue


def eyes(accent):
    """a visible accent: the theme's, unless it's white, silver, grey or black,
    when it's the original iPod blue (the droid's stripe is cobalt either way).
    accent: 'RRGGBB' or (r, g, b); returns the same kind."""
    rgb = accent if isinstance(accent, tuple) else tuple(int(accent[i:i + 2], 16) for i in (0, 2, 4))
    if max(rgb) - min(rgb) >= 40:
        return accent
    blue = tuple(int(EYES_ON_NEUTRAL[i:i + 2], 16) for i in (0, 2, 4))
    return blue if isinstance(accent, tuple) else EYES_ON_NEUTRAL


def droid_images(img, bg, fg, accent, bar=None):
    """bg, fg, accent: (r, g, b). bar: (width, track colour) for a style that has
    no progress bar of its own in the droid view (Cassette)"""
    hexs = ['%02X%02X%02X' % c for c in (bg, fg, eyes(accent))]
    subprocess.run([VENV_PY, '-I', f'{TOOLS}/m1droid.py', '--dj', img, *hexs, str(VIEWS)], check=True)
    if bar:
        w, track = bar
        band = lambda px, py: in_rrect(w, 4, 2)(px, py - 3)
        _shape(f'{img}/dj_track.bmp', w, 10, band, track, bg)
        _shape(f'{img}/dj_fill.bmp', w, 10, band, accent, bg)


def droid_loads(bar=False):
    s = ('%xl(J,dj_head.bmp,0,0,5)\n%xl(K,dj_head_dim.bmp,0,0)\n%xl(f,dj_rate.bmp,0,0,2)\n'
         f'%xl(W,dj_rec.bmp,0,0,6)\n%xl(Q,dj_dots.bmp,0,0,{VIEWS})\n')
    if bar:
        s += '%xl(y,dj_track.bmp,0,0)\n'
    return s


def control(line):
    """a line that shows/hides viewports (%Vd), in its own 1 x 1 viewport that is
    always visible: a skin line belongs to the viewport above it, and a hidden
    viewport's lines are never read"""
    return f'%V(0,239,1,1,-)\n{line}\n'


def view_select(art, modes_show_droid=False):
    """art: what shows the album-art view (%Vd lines); the droid view's are fixed.
    Lyrics (%rm 4) take the place of both; modes_show_droid: Scrub and Rating show
    the droid view whichever view was on (Cassette, whose deck has no room)"""
    look = f'%?St(m1x_np_view)<{art}|%Vd(dj)%Vd(dr)%Vd(dt)>'
    mode = '%Vd(dj)%Vd(dr)%Vd(dt)' if modes_show_droid else look
    return f'''#
# Centre button: album art view or the droid view (then Scrub, Rating);
# holding it shows the lyrics instead
{control(f'%?rm<{look}|{mode}|{mode}|%Vd(ly)>')}'''


RATE_W, RATE_H, RATE_GAP = 33, 18, 7


def modes(bar_x, bar_y, bar_w, times_font, times_slot, fg, accent, muted, top, bottom,
          lyric_font, lyric_slot, times=True, rate_y=None):
    """Scrub (sc): a thicker bar and bigger knob where the progress bar was, times
    in the accent colour. Rating (rt): five droid heads, lit up to the rating.
    Lyrics (ly): the lyric lines between top and bottom, centred.
    times: False when the style shows its own times under the bar (Cassette)"""
    th = font_height(times_font)
    ty = bar_y + 12
    s = f'''#
# Scrub: the wheel moves through the song
%Vl(sc,{bar_x},{bar_y - 3},{bar_w},16,-)
%pb(0,0,{bar_w},16,np_sfill.bmp,backdrop,k,slider,g)
'''
    if times:
        s += f'%Vl(sc,{bar_x},{ty + 2},{bar_w},{th},{times_slot})%Vf({accent})\n%al%pc%ar-%pr\n'
    rw = 5 * RATE_W + 4 * RATE_GAP
    rx = (320 - rw) // 2
    s += '#\n# Rating: one droid per point (Rockbox rates 0..10, two to a droid)\n'
    for k in range(1, 6):
        opts = '|'.join('%xd(f,1)' if r >= 2 * k - 1 else '%xd(f,2)' for r in range(11))
        s += f'%Vl(rt,{rx + (k - 1) * (RATE_W + RATE_GAP)},{bar_y - 9 if rate_y is None else rate_y},{RATE_W},{RATE_H},-)\n%?rr<{opts}>\n'
    lh = font_height(lyric_font) + 3
    n = max(1, (bottom - top) // lh)
    y0 = top + ((bottom - top) - n * lh) // 2
    s += f'#\n# Lyrics: the wheel scrolls them (a blank viewport first clears the whole area)\n%Vl(ly,0,{top},320,{bottom - top},-)\n'
    for i in range(n):
        # timed lyrics: the line being sung now is lit in the accent colour
        s += f'%Vl(ly,16,{y0 + i * lh},288,{lh - 3},{lyric_slot})%Vf({fg})\n%?rk({i})<%Vf({accent})|%Vf({fg})>%ac%ry({i})\n'
    return s


def droid_view(top, bottom, fonts, slots, fg, muted, sub_gap=1):
    """the droid, then title and "artist · album", centred between top and bottom.
    fonts/slots: title, subtitle. Returns skin lines"""
    ft, fs = fonts
    st, ss = slots
    ht, hs = font_height(ft), font_height(fs)
    total = DJ_H + 4 + ht + sub_gap + hs
    y = top + max(0, (bottom - top - total) // 2)
    x = (320 - DJ_W) // 2
    ty = y + DJ_H + 4
    return f'''#
# Droid: head by music level (lit) or still (dim, paused), reel eyes turning while playing
%Vl(dj,{x},{y},{DJ_W},{DJ_HEAD_H},-)
%?mp<%xd(K)|%xd(J,%pL)|%xd(K)>
%Vl(dr,{x},{y + DJ_HEAD_H},{DJ_W},{DJ_REC_H},-)
%xd(W,%rz)
%Vl(dt,16,{ty},288,{ht},{st})%Vf({fg})
%s%ac%?it<%it|%fn>
%Vl(dt,16,{ty + ht + sub_gap},288,{hs},{ss})%Vf({muted})
%s%ac%?ia<%ia|%?iA<%iA>>%?id< · %id>
'''


def dots(cy, label=None):
    """the view dots, centred, vertical centre cy; label: shown only with that viewport label"""
    w = VIEWS * 12 - 6
    opts = '|'.join(f'%xd(Q,{k})' for k in range(1, VIEWS + 1))
    vp = f'%Vl({label},' if label else '%V('
    return f'''#
# View dots: which Now Playing view this is
{vp}{(320 - w) // 2},{cy - 3},{w},6,-)
%?St(m1x_np_view)<{opts}>
'''


def art_only(info):
    """the info block's viewports, labelled i so the view switch can hide them"""
    return info.replace('%V(', '%Vl(i,')
