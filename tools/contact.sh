#!/bin/sh
# contact.sh <outdir>: screenshot every theme in out/.rockbox/themes (menu + Now Playing) in the simulator
T=$(cd "$(dirname "$0")/.." && pwd); SD=/Volumes/Dev/src/M1-XTP/firmware/build-sim-ipodvideo/simdisk; O="$1"; mkdir -p "$O"
for cfg in "$T"/out/.rockbox/themes/*.cfg; do
  n=$(basename "$cfg" .cfg | tr ' ' '_')
  python3 -I - "$cfg" "$SD/.rockbox/config.cfg" <<'PY'
import sys
theme = [l.rstrip('\n') for l in open(sys.argv[1]) if ':' in l and not l.startswith('#')]
keys = {l.split(':', 1)[0] for l in theme}
cur = [l.rstrip('\n') for l in open(sys.argv[2])]
open(sys.argv[2], 'w').write('\n'.join([l for l in cur if l.split(':', 1)[0] not in keys] + theme) + '\n')
PY
  "$T"/tools/simshot.sh "$O/$n" "wait 3000" "shot menu" down down down "wait 300" select "wait 3500" "shot np" >/dev/null 2>&1
  ffmpeg -v error -y -i "$O/$n/menu.png" -i "$O/$n/np.png" -filter_complex "hstack,scale=640:240" "$O/$n.png"
  echo "$n"
done
