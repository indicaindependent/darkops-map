# Attribution and sources

| Source | Used for | Licence | Link |
|---|---|---|---|
| Natural Earth, commit ca96624a56bd078437bca8184e78163e5039ad19 | All map data (countries, Ukraine point of view; lakes; rivers; admin-1 lines; populated places) | Public domain. "All versions of Natural Earth raster + vector map data ... are in the public domain." Credit is not required; we give it anyway: Made with Natural Earth. | https://www.naturalearthdata.com/about/terms-of-use/ |
| MapLibre GL JS 5.24.1 | Map rendering in the browser (vendor/) | BSD-3-Clause (vendor/LICENSE-maplibre.txt) | https://github.com/maplibre/maplibre-gl-js |
| PMTiles 4.5.0 (JavaScript) | Reading the tile archive (vendor/) | BSD-3-Clause | https://github.com/protomaps/PMTiles |
| Noto Sans glyphs, via protomaps/basemaps-assets | Label fonts (fonts/) | SIL Open Font License 1.1 (fonts/OFL.txt) | https://github.com/protomaps/basemaps-assets |
| shapely, numpy, mapbox-vector-tile, pmtiles (Python) | Build only; not shipped | BSD-3-Clause, BSD-3-Clause, MIT, BSD-3-Clause | PyPI |
| OpenStreetMap contributors | All v0.2 detail files: dist/ukraine-base, ukraine-front-detail, crimea-detail, levant-base, levant-detail (.pmtiles), zoom 8 to 13 | ODbL 1.0. These files are derived databases under the ODbL. The map shows "Map data from OpenStreetMap", linked to the copyright page, wherever they draw. | https://www.openstreetmap.org/copyright |
| Geofabrik extracts | OSM input: ukraine (replication timestamp 2026-12-04T21:21:30Z); israel-and-palestine, lebanon, syria (2026-12-05T21:22:02Z) | ODbL 1.0 (OpenStreetMap data) | https://download.geofabrik.de/ |
| OpenStreetMap contributors | All v0.3 detail files: dist/gulf-base, iran-detail, iraq-detail, gcc-detail, haiti-*, sudan-*, horn-*, myanmar-*, drc-*, russia-* (.pmtiles), zoom 8 to 13 | ODbL 1.0. Derived databases under the ODbL; the map shows "Map data from OpenStreetMap", linked to the copyright page, wherever they draw. | https://www.openstreetmap.org/copyright |
| OSM water polygons (osmdata.openstreetmap.de) | Sea in the v0.2 detail files | ODbL 1.0 (OpenStreetMap data) | https://osmdata.openstreetmap.de/data/water-polygons.html |
| Natural Earth ne_10m_land | Fill for four areas the Ukraine point-of-view countries file leaves unassigned (Golan with Shebaa, Abyei area, a Patagonian ice-field area, a Brazil/Uruguay area). Drawn as plain land, no owner implied; border lines unedited | Public domain | https://www.naturalearthdata.com/ |
| Wikidata | Coordinates and English labels of two city points missing from OSM: Khan Yunis (Q309348) and Rafah (Q172343), retrieved 2026-12-06T14:19Z | CC0 1.0 | https://www.wikidata.org/ |
| Verkhovna Rada of Ukraine, Resolution 1352-VIII (12 May 2016), current text | Official names for renamed settlements in Crimea | Official act | https://zakon.rada.gov.ua/laws/show/1352-19 |
| Law of Ukraine 317-VIII (9 April 2015) and the Ukrainian Institute of National Memory list of persons (Wayback copy of 2025-12-01; UINP states it is not exhaustive) | Street names withheld under the decommunisation law, by a reviewed drop list (build/v02/street_rule.py) | Official act / public list | https://zakon.rada.gov.ua/laws/show/317-19 |
| Planetiler | Building the v0.2 tile files; build only, not shipped | Apache-2.0 | https://github.com/onthegomap/planetiler |


## v0.2 data notes

- Labels in Ukraine are Ukraine's own names (OSM `name:uk`, romanised under Cabinet of Ministers Resolution 55 of 2010). In Crimea, the 2016 official names are applied. Whether Resolution 1352-VIII's second condition has legal effect is UNVERIFIED, so we state it here and not on the map.
- Labels in Israel, Gaza, Lebanon and Syria are OSM `name:en` only: no fallback, no transliteration, no renaming. Where OSM has no English name, there is no label. Coverage at build time: places 97.8 / 99.9 / 93.4 %, streets 88.4 / 75.8 / 55.4 % (Israel-Palestine / Lebanon / Syria).
- OSM in Gaza and parts of Lebanon and Syria may still show streets and buildings as they were before the current wars.
- No OpenStreetMap boundaries are drawn anywhere. All border lines come from Natural Earth's Ukraine point-of-view file.

## Showing credits in other viewers

Each OpenStreetMap-derived source in the v0.2 and v0.3 styles carries the same "Map data from OpenStreetMap" credit (5 sources in v0.2, 21 in v0.3), and both Natural Earth sources carry "Made with Natural Earth". This is deliberate: the credit must show wherever that data is drawn, and which source is on screen depends on where you are zoomed. MapLibre's own credit box removes the duplicates. If you use another viewer (for example a Leaflet bridge), remove duplicate credit strings before you show them, and keep one of each. Do not drop a credit entirely.
