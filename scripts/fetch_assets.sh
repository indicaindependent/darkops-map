#!/usr/bin/env bash
# Vendor the map libraries and open-licence glyph fonts into this repo, so the map never calls a CDN at runtime.
# Versions are pinned; change them deliberately.
set -euo pipefail
MAPLIBRE=5.24.1   # BSD-3-Clause (last 5.x line; it ships a single UMD build)
PMTILES=4.5.0     # BSD-3-Clause
FONTS_REF=main    # protomaps/basemaps-assets: Noto Sans glyphs, SIL Open Font License 1.1
cd "$(dirname "$0")/.."
mkdir -p vendor fonts .tmp
curl -sL "https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-${MAPLIBRE}.tgz" | tar -xz -C .tmp
cp .tmp/package/dist/maplibre-gl.js .tmp/package/dist/maplibre-gl.css vendor/
cp .tmp/package/LICENSE.txt vendor/LICENSE-maplibre.txt 2>/dev/null || cp .tmp/package/LICENSE* vendor/LICENSE-maplibre.txt
rm -rf .tmp/package
curl -sL "https://registry.npmjs.org/pmtiles/-/pmtiles-${PMTILES}.tgz" | tar -xz -C .tmp
cp .tmp/package/dist/pmtiles.js vendor/pmtiles.js
cp .tmp/package/LICENSE* vendor/LICENSE-pmtiles.txt 2>/dev/null || true
rm -rf .tmp/package
curl -sL "https://github.com/protomaps/basemaps-assets/archive/refs/heads/${FONTS_REF}.tar.gz" | tar -xz -C .tmp
for f in "Noto Sans Regular" "Noto Sans Medium"; do rm -rf "fonts/$f"; cp -r ".tmp/basemaps-assets-${FONTS_REF}/fonts/$f" "fonts/$f"; done
cp ".tmp/basemaps-assets-${FONTS_REF}/fonts/OFL.txt" fonts/OFL.txt
rm -rf .tmp
echo "vendored maplibre-gl ${MAPLIBRE}, pmtiles ${PMTILES}, Noto Sans glyphs (OFL)"
