"""Pixel width of a string in a Rockbox .fnt (RB12) font, for centring text beside an image."""
import struct, sys


def load(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'RB12', path
    maxw, height, ascent, _pad, first, default, size, nbits, noffset, nwidth = struct.unpack('<HHHHIIIIII', d[4:36])
    widths = d[len(d) - nwidth:] if nwidth else None
    return dict(maxw=maxw, height=height, first=first, default=default, size=size, widths=widths)


def width(path, text):
    f = load(path)
    total = 0
    for ch in text:
        c = ord(ch)
        if not (f['first'] <= c < f['first'] + f['size']):
            c = f['default']
        total += f['widths'][c - f['first']] if f['widths'] else f['maxw']
    return total


def height(path):
    return load(path)['height']


if __name__ == '__main__':
    print(width(sys.argv[1], sys.argv[2]), height(sys.argv[1]))
