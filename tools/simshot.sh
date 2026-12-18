#!/bin/zsh
# Drive the M1-XTP simulator and save PNG screenshots.
# Usage: simshot.sh <outdir> <command> [<command> ...]
#   commands: down up select menu play left right "long <btn>" "wait <ms>" "shot <name>"
set -e
SIM=/Volumes/Dev/src/M1-XTP/firmware/build-sim-ipodvideo
OUT=$1; shift; mkdir -p "$OUT"
CTL=$(mktemp -u /tmp/m1x-ctl.XXXXXX)
cd $SIM
pkill -9 -x rockboxui 2>/dev/null || true
rm -f simdisk/dump\ *.bmp(N)
M1X_CTL=$CTL ./rockboxui --nobackground > "$OUT/sim.log" 2>&1 &
sleep 6
exec 3>$CTL
for c in "$@"; do
  if [[ $c == shot\ * ]]; then
    before=$(ls simdisk | grep -c '^dump ' || true)
    print -u3 dump
    for i in {1..900}; do  # waits are queued in the simulator, so allow up to 3 min
      (( $(ls simdisk | grep -c '^dump ' || true) > before )) && break; sleep 0.2
    done
    sleep 0.3
    f="simdisk/$(ls -t simdisk | grep '^dump ' | head -1)"
    sips -s format png -Z 640 "$f" --out "$OUT/${c#shot }.png" >/dev/null
  else
    print -u3 "$c"
  fi
done
exec 3>&-
sleep 0.5; pkill -9 -x rockboxui || true; rm -f $CTL
ls "$OUT"
