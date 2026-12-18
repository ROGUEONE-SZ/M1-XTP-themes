#!/bin/sh
# apply-theme.sh <theme dir, e.g. modern-orange-white> <disk root, e.g. simdisk or the iPod>
# Copies a theme's files under <root>/.rockbox and merges its .cfg settings into config.cfg.
set -e
T=$(cd "$(dirname "$0")/.." && pwd); src="$T/$1"; R="$2/.rockbox"
cp "$T"/fonts/*.fnt "$R/fonts/"
cp -R "$src/wps/." "$R/wps/"
cp "$src"/themes/*.cfg "$R/themes/"
cfg=$(ls "$src"/themes/*.cfg | head -1)
python3 -I - "$cfg" "$R/config.cfg" <<'PY'
import sys
theme = [l.rstrip('\n') for l in open(sys.argv[1]) if ':' in l and not l.startswith('#')]
keys = {l.split(':', 1)[0] for l in theme}
cur = [l.rstrip('\n') for l in open(sys.argv[2])]
out = [l for l in cur if l.split(':', 1)[0] not in keys] + theme
open(sys.argv[2], 'w').write('\n'.join(out) + '\n')
PY
rm -f "$R"/fonts/*.gc
echo "applied $1"
