"""Build every M1-XTP theme (STYLE x COLOUR) into one ready-to-copy .rockbox tree.

Usage: python3 -I mkthemes.py [out-dir]      (default: <themes>/out)
Writes <out>/.rockbox/{themes,wps,fonts,icons}. Copy that over the iPod's /.rockbox.
Styles: Classic (theme 1 layout) and Modern ("Theme 11") in the nine plan colours,
Cassette ("Theme 10") in seven tape colours. Theme files get friendly names
("Classic - Orange on White.cfg") because Settings > Themes lists them by file name.
"""
import os, shutil, subprocess, sys, tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import mkmodern  # noqa: E402
import nowplaying as np  # noqa: E402
from mkmodern import bmp, hexc, mix, coverage, in_rrect, rrect, MAGENTA  # noqa: E402

# The background each theme sits on: white, black, or silver (the iPod's metal).
#   bg, fg (text), muted, track (bar backgrounds), battery green; Modern's own bg, muted, tile, track
BASES = {
    'white':  dict(bg='FFFFFF', fg='151515', muted='5E5E5E', track='E6E2DC', batt='0F7A3E',
                   m_bg='F7F7F7', m_muted='6E6E73', m_tile='E9E9EB', m_track='E3E3E3'),
    'black':  dict(bg='121212', fg='F2F0EC', muted='A8A49E', track='2E2C2A', batt='2EA05A',
                   m_bg='121212', m_muted='9A9A9F', m_tile='2A2A2E', m_track='2C2C30'),
    'silver': dict(bg='DCDEE2', fg='151515', muted='4F5257', track='C3C6CB', batt='0F7A3E',
                   m_bg='DCDEE2', m_muted='55585D', m_tile='CBCED3', m_track='C4C7CC'),
}
# The original iPod's highlight: a blue bar lighter at the top (start, end); the middle for flat uses
IPOD_BLUE = ('6FA8F2', '2B66D2')
IPOD_BLUE_MID = '3F7FE0'

# name, slug, accent, base, accent at the bottom of a selected row (a gradient) or None
COLOURS = [
    ('Orange on White', 'orange-white', 'FF6A13', 'white', None),
    ('Orange on Black', 'orange-black', 'FF7A1A', 'black', None),
    ('Green on White', 'green-white', '0F7A3E', 'white', None),
    ('Copper on Black', 'copper-black', 'C8783C', 'black', None),
    ('Teal on White', 'teal-white', '00796B', 'white', None),
    ('Blue on Black', 'blue-black', '3D8BFF', 'black', None),
    ('Red on White', 'red-white', 'C62828', 'white', None),
    ('Yellow on Black', 'yellow-black', 'FFC21A', 'black', None),
    ('Purple on White', 'purple-white', '6A3FC4', 'white', None),
    # iPod looks (2026-12-12)
    ('iPod Blue on White', 'ipodblue-white', IPOD_BLUE[0], 'white', IPOD_BLUE[1]),
    ('iPod Blue on Silver', 'ipodblue-silver', IPOD_BLUE[0], 'silver', IPOD_BLUE[1]),
    ('Black on Silver', 'black-silver', '1C1C1E', 'silver', None),
    ('White on Silver', 'white-silver', 'FFFFFF', 'silver', None),
    ('Black on White', 'black-white', '1C1C1E', 'white', None),
    ('White on Black', 'white-black', 'F2F0EC', 'black', None),
    ('Grey on White', 'grey-white', '8E8E93', 'white', None),
    ('Grey on Black', 'grey-black', '8E8E93', 'black', None),
    ('Silver on Black', 'silver-black', 'C7CACF', 'black', None),
]
DARK_TEXT, LIGHT_TEXT = '151515', 'FFFFFF'

# the name every theme carries: "M1-XTP" in the headers, m1xtp-<style>-<colour>
# for its skin files, "<Style> - <Colour>.cfg" for its theme file
BRAND = dict(base='m1xtp', cfg='', word='M1-XTP')
VENV_PY = '/Volumes/Dev/M1-XTP/venv/bin/python'  # has Pillow, for the startup frames


def boot(rb, base, bg, fg, accent):
    """startup frames in the theme's own colours (see m1droid.py --boot)"""
    subprocess.run([VENV_PY, f'{TOOLS}/m1droid.py', '--boot', f'{rb}/wps/{base}/boot', bg, fg, np.eyes(accent)], check=True)


def lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hexc(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def sel_text(accent):
    """text colour on the accent-filled selected row: whichever reads better"""
    return DARK_TEXT if contrast(accent, DARK_TEXT) >= contrast(accent, LIGHT_TEXT) else LIGHT_TEXT


def hx(c):
    return '%02X%02X%02X' % c


def readable_accent(accent, bg):
    """accent darkened (light bg) or lightened (dark bg) until it reads as small text"""
    c, target = hexc(accent), hexc('000000' if lum(bg) > 0.5 else 'FFFFFF')
    for i in range(11):
        h = hx(mix(c, target, i * 0.07))
        if contrast(h, bg) >= 4.5:
            return h
    return hx(target)


def flat(accent, accent2):
    """one colour for things drawn flat (badges, Modern's pill) when the bar is a gradient"""
    return IPOD_BLUE_MID if accent2 else accent


def gradient(accent, accent2, h):
    """a selected row's bar: the accent, or top-to-bottom from accent to accent2"""
    if not accent2:
        return lambda x, y: hexc(accent)
    a, b = hexc(accent), hexc(accent2)
    return lambda x, y: mix(a, b, y / max(h - 1, 1))


def text_slice(accent, accent2, top=8, h=21):
    """the gradient behind a selected row's text: the slice of the bar it sits on, so the two line up"""
    if not accent2:
        return accent, accent
    a, b = hexc(accent), hexc(accent2)
    rows = CLASSIC_ROW
    return hx(mix(a, b, top / (rows - 1))), hx(mix(a, b, (top + h - 1) / (rows - 1)))


def cfg(path, font, fg, bg, accent, sel, sbs, wps, iconset='-', icons='off', padding=0, accent2=None):
    """every theme sets the same keys, so switching themes never leaves one behind"""
    open(path, 'w').write(f'''font: /.rockbox/fonts/{font}
foreground color: {fg}
background color: {bg}
selector type: {'bar (gradient)' if accent2 else 'bar (color)'}
line selector start color: {accent}
line selector end color: {accent2 or accent}
line selector text color: {sel}
filetype colours: -
backdrop: -
iconset: {iconset}
viewers iconset: -
show icons: {icons}
scrollbar: off
list padding: {padding}
statusbar: top
sbs: /.rockbox/wps/{sbs}.sbs
wps: /.rockbox/wps/{wps}.wps
fms: -
wrs: -
ui viewport: -
''')


# ---------------------------------------------------------------- Classic
# Header ("M1-XTP - header droid" on the design canvas): on the main menu the
# tiny droid (18x24) + 7 px + "M1-XTP", centred as a pair; inside a menu, its name.
# "M1-XTP" is 32 px wide in 13-Heros-Bold, so the pair (57 px) starts at x 131.
CLASSIC_TITLE_OLD = """# Centre: menu title, "M1-XTP" on the main menu
%V(40,6,240,16,2)
%ac%?if(%Lt,=,Rockbox)<M1-XTP|%Lt>
"""
CLASSIC_TITLE_NEW = """# Centre: droid + "{word}" on the main menu, else the menu's name
%?if(%Lt,=,M1-XTP)<%Vd(r)|%Vd(t)>
%Vl(r,{x},3,18,24,-)
%xd(Y)
%Vl(r,{tx},6,{tw},18,2)
%al{word}
%Vl(t,92,6,136,18,2)
%s%ac%Lt
%Vl(t,232,7,12,16,-)
%xd(y)
"""


CLASSIC_ROW = 37  # 17-Heros-Bold (21 px) + list padding 16
CLASSIC_LIST_OLD = "%Vi(-,0,31,-,-,1)\n"
CLASSIC_LIST_NEW = """%Lb(row,320,37)
%Vi(-,0,31,320,209,1)
#
# One row: accent bar when selected, chevron at the right, then the label
%Vl(row,0,0,320,37,-)
%?Lc<%xd(S)|>%?LO<%?Lc<%xd(d)|%xd(c)>|>%?LK<%?Lc<%xd(K)|%xd(k)>|>
%Vl(row,14,8,280,21,1)%Vf({fg})%Vb({bg})%Vg({a},{a2},{sel})
%?Lc<%Vs(gradient)|%Vs(clear)>%s%LT
"""


def classic(rb, name, slug, accent, base_name, accent2=None):
    B = BASES[base_name]
    bg, fg, muted, track, batt = B['bg'], B['fg'], B['muted'], B['track'], B['batt']
    mid = flat(accent, accent2)          # everything but the selected bar uses one colour
    sel = LIGHT_TEXT if accent2 else sel_text(mid)   # white on the iPod blue, as on the original
    badge = readable_accent(mid, bg)
    base = f"{BRAND['base']}-classic-{slug}"
    img = f'{rb}/wps/{base}'
    os.makedirs(img, exist_ok=True)
    subprocess.run([sys.executable, '-I', f'{TOOLS}/mkbmp.py', img, mid, bg, track, batt, fg], check=True)
    os.replace(f'{img}/m1x-indent.12x12.bmp', f'{rb}/icons/m1x-indent.12x12.bmp')
    np.battery_images(img, '', hexc(fg), hexc(bg), np.batt_colour(hexc(mid), hexc(bg)))
    sub = {'FF6A13': mid, 'FFFFFF': bg, '5E5E5E': muted, 'C24A00': badge}
    for ext in ('sbs', 'wps'):
        s = open(f'{ROOT}/template/wps/m1x-1.{ext}').read()
        for a, b in sub.items():
            s = s.replace(a, b)
        s = s.replace('# M1-XTP theme 1', f"# {BRAND['word']} Classic - {name}")
        if ext == 'sbs':
            assert CLASSIC_TITLE_OLD in s
            ww = np.text_width('13-Heros-Bold.fnt', BRAND['word'])
            x0 = (320 - (18 + 7 + ww)) // 2
            s = s.replace(CLASSIC_TITLE_OLD, CLASSIC_TITLE_NEW.format(word=BRAND['word'], x=x0, tx=x0 + 25, tw=ww + 8))
            assert s.count('%bl(3,3,17,6,battfill.bmp)') == 1 and s.count('%Fl(2,13-Heros-Bold.fnt)') == 1
            pw = np.text_width('13-Heros-Bold.fnt', '100%') + 2
            ph = np.font_height('13-Heros-Bold.fnt')
            s = s.replace('%V(284,8,26,12,-)\n%xd(B)\n%bl(3,3,17,6,battfill.bmp)',
                          '%V(284,10,24,10,-)\n%xd(B)%bl(2,2,20,6,battfill.bmp)%?bp<%xd(Z)|>')
            s = s.replace('%xl(B,batt.bmp,0,0)\n', '%xl(B,batt.bmp,0,0)\n%xl(Z,bolt.bmp,7,0)\n')
            s = s.replace('%?bp<%xd(Z)|>', f'%?bp<%xd(Z)|>\n# battery %\n%V({281 - pw},{14 - ph // 2},{pw},{ph},2)\n%ar%?St(m1x_batt_pct)<%bl%%|>')
            s = s.replace('%Fl(2,13-Heros-Bold.fnt)', '%Fl(2,13-Heros-Bold.fnt)\n%Fl(3,11-Heros-Bold.fnt)')
            s = s.replace('%xl(R,rule.bmp,0,0)\n', '%xl(R,rule.bmp,0,0)\n%xl(Y,droid.bmp,0,0)\n%xl(y,droid_small.bmp,0,0)\n'
                          '%xl(S,bar.bmp,0,0)\n%xl(c,chev.bmp,301,12)\n%xl(d,chev_sel.bmp,301,12)\n'
                          '%xl(k,tick.bmp,297,12)\n%xl(K,tick_sel.bmp,297,12)\n')
            assert CLASSIC_LIST_OLD in s
            t1, t2 = text_slice(accent, accent2)
            s = s.replace(CLASSIC_LIST_OLD, CLASSIC_LIST_NEW.format(fg=fg, bg=bg, a=t1, a2=t2, sel=sel))
        open(f'{rb}/wps/{base}.{ext}', 'w').write(s)
    classic_wps(rb, base, img, name, bg, fg, muted, mid, sel, track)
    # rows: accent bar when selected, chevron at the right
    bmp(f'{img}/bar.bmp', 320, CLASSIC_ROW, gradient(accent, accent2, CLASSIC_ROW))
    chevron(f'{img}/chev.bmp', hexc(fg), hexc(bg))
    chevron(f'{img}/chev_sel.bmp', hexc(sel), bar_at(accent, accent2, 12))
    tick(f'{img}/tick.bmp', hexc(readable_accent(mid, bg)), hexc(bg))
    tick(f'{img}/tick_sel.bmp', hexc(sel), bar_at(accent, accent2, 12))
    boot(rb, base, bg, fg, mid)
    subprocess.run([VENV_PY, f'{TOOLS}/m1droid.py', '--icon', f'{img}/droid.bmp', bg, fg, np.eyes(mid)], check=True)
    subprocess.run([VENV_PY, f'{TOOLS}/m1droid.py', '--pixel-icon', f'{img}/droid_small.bmp', bg, fg, np.eyes(mid), '12', '16'], check=True)
    cfg(f"{rb}/themes/{BRAND['cfg']}Classic - {name}.cfg", '17-Heros-Bold.fnt', fg, bg, accent, sel, base, base,
        iconset='/.rockbox/icons/m1x-indent.12x12.bmp', icons='on', padding=16, accent2=accent2)


def classic_wps(rb, base, img, name, bg, fg, muted, accent, sel, track):
    """Now Playing: header like the menus, art + info block centred, bar with dot, Next"""
    W = 288                      # bar width, 16 px margins
    np.images(img, hexc(bg), hexc(fg), hexc(accent), hexc(track), W, (18, 24), batt=False)
    np.droid_images(img, hexc(bg), hexc(fg), hexc(accent))
    fonts = ('11-Heros-Bold.fnt', '18-Heros-Bold.fnt', '14-Heros-Regular.fnt', '10-Heros-Bold.fnt')
    chip = (lambda x, y: f'%V({x},{y},88,17,-)\n%dr(0,0,88,17,{accent})\n'
                         f'%V({x},{y + 2},88,13,6)%Vb({accent})%Vf({sel})\n'
                         '%ac%fc %?fd<%fd/|>%fk', 17)
    bar_y = 184
    art = 106
    ay = 31 + (bar_y - 31 - art) // 2
    ih = np.info_height(fonts, 17)
    info, _ = np.info(136, ay + (art - ih) // 2, 168, fonts, (3, 4, 5, 6), fg, muted, chip)
    volume = (f'%Vl(v,16,{bar_y - 2},{W},14,-)\n%xd(L)%xd(H)\n'
              f'%pv(20,3,{W - 40},6,vfill.bmp,backdrop,V)')
    foot, _ = np.footer(16, bar_y, W, '13-Heros-Bold.fnt', 2, fg, '14-Heros-Regular.fnt', 5, muted, volume)
    head = np.header('13-Heros-Bold.fnt', 2, 31, (18, 24), fg, 2, '13-Heros-Bold.fnt', rule='R', batt_x=284,
                     battery=np.battery_lines(284, 10, 'B', 'Z', 'battfill.bmp').replace('%xd(B)', '%xd(B)'))
    droid = np.droid_view(31, bar_y - 4, ('18-Heros-Bold.fnt', '14-Heros-Regular.fnt'), (4, 5), fg, muted)
    dots = np.dots(bar_y + 12 + np.font_height('13-Heros-Bold.fnt') // 2)
    modes = np.modes(16, bar_y, W, '13-Heros-Bold.fnt', 2, fg, accent, muted, 34, bar_y - 6,
                     '14-Heros-Regular.fnt', 5)
    open(f'{rb}/wps/{base}.wps', 'w').write(f'''# {BRAND['word']} Classic - {name} - Now Playing
%wd
%Fl(2,13-Heros-Bold.fnt)
%Fl(3,11-Heros-Bold.fnt)
%Fl(4,18-Heros-Bold.fnt)
%Fl(5,14-Heros-Regular.fnt)
%Fl(6,10-Heros-Bold.fnt)
%xl(N,noart.bmp,0,0)
%xl(V,vtrack.bmp,0,0)
%xl(L,spk_lo.bmp,0,0)
%xl(H,spk_hi.bmp,{W - 16},0)
%xl(R,rule.bmp,0,0)
%xl(B,batt.bmp,0,0)
%xl(Z,bolt.bmp,7,0)
{np.loads(W, batt=False)}{np.droid_loads()}{head}{np.view_select('%?C<%Vd(a)|%Vd(n)>%Vd(i)')}#
# Album art, or the cassette tile when a track has none
%Cl(0,0,{art},{art},c,c)
%Vl(a,16,{ay},{art},{art},-)
%Cd
%Vl(n,16,{ay},{art},{art},-)
%xd(N)
{np.art_only(info)}{droid}{foot}{dots}{modes}''')


# ---------------------------------------------------------------- Split
# Classic, but the main menu is a split screen in the spirit of the stock iPod:
# the list on the left, a panel of album covers fading into one another on the
# right (%rw; the droid when there are no covers). Submenus use the full width. Now Playing is Classic's.
SPLIT_W = 168            # list width on the main menu; the panel gets the rest
SPLIT_ART = 136          # = the size the Classic menus already claim (COVER_SIZES)


def split(rb, name, slug, accent, base_name, accent2=None):
    src, base = f"{BRAND['base']}-classic-{slug}", f"{BRAND['base']}-split-{slug}"
    img = f'{rb}/wps/{base}'
    # the start-up frames stay in the Classic twin's folder: the firmware looks there for a Split theme
    shutil.copytree(f'{rb}/wps/{src}', img, ignore=shutil.ignore_patterns('boot'))
    B = BASES[base_name]
    bg, fg, muted = B['bg'], B['fg'], B['muted']
    sel = LIGHT_TEXT if accent2 else sel_text(flat(accent, accent2))
    panel = hx(mix(hexc(bg), hexc(fg), .06))
    edge = hx(mix(hexc(bg), hexc(fg), .16))
    W, P = SPLIT_W, 320 - SPLIT_W
    bmp(f'{img}/bar_s.bmp', W, CLASSIC_ROW, gradient(accent, accent2, CLASSIC_ROW))
    bmp(f'{img}/edge.bmp', 1, 209, lambda x, y: hexc(edge))
    dw, dh = 70, 92
    subprocess.run([VENV_PY, f'{TOOLS}/m1droid.py', '--icon', f'{img}/droid_big.bmp', panel, fg, np.eyes(flat(accent, accent2)),
                    str(dw), str(dh)], check=True)
    s = open(f'{rb}/wps/{src}.sbs').read()
    s = s.replace(f"# {BRAND['word']} Classic - {name}", f"# {BRAND['word']} Split - {name}")
    s = s.replace('%xl(K,tick_sel.bmp,297,12)\n', f"""%xl(K,tick_sel.bmp,297,12)
%xl(a,bar_s.bmp,0,0)
%xl(e,chev.bmp,{W - 19},12)
%xl(f,chev_sel.bmp,{W - 19},12)
%xl(g,tick.bmp,{W - 23},12)
%xl(G,tick_sel.bmp,{W - 23},12)
%xl(D,droid_big.bmp,0,0)
%xl(E,edge.bmp,0,0)
""")
    old = '%Lb(row,320,37)\n%Vi(-,0,31,320,209,1)\n'
    assert old in s
    s = s.replace(old, f"""%Vi(full,0,31,320,209,1)
%Vi(split,0,31,{W},209,1)
#
# Main menu: the list on the left, the picture panel on the right
%?if(%Lt,=,M1-XTP)<%VI(split)%Lb(srow,{W},37)%Vd(p)%?rw<%Vd(pw)|%Vd(pn)>|%VI(full)%Lb(row,320,37)>
%Vl(p,{W},31,{P},209,-)
%dr(0,0,{P},209,{panel})
%xd(E)
# album covers fading into one another (made by M1-XTP Sync), or the droid
%Vl(pw,{W + 1},31,{P - 1},209,-)
%rw
%Vl(pn,{W + (P - dw) // 2},{31 + (209 - dh) // 2},{dw},{dh},-)
%xd(D)
#
# One main-menu row: like the full-width row below, {W} px wide
%Vl(srow,0,0,{W},37,-)
%?Lc<%xd(a)|>%?LO<%?Lc<%xd(f)|%xd(e)>|>%?LK<%?Lc<%xd(G)|%xd(g)>|>
%Vl(srow,14,8,{W - 38},21,1)%Vf({fg})%Vb({bg})%Vg({text_slice(accent, accent2)[0]},{text_slice(accent, accent2)[1]},{sel})
%?Lc<%Vs(gradient)|%Vs(clear)>%s%LT
""")
    # the panel draws the cover at the size the Classic menus already claim
    open(f'{rb}/wps/{base}.sbs', 'w').write(f'%Cl(0,0,{SPLIT_ART},{SPLIT_ART},c,c)\n' + s)
    shutil.copy(f'{rb}/wps/{src}.wps', f'{rb}/wps/{base}.wps')
    cfg(f"{rb}/themes/{BRAND['cfg']}Split - {name}.cfg", '17-Heros-Bold.fnt', fg, bg, accent, sel, base, base,
        iconset='/.rockbox/icons/m1x-indent.12x12.bmp', icons='on', padding=16, accent2=accent2)


# ---------------------------------------------------------------- Modern
def modern(rb, name, slug, accent, base_name, accent2=None):
    B = BASES[base_name]
    bg, fg, muted, tile, track = B['m_bg'], B['fg'], B['m_muted'], B['m_tile'], B['m_track']
    accent = flat(accent, accent2)       # Modern's pill is one colour
    sel = LIGHT_TEXT if accent2 else sel_text(accent)
    with tempfile.TemporaryDirectory() as tmp:
        mkmodern.main([tmp, slug, accent, bg, fg, muted, tile, track, sel]
                      + ['reel'])
        src = f'{tmp}/modern-{slug}'
        for f in os.listdir(f'{src}/wps'):
            d = f"{rb}/wps/{f.replace('m1x-modern-', BRAND['base'] + '-modern-')}"
            if os.path.isdir(d):
                shutil.rmtree(d)
            shutil.move(f'{src}/wps/{f}', d)
    base = f"{BRAND['base']}-modern-{slug}"
    if BRAND['base'] != 'm1x':   # the large title on the main menu says the brand's name
        p = f'{rb}/wps/{base}.sbs'
        s = open(p).read()
        assert s.count('%alM1-XTP\n') == 1
        open(p, 'w').write(s.replace('%alM1-XTP\n', f"%al{BRAND['word']}\n").replace('# M1-XTP Modern', f"# {BRAND['word']} Modern"))
    boot(rb, base, bg, fg, accent)
    # the droid beside the large "M1-XTP" title on the main menu
    subprocess.run([VENV_PY, f'{TOOLS}/m1droid.py', '--icon', f'{rb}/wps/{base}/droid.bmp',
                    bg, fg, np.eyes(accent), '20', '27'], check=True)
    subprocess.run([VENV_PY, f'{TOOLS}/m1droid.py', '--pixel-icon', f'{rb}/wps/{base}/droid_small.bmp',
                    bg, fg, np.eyes(accent), '11', '13'], check=True)
    cfg(f"{rb}/themes/{BRAND['cfg']}Modern - {name}.cfg", '16-Inter-SemiBold.fnt', fg, bg, accent, sel, base, base)


# ---------------------------------------------------------------- Cassette
CASSETTE = [  # from the design canvas, Theme 10
    dict(name='Cream', slug='cream', bg='F3E9D2', fg='2B2118', muted='6B5A48', accent='E07B39',
         sel='2B2118', shell='2B2118', shell_text='F3E9D2', label='FFF8E8', reel='E07B39'),
    dict(name='Dark', slug='dark', bg='1E1A16', fg='F3E9D2', muted='B3A58F', accent='E07B39',
         sel='1E1A16', shell='4A3F34', shell_text='F3E9D2', label='F3E9D2', reel='E07B39'),
    # more tapes (2026-12-12)
    dict(name='Chrome', slug='chrome', bg='E3E5E8', fg='1C1D20', muted='55585D', accent=IPOD_BLUE_MID,
         sel='FFFFFF', shell='A7ABB1', shell_text='1C1D20', label='F7F7F5', reel=IPOD_BLUE_MID),
    dict(name='Black and Red', slug='black-red', bg='111111', fg='EDEDED', muted='A0A0A0', accent='E0393B',
         sel='FFFFFF', shell='2B2B2B', shell_text='EDEDED', label='EDEDED', reel='E0393B'),
    dict(name='Blue', slug='blue', bg='182131', fg='E8EEF7', muted='9AA8BD', accent='4C9BFF',
         sel='0D1420', shell='2D3C56', shell_text='E8EEF7', label='E8EEF7', reel='4C9BFF'),
    dict(name='Red', slug='red', bg='F4EDE6', fg='2A1414', muted='6E5050', accent='C8332A',
         sel='FFFFFF', shell='7A1E17', shell_text='F4EDE6', label='FFF8F2', reel='C8332A'),
    dict(name='Mint', slug='mint', bg='E5F2EB', fg='15261E', muted='4E6A5D', accent='17895B',
         sel='FFFFFF', shell='2C4A3C', shell_text='E5F2EB', label='FAFFFC', reel='17895B'),
]
# the header on the main menu: M1-XTP's line as it was; M1-XTP's names its main menu
CASSETTE_TITLE = '%?if(%Lt,=,M1-XTP)<M1-XTP|%Lt>'
WINDOW, TAPE, HUB, INK = '1E1A16', '3A322A', 'F3E9D2', '1E1A16'
# geometry on the 320x240 screen (design scaled by 0.8)
# (centred between the header and the "Next:" line)
SHELL = (32, 51, 256, 141)            # x, y, w, h
TEXT = (52, 75, 216, 18)              # hand-written song line on the label
SUB = (52, 94, 216, 12)               # artist and album under it
REELS = (86, 113, 148, 24)            # both reels and the tape window between
BOTTOM = (42, 165, 236, 15)           # times, counter, or the volume bar


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** .5


def chevron(path, fg, bg):
    """bg: a colour, or bg(y) for one drawn on a gradient bar"""
    pts = [(2, 2), (6, 6.5), (2, 11)]
    def on(px, py):
        return min(seg_dist(px, py, *pts[0], *pts[1]), seg_dist(px, py, *pts[1], *pts[2])) <= 1.1
    under = bg if callable(bg) else (lambda y: bg)
    bmp(path, 8, 13, lambda x, y: mix(fg, under(y), 1 - coverage(on, x, y)))


def tick(path, fg, bg):
    """check mark for the current choice (Equalizer preset, setting values)"""
    pts = [(1.5, 7), (4.5, 10.5), (10.5, 2.5)]
    def on(px, py):
        return min(seg_dist(px, py, *pts[0], *pts[1]), seg_dist(px, py, *pts[1], *pts[2])) <= 1.1
    under = bg if callable(bg) else (lambda y: bg)
    bmp(path, 12, 13, lambda x, y: mix(fg, under(y), 1 - coverage(on, x, y)))


def bar_at(accent, accent2, top):
    """the selected bar's colour under an icon drawn `top` px down the row"""
    g = gradient(accent, accent2, CLASSIC_ROW)
    return lambda y: g(0, top + y)


def reel_strip(path, tape_r, reel, window):
    """4 frames (24x24 each, stacked) of one reel; spokes turn 22.5 degrees per frame"""
    import math
    c = 12
    def frame(k):
        a0 = math.radians(22.5 * k)
        def spoke(px, py):
            for i in range(4):
                a = a0 + i * math.pi / 2
                ax, ay = c + 2 * math.cos(a), c + 2 * math.sin(a)
                bx, by = c + 4.4 * math.cos(a), c + 4.4 * math.sin(a)
                if seg_dist(px, py, ax, ay, bx, by) <= 0.8:
                    return True
            return False
        disc = lambda r: (lambda px, py: (px - c) ** 2 + (py - c) ** 2 <= r * r)
        def px(x, y):
            col = mix(window, reel, coverage(disc(tape_r), x, y))
            col = mix(col, hexc(HUB), coverage(disc(4.8), x, y))
            return mix(col, hexc(INK), coverage(spoke, x, y))
        return px
    frames = [frame(k) for k in range(4)]
    bmp(path, 24, 96, lambda x, y: frames[y // 24](x, y % 24))


def cassette(rb, p):
    C = {k: hexc(v) for k, v in p.items() if k not in ('name', 'slug')}
    base = f"{BRAND['base']}-cassette-{p['slug']}"
    img = f'{rb}/wps/{base}'
    os.makedirs(img, exist_ok=True)
    bmp(f'{img}/rule.bmp', 320, 2, lambda x, y: C['accent'])
    bmp(f'{img}/bar.bmp', 320, 35, lambda x, y: C['accent'])
    chevron(f'{img}/chev.bmp', C['fg'], C['bg'])
    chevron(f'{img}/chev_sel.bmp', C['sel'], C['accent'])
    tick(f'{img}/tick.bmp', C['accent'], C['bg'])
    tick(f'{img}/tick_sel.bmp', C['sel'], C['accent'])

    # the deck: shell, label, accent stripe, tape window; holes (magenta) where
    # the song line, reels and bottom row are drawn by their own viewports
    sx, sy, sw, sh = SHELL
    shell = in_rrect(sw, sh, 8)
    label = in_rrect(236, 93, 3)
    window = in_rrect(160, 37, 18.5)
    holes = [TEXT, SUB, REELS, BOTTOM]
    def deck(x, y):
        X, Y = x + sx, y + sy
        for hx_, hy, hw, hh in holes:
            if hx_ <= X < hx_ + hw and hy <= Y < hy + hh:
                return MAGENTA
        col = mix(C['bg'], C['shell'], coverage(shell, x, y))
        col = mix(col, C['label'], coverage(label, x - 10, y - 10))
        if 52 <= X < 268 and sy + 16 <= Y < sy + 21:
            col = C['accent']
        col = mix(col, hexc(WINDOW), coverage(window, X - 80, Y - (sy + 56)))
        return col
    bmp(f'{img}/deck.bmp', sw, sh, deck)
    reel_strip(f'{img}/reel_full.bmp', 11.2, C['reel'], hexc(WINDOW))
    reel_strip(f'{img}/reel_small.bmp', 7.2, C['reel'], hexc(WINDOW))
    bmp(f'{img}/tapetrack.bmp', 88, 14, lambda x, y: hexc(TAPE))
    bmp(f'{img}/tapefill.bmp', 88, 14, lambda x, y: mix(hexc(TAPE), C['accent'], .45))
    vt = mix(C['shell'], C['shell_text'], .3)
    rrect(f'{img}/vtrack.bmp', 196, 5, 2.5, vt, C['shell'])
    rrect(f'{img}/vfill.bmp', 196, 5, 2.5, C['accent'], C['shell'])
    st = C['shell_text']
    def speaker(waves):
        def px(x, y):
            if 2 <= x <= 4 and 4 <= y <= 7: return st
            if 5 <= x <= 8 and abs(y - 5.5) <= (x - 3) + 0.5: return st
            if waves and x in (10, 11) and 3 <= y <= 8 and not (x == 11 and y in (3, 8)): return st
            if waves and x in (13, 14) and 1 <= y <= 10 and not (x == 14 and y in (1, 10)): return st
            return MAGENTA
        return px
    bmp(f'{img}/spk_lo.bmp', 16, 12, speaker(False))
    bmp(f'{img}/spk_hi.bmp', 16, 12, speaker(True))

    BG, FG, MU, A, SF = p['bg'], p['fg'], p['muted'], p['accent'], p['sel']
    header = f'''%V(0,29,320,2,-)
%xd(R)'''
    open(f'{rb}/wps/{base}.sbs', 'w').write(f'''# M1-XTP Cassette - {p["name"]} - menus
%Fl(2,12-Inter-ExtraBold.fnt)
%Fl(3,10-JetBrainsMono-Bold.fnt)
%Fl(4,11-Inter-SemiBold.fnt)
%Fl(5,15-Inter-SemiBold.fnt)
%xl(R,rule.bmp,0,0)
%xl(y,droid_small.bmp,0,0)
%xl(b,np_batt.bmp,0,0)
%xl(w,np_bolt.bmp,7,0)
%xl(S,bar.bmp,0,0)
%xl(c,chev.bmp,301,11)
%xl(d,chev_sel.bmp,301,11)
%xl(k,tick.bmp,297,11)
%xl(K,tick_sel.bmp,297,11)
%Lb(row,320,35)
%Vi(-,0,31,320,209,5)
#
# Header: title left, "SIDE A" right, accent rule
{header}
%V(11,8,135,14,2)
%s%al{CASSETTE_TITLE}
%V(150,9,58,13,3)%Vf({MU})
%arSIDE A
%V(214,6,12,16,-)
%xd(y)
%V(230,7,53,16,2)%Vf({FG})
%ar%?St(m1x_batt_pct)<%bl%%|>
%V(286,8,24,10,-)
%xd(b)%bl(2,2,20,6,np_battfill.bmp)%?bp<%xd(w)|>
#
# One row: accent bar when selected, chevron at the right, then the label
%Vl(row,0,0,320,35,-)
%?Lc<%xd(S)|>%?LO<%?Lc<%xd(d)|%xd(c)>|>%?LK<%?Lc<%xd(K)|%xd(k)>|>
%Vl(row,11,9,280,17,5)%Vf({FG})%Vb({BG})%Vg({A},{A},{SF})
%?Lc<%Vs(gradient)|%Vs(clear)>%s%LT
''')
    tx, ty, tw, th = TEXT
    ux, uy, uw, uh = SUB
    rx, ry, rw, rh = REELS
    np.images(img, C['bg'], C['fg'], C['accent'], hexc(TAPE), 88, (12, 16))
    bx, by, bw, bh = BOTTOM
    np.droid_images(img, C['bg'], C['fg'], C['accent'], bar=(bw, mix(C['bg'], C['fg'], .15)))
    np.scrub_images(img, C['bg'], C['accent'], mix(C['bg'], C['fg'], .15), bw)   # the deck's are 88 px
    droid = np.droid_view(31, 174, ('12-Inter-ExtraBold.fnt', '11-Inter-SemiBold.fnt'), (2, 4), FG, MU)
    th3 = np.font_height('12-Inter-ExtraBold.fnt')
    deck_bottom = SHELL[1] + SHELL[3]
    head = np.header('12-Inter-ExtraBold.fnt', 2, 31, (12, 16), FG, 2, '12-Inter-ExtraBold.fnt', rule='R')
    ink2 = hx(mix(hexc(INK), C['label'], .35))
    bx, by, bw, bh = BOTTOM
    # reels turn only while playing: %rz is the frame, still when paused
    frames = '%xd(L,%rz)%xd(M,%rz)'
    open(f'{rb}/wps/{base}.wps', 'w').write(f'''# M1-XTP Cassette - {p["name"]} - Now Playing: a tape deck
%wd
%Fl(2,12-Inter-ExtraBold.fnt)
%Fl(3,11-JetBrainsMono-Bold.fnt)
%Fl(4,11-Inter-SemiBold.fnt)
%Fl(5,15-PermanentMarker.fnt)
%Fl(6,13-Inter-Medium.fnt)
%xl(R,rule.bmp,0,0)
%xl(D,deck.bmp,0,0)
%xl(L,reel_full.bmp,0,0,4)
%xl(M,reel_small.bmp,124,0,4)
%xl(T,tapetrack.bmp,0,0)
%xl(V,vtrack.bmp,0,0)
%xl(l,spk_lo.bmp,0,1)
%xl(h,spk_hi.bmp,220,1)
{np.loads(88)}{np.droid_loads(bar=True)}{head}{np.view_select('%Vd(i)', modes_show_droid=True)}#
# The deck (drawn with holes where the parts below go)
%Vl(i,{SHELL[0]},{SHELL[1]},{SHELL[2]},{SHELL[3]},-)
%xd(D)
#
# Song and artist, hand-written on the label
%Vl(i,{tx},{ty},{tw},{th},5)%Vb({p["label"]})%Vf({INK})
%s%al%?it<%it|%fn>
%Vl(i,{ux},{uy},{uw},{uh},4)%Vb({p["label"]})%Vf({ink2})
%s%al%?ia<%ia|%?iA<%iA>>%?id< · %id>
#
# Reels (turning while playing) and the tape between them showing progress
%Vl(i,{rx},{ry},{rw},{rh},3)%Vb({WINDOW})
{frames}
%pb(30,5,88,14,tapefill.bmp,backdrop,T)
#
# Bottom row: elapsed, counter, remaining; the volume bar while the wheel turns
{np.control('%?mv(1.5)<%?St(m1x_np_view)<%Vd(v)|%Vd(w)>|%?rm<%?St(m1x_np_view)<%Vd(p)|%Vd(dq)>|%Vd(sc)|%Vd(rt)|%Vd(dq)>>').rstrip()}
%Vl(p,{bx},{by},92,{bh},3)%Vb({p["shell"]})%Vf({p["shell_text"]})
%al%pc
%Vl(p,{bx + bw - 92},{by},92,{bh},3)%Vb({p["shell"]})%Vf({p["shell_text"]})
%ar-%pr
%Vl(p,{bx + 92},{by},52,{bh},-)%Vb({p["shell"]})
%Vl(p,{bx + 94},{by},48,{bh},3)%Vb({WINDOW})%Vf({HUB})
%ac%pp/%pe
%Vl(v,{bx},{by},{bw},{bh},-)%Vb({p["shell"]})
%xd(l)%xd(h)
%pv(20,5,196,5,vfill.bmp,backdrop,V)
{droid}#
# The droid view has no tape window or counters: a plain progress bar, elapsed and
# remaining under it, the view dots between them
%Vl(dq,{bx},176,{bw},10,-)
%pb(0,0,{bw},10,dj_fill.bmp,backdrop,y)
%Vl(w,{bx},173,{bw},{bh},-)%Vb({p["shell"]})
%xd(l)%xd(h)
%pv(20,5,196,5,vfill.bmp,backdrop,V)
%Vl(dt,{bx},188,{bw},{th3},2)%Vf({FG})
%al%pc%ar-%pr
{np.dots(188 + th3 // 2, 'dt')}{np.dots(deck_bottom + 10, 'i')}{np.modes(bx, 176, bw, '12-Inter-ExtraBold.fnt', 2, FG, p['accent'], MU, 34, 170, '13-Inter-Medium.fnt', 6, times=False, rate_y=171)}#
# Lyrics: elapsed and remaining under the plain bar
%Vl(ly,{bx},188,{bw},{th3},2)%Vf({FG})
%al%pc%ar-%pr
#
# Next song, in grey
%V(16,{SHELL[1] + SHELL[3] + 20},288,14,6)%Vf({MU})
%s%ac%?Fn<Next: %?It<%It|%Fn>%?Ia< · %Ia>|>
''')
    boot(rb, base, p['bg'], p['fg'], p['accent'])
    subprocess.run([VENV_PY, f'{TOOLS}/m1droid.py', '--pixel-icon', f'{img}/droid_small.bmp',
                    p['bg'], p['fg'], p['accent'], '12', '16'], check=True)
    cfg(f"{rb}/themes/{BRAND['cfg']}Cassette - {p['name']}.cfg", '15-Inter-SemiBold.fnt',
        p['fg'], p['bg'], p['accent'], p['sel'], base, base)




# Now Playing cover sizes of the themes. Every theme claims all of them (the ones
# its Now Playing doesn't show are claimed in another skin and never drawn), so the
# iPod buffers covers at every size and a theme change never has to rebuild the
# music buffer, which would stop the music.
COVER_SIZES = {'classic': 106, 'modern': 136}


def claim_cover_sizes(rb):
    wps = f'{rb}/wps'
    for f in sorted(os.listdir(wps)):
        if not f.endswith(('.sbs', '.wps')):
            continue
        family = f.split('-')[1]          # m1x-<family>-<colour>.<ext> (or m1xtp-...)
        if family == 'split':              # claims its own 136 (sbs); its wps is Classic's (106)
            continue
        own = COVER_SIZES.get(family)
        others = [v for k, v in sorted(COVER_SIZES.items()) if v != own]
        if family == 'cassette':           # no cover on Now Playing: one size per skin
            size = COVER_SIZES['classic'] if f.endswith('.sbs') else COVER_SIZES['modern']
        elif f.endswith('.sbs') and others:
            size = others[0]
        else:
            continue
        path = f'{wps}/{f}'
        s = open(path).read()
        assert '%Cl(' not in s or f.endswith('.wps'), f
        open(path, 'w').write(f'%Cl(0,0,{size},{size},c,c)\n' + s)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else f'{ROOT}/out'
    rb = f'{out}/.rockbox'
    if os.path.isdir(rb):
        shutil.rmtree(rb)
    for d in ('themes', 'wps', 'fonts', 'icons'):
        os.makedirs(f'{rb}/{d}')
    for f in os.listdir(f'{ROOT}/fonts'):
        shutil.copy(f'{ROOT}/fonts/{f}', f'{rb}/fonts/{f}')
    for name, slug, accent, base, accent2 in COLOURS:
        classic(rb, name, slug, accent, base, accent2)
        modern(rb, name, slug, accent, base, accent2)
        split(rb, name, slug, accent, base, accent2)       # every colour (the Split themes are the nano's)
    for p in CASSETTE:
        cassette(rb, p)
    claim_cover_sizes(rb)
    shutil.copy(f'{ROOT}/common/tagnavi_user.config', f'{rb}/tagnavi_user.config')
    themes = sorted(os.listdir(f'{rb}/themes'))
    print(f'{len(themes)} themes in {rb}/themes')
    for t in themes:
        print('  ' + t)


if __name__ == '__main__':
    main()
