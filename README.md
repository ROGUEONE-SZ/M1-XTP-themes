# M1-XTP themes

The generator for the M1-XTP firmware's themes: Classic, Modern and Split in 18 colours, and
7 Cassette tapes, plus the M1X robot pictures. `python3 tools/mkthemes.py` writes
`out/.rockbox/` (themes, Now Playing screens, fonts, icons), which the M1-XTP release copies
onto the iPod. It needs Pillow, and the TrueType versions of Inter and JetBrains Mono for the
robot's start-up frames (paths at the top of `tools/m1droid.py`).

Firmware source: [M1-XTP](https://github.com/ROGUEONE-SZ/M1-XTP).

## Licences

- The theme files and the generator: GNU General Public License version 2 or later, like the
  firmware they are part of.
- Fonts in `fonts/` (converted to Rockbox's bitmap format), each with its licence beside it:
  Inter and JetBrains Mono (SIL Open Font Licence 1.1), TeX Gyre Heros (GUST Font Licence),
  Permanent Marker (Apache License 2.0).

iPod is a trademark of Apple Inc. M1-XTP isn't made or endorsed by Apple.
