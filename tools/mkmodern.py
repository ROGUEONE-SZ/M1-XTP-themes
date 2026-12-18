"""M1-XTP "Modern" style generator: images, skins and theme .cfg for one colour.

Usage: mkmodern.py <themes-root> <slug> <accent> <bg> <fg> <muted> <tile> <track> <sel_fg>
  e.g. mkmodern.py .. orange-white FF6A13 F7F7F7 151515 6E6E73 E9E9EB E3E3E3 151515
Writes <root>/modern-<slug>/{themes/m1x-modern-<slug>.cfg, wps/m1x-modern-<slug>.{sbs,wps}, wps/m1x-modern-<slug>/*.bmp}
Layout follows "Theme 11 - Modern" on the design canvas, scaled to 320x240.
"""
import os, struct, sys

MAGENTA = (255, 0, 255)  # transparent in Rockbox bitmaps


def bmp(path, w, h, px):  # px(x, y) -> (r, g, b), y=0 at top
    row = (w * 3 + 3) & ~3
    data = bytearray()
    for y in range(h - 1, -1, -1):
        line = bytearray()
        for x in range(w):
            r, g, b = px(x, y)
            line += bytes((b, g, r))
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
mix = lambda a, b, t: tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


def coverage(fn, x, y, n=4):
    """fraction of pixel (x, y) inside shape fn(px, py), supersampled n x n"""
    hit = sum(fn(x + (i + .5) / n, y + (j + .5) / n) for i in range(n) for j in range(n))
    return hit / (n * n)


def in_rrect(w, h, r):
    def f(px, py):
        cx = min(max(px, r), w - r)
        cy = min(max(py, r), h - r)
        return (px - cx) ** 2 + (py - cy) ** 2 <= r * r
    return f


def rrect(path, w, h, r, fill, outside):
    """rounded rectangle, edges blended into the known colour behind it"""
    shape = in_rrect(w, h, r)
    bmp(path, w, h, lambda x, y: mix(outside, fill, coverage(shape, x, y)))


def reel_icon(path, size, r, tile, ink, outside):
    """icon tile: rounded square with a cassette spool, for M1-XTP: a solid disc
    with a hub hole and three teeth pointing into it, like the droid's eyes"""
    import math
    c = size / 2
    sq = in_rrect(size, size, 6)
    teeth = [math.radians(a) for a in (90, 210, 330)]
    def spool(px, py):
        dx, dy = px - c, py - c
        d = (dx * dx + dy * dy) ** .5
        if d > r:
            return False
        if d > 3.4:
            return True
        if d < 1.5:          # the hole's centre stays open
            return False
        for a in teeth:      # three teeth from the rim of the hole inwards
            ux, uy = math.cos(a), -math.sin(a)
            if dx * ux + dy * uy > 0 and abs(dx * uy - dy * ux) <= 0.75:
                return True
        return False
    def px(x, y):
        base = mix(outside, tile, coverage(sq, x, y))
        return mix(base, ink, coverage(spool, x, y))
    bmp(path, size, size, px)


