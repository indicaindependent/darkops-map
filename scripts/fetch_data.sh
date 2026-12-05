#!/usr/bin/env bash
# Download the pinned Natural Earth GeoJSON layers used by build/build_tiles.py (public domain).
set -euo pipefail
NE_COMMIT=ca96624a56bd078437bca8184e78163e5039ad19
cd "$(dirname "$0")/.."
mkdir -p .cache/naturalearth
for f in ne_10m_admin_0_countries_ukr ne_10m_lakes ne_10m_rivers_lake_centerlines ne_10m_admin_1_states_provinces_lines ne_10m_populated_places_simple; do
  curl -sfL -o ".cache/naturalearth/$f.geojson" "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/${NE_COMMIT}/geojson/$f.geojson"
  echo "fetched $f"
done
