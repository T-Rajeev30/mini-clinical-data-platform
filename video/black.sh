#!/bin/sh
# Lists any black frames in the given videos (none is good).
for f in "$@"; do echo "$f: $(ffmpeg -hide_banner -i "$f" -vf "crop=300:300:1500:700,blackdetect=d=0.03:pix_th=0.06:pic_th=0.98" -an -f null - 2>&1 | grep -c black_start) black sections"; done