def main(argv=None):
    argv = argv or sys.argv[1:]
    root, slug = argv[0], argv[1]
    accent, bg, fg, muted, tile, track, sel_fg = map(hexc, argv[2:9])
    A, BG, FG, MU, TI, SF = (s.upper() for s in (argv[2], argv[3], argv[4],
                                                 argv[5], argv[6], argv[8]))
    name = f'm1x-modern-{slug}'
    base = os.path.join(root, f'modern-{slug}')
    img = os.path.join(base, 'wps', name)
    os.makedirs(img, exist_ok=True)
    os.makedirs(os.path.join(base, 'themes'), exist_ok=True)

    # list rows: pill 304x32, icon tiles 22x22
    rrect(f'{img}/pill.bmp', 304, 32, 10, accent, bg)
    icon = reel_icon   # the menu rows' icon: a tape spool
    icon(f'{img}/tile.bmp', 22, 7, tile, fg, bg)
    icon(f'{img}/tile_sel.bmp', 22, 7, fg if sel_fg != fg else (21, 21, 21), accent, accent)
    # status row battery 22x11: outline in fg, interior transparent for the %bl fill
    import nowplaying as _np
    _np.battery_images(img, '', fg, bg, _np.batt_colour(accent, bg))
    # Now Playing: art 136x136 with rounded corners (mask), no-art tile, chip, bars
    art = in_rrect(136, 136, 11)
    bmp(f'{img}/artmask.bmp', 136, 136, lambda x, y: MAGENTA if art(x + .5, y + .5) else bg)
    dark = (28, 28, 30) if sum(bg) > 384 else mix(bg, fg, .12)
    body_out, body_in = in_rrect(84, 56, 8), in_rrect(78, 50, 5)
    def cassette(px, py):                # outline, label stripe, two reels, in the accent
        bx, by = px - 26, py - 40
        if body_out(bx, by) and not body_in(bx - 3, by - 3):
            return True
        if 50 <= py <= 54 and 36 <= px <= 100:
            return True
        for rx in (52, 84):
            d = ((px - rx) ** 2 + (py - 76) ** 2) ** .5
            if 7 <= d <= 9.5 or d <= 3:
                return True
        return False
    def noart(x, y):
        c = mix(bg, dark, coverage(art, x, y))
        return mix(c, accent, coverage(cassette, x, y))
    bmp(f'{img}/noart.bmp', 136, 136, noart)
    chip = in_rrect(84, 13, 6.5)
    bmp(f'{img}/chip.bmp', 84, 13, lambda x, y: MAGENTA if chip(x + .5, y + .5) else bg)
    rrect(f'{img}/pbtrack.bmp', 138, 5, 2.5, track, bg)
    rrect(f'{img}/pbfill.bmp', 138, 5, 2.5, accent, bg)
    rrect(f'{img}/vtrack.bmp', 102, 5, 2.5, track, bg)
    rrect(f'{img}/vfill.bmp', 102, 5, 2.5, accent, bg)
    def speaker(waves):
        def px(x, y):
            if 2 <= x <= 4 and 4 <= y <= 7: return fg
            if 5 <= x <= 8 and abs(y - 5.5) <= (x - 3) + 0.5: return fg
            if waves and x in (10, 11) and 3 <= y <= 8 and not (x == 11 and y in (3, 8)): return fg
            if waves and x in (13, 14) and 1 <= y <= 10 and not (x == 14 and y in (1, 10)): return fg
            return MAGENTA
        return px
    bmp(f'{img}/spk_lo.bmp', 16, 12, speaker(False))
    bmp(f'{img}/spk_hi.bmp', 16, 12, speaker(True))

    open(f'{base}/wps/{name}.sbs', 'w').write(f'''# M1-XTP Modern ({slug}) - menus: status row, large title, pill rows
%Fl(2,12-Inter-ExtraBold.fnt)
%Fl(3,26-Inter-ExtraBold.fnt)
%Fl(4,16-Inter-SemiBold.fnt)
%xl(B,batt.bmp,0,0)
%xl(Z,bolt.bmp,7,0)
%xl(Y,droid.bmp,0,0)
%xl(y,droid_small.bmp,0,0)
%xl(P,pill.bmp,0,0)
%xl(t,tile.bmp,10,5)
%xl(s,tile_sel.bmp,10,5)
%Lb(row,320,34)
%Vi(-,0,58,320,182,4)
#
# Status row: time left, battery right
%V(14,5,80,13,2)%Vf({FG})
%al%?cf<%cH|%cl>:%cM
%V(244,5,38,13,2)%Vf({FG})
%ar%?St(m1x_batt_pct)<%bl%%|>
%V(284,6,24,10,-)
%xd(B)%bl(2,2,20,6,battfill.bmp)%?bp<%xd(Z)|>
#
# Large title: the droid + "M1-XTP" on the main menu, else the menu's name
%?if(%Lt,=,M1-XTP)<%Vd(r)|%Vd(t)>
%Vl(r,13,21,20,27,-)
%xd(Y)
%Vl(r,40,22,267,36,3)
%alM1-XTP
%Vl(t,13,18,294,36,3)
%s%al%Lt
%Vl(t,235,4,11,13,-)
%xd(y)
#
# One list row = pill + icon tile, then the label. The label line is
# filled with the pill colour when selected (one-colour gradient), else the page.
%Vl(row,8,1,304,32,-)
%?Lc<%xd(P)%xd(s)|%xd(t)>
%Vl(row,48,8,252,17,4)%Vf({FG})%Vb({BG})%Vg({A},{A},{SF})
%?Lc<%Vs(gradient)|%Vs(clear)>%s%LT
%Vl(row,280,7,24,19,4)%Vf({A})%Vb({BG})%Vg({A},{A},{SF})
%?Lc<%Vs(gradient)|%Vs(clear)>%ar%?LK<\u2713|>
''')

    # Now Playing (shared header, info block, bar with dot and Next line: nowplaying.py)
    import nowplaying as np
    W, art, bar_y = 288, 136, 186
    rrect(f'{img}/vtrack.bmp', W - 36, 5, 2.5, track, bg)
    rrect(f'{img}/vfill.bmp', W - 36, 5, 2.5, accent, bg)
    np.images(img, bg, fg, accent, track, W, (14, 19))
    np.droid_images(img, bg, fg, accent)
    fonts = ('11-Inter-SemiBold.fnt', '17-Inter-ExtraBold.fnt', '13-Inter-Medium.fnt', '10-JetBrainsMono-Bold.fnt')
    chip = (lambda x, y: f'%V({x},{y},84,13,6)%Vb({A})%Vf({SF})\n%ac%fc %?fd<%fd/|>%fk\n%xd(C)', 13)
    ay = 30 + (bar_y - 30 - art) // 2
    ih = np.info_height(fonts, 13)
    info, _ = np.info(166, ay + (art - ih) // 2, 138, fonts, (2, 4, 5, 6), FG, MU, chip)
    volume = (f'%Vl(v,16,{bar_y - 1},{W},12,-)\n%xd(L)%xd(H)\n'
              f'%pv(18,4,{W - 36},5,vfill.bmp,backdrop,V)')
    foot, _ = np.footer(16, bar_y, W, '12-Inter-ExtraBold.fnt', 7, FG, '13-Inter-Medium.fnt', 5, MU, volume)
    head = np.header('15-Inter-SemiBold.fnt', 3, 30, (14, 19), FG, 7, '12-Inter-ExtraBold.fnt')
    droid = np.droid_view(30, bar_y - 4, ('17-Inter-ExtraBold.fnt', '13-Inter-Medium.fnt'), (4, 5), FG, MU)
    dots = np.dots(bar_y + 12 + np.font_height('12-Inter-ExtraBold.fnt') // 2)
    open(f'{base}/wps/{name}.wps', 'w').write(f'''# M1-XTP Modern ({slug}) - Now Playing
%wd
%Fl(2,11-Inter-SemiBold.fnt)
%Fl(3,15-Inter-SemiBold.fnt)
%Fl(4,17-Inter-ExtraBold.fnt)
%Fl(5,13-Inter-Medium.fnt)
%Fl(6,10-JetBrainsMono-Bold.fnt)
%Fl(7,12-Inter-ExtraBold.fnt)
%xl(N,noart.bmp,0,0)
%xl(M,artmask.bmp,0,0)
%xl(C,chip.bmp,0,0)
%xl(V,vtrack.bmp,0,0)
%xl(L,spk_lo.bmp,0,0)
%xl(H,spk_hi.bmp,{W - 16},0)
{np.loads(W)}{np.droid_loads()}{head}{np.view_select('%?C<%Vd(a)|%Vd(n)>%Vd(i)')}#
# Large rounded art (the mask rounds any art)
%Cl(0,0,{art},{art},c,c)
%Vl(a,16,{ay},{art},{art},-)
%Cd%xd(M)
%Vl(n,16,{ay},{art},{art},-)
%xd(N)
{np.art_only(info)}{droid}{foot}{dots}{np.modes(16, bar_y, W, '12-Inter-ExtraBold.fnt', 7, FG, A, MU, 34, bar_y - 6, '13-Inter-Medium.fnt', 5)}''')

    open(f'{base}/themes/{name}.cfg', 'w').write(f'''# M1-XTP Modern ({slug})
font: /.rockbox/fonts/16-Inter-SemiBold.fnt
foreground color: {FG}
background color: {BG}
line selector start color: {A}
line selector text color: {SF}
line selector end color: {A}
selector type: bar (color)
filetype colours: -
backdrop: -
iconset: -
viewers iconset: -
show icons: off
scrollbar: off
list padding: 0
statusbar: top
fms: -
wrs: -
ui viewport: -
sbs: /.rockbox/wps/{name}.sbs
wps: /.rockbox/wps/{name}.wps
''')
    print(base)


if __name__ == '__main__':
    main()
