#!/bin/bash
# fast preprocess: OUT.pbf IN1.pbf [IN2...]. Same rule as preprocess_generic.py; Python only sees named objects.
set -e; OUT=$1; shift; W=$(mktemp -d "$PWD/data/fast.XXXX")
if [ $# -gt 1 ]; then osmium merge "$@" -o $W/in.pbf -O; IN=$W/in.pbf; else IN=$1; fi
if [ -n "$CLIP" ]; then osmium extract -p "$CLIP" -s smart $IN -o $W/clip.pbf -O; IN=$W/clip.pbf; fi
osmium tags-filter $IN nwr/name nwr/name:en -R -o $W/named.pbf -O
DK_BUMP=1 python3 build/preprocess_generic.py $W/changes.osc.gz $W/named.pbf
osmium apply-changes $IN $W/changes.osc.gz -o $OUT -O
find "$W" -type f -delete; rmdir "$W"
