#!/bin/bash
# usage: run_theatre.sh <theatre>   (reads theatres.json)
cd "$(dirname "$0")"; set -o pipefail; T=$1
log(){ echo "[$(date -u +%H:%M:%SZ)] $T: $*"; }
EX=$(python3 -c "import json;print(' '.join(json.load(open('theatres.json'))['$T']['extracts']))")
B=$(python3 -c "import json;print(','.join(map(str,json.load(open('theatres.json'))['$T']['bounds'])))")
IN=""
for e in $EX; do
  f=data/$(basename $e).osm.pbf
  [ -s $f ] || curl -s -L -m 3000 -o $f "https://download.geofabrik.de/$e-latest.osm.pbf"
  curl -s -L -m 60 -o $f.md5 "https://download.geofabrik.de/$e-latest.osm.pbf.md5"
  a=$(cut -d' ' -f1 $f.md5); b=$(md5sum $f | cut -d' ' -f1)
  echo "$e md5 published $a local $b bytes $(stat -c %s $f) ts $(python3 -c "import osmium;print(osmium.io.Reader('$f',osmium.osm.osm_entity_bits.NOTHING).header().get('osmosis_replication_timestamp'))")"
  [ "$a" = "$b" ] || { log "MD5 MISMATCH $e"; exit 1; }
  IN="$IN $f"
done
if [ -f logs/$T-pre.done ] && [ data/$T-en.osm.pbf -nt build/preprocess_generic.py ]; then log "preprocess already done, reusing"; else
rm -f data/$T-en.osm.pbf; log preprocess
CLIP=$(python3 -c "import json;print('build/${T}_region.geojson' if json.load(open('theatres.json'))['$T'].get('clip_box') else '')") build/fast_pre.sh data/$T-en.osm.pbf $IN || { log PREPROCESS FAILED; exit 1; }
touch logs/$T-pre.done; fi
sed -e "s#data/levant-en.osm.pbf#data/$T-en.osm.pbf#" -e "s#(Levant theatre)#($T theatre)#" ../levant/build/darkops-osm-levant.yml > build/$T.yml
log "planetiler bounds $B"
../tools/jre/bin/java -Xmx64g -jar ../tools/planetiler.jar generate-custom --schema=build/$T.yml --output=out/$T-z8-13.pmtiles --bounds=$B --force --threads=4 > logs/$T-planetiler.log 2>&1 || { log PLANETILER FAILED; tail -5 logs/$T-planetiler.log; exit 1; }
P=../tools/pmtiles
$P extract out/$T-z8-13.pmtiles out/$T-base.pmtiles --region=build/${T}_region.geojson --maxzoom=11 >/dev/null 2>&1
$P extract out/$T-z8-13.pmtiles out/$T-detail.pmtiles --region=build/${T}_region.geojson --minzoom=12 --maxzoom=13 >/dev/null 2>&1
for f in base detail; do echo "$T-$f $(stat -c %s out/$T-$f.pmtiles) $(sha256sum out/$T-$f.pmtiles | cut -d' ' -f1)"; done
for f in base detail; do python3 build/gate_generic.py out/$T-$f.pmtiles > logs/$T-gate-$f.json; echo "$T gate $f exit $?"; done
for m in cyrillic arabic burmese geez boundary; do python3 build/gate_generic.py out/$T-base.pmtiles --inject=$m > logs/$T-neg-$m.json; echo "$T neg $m exit $?"; done
log DONE
