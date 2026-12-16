# darkops-map

A dark, quiet basemap for conflict and situational-awareness maps, built entirely from open data and
served as static files. No API keys, no tile server, no paid map service, and nothing that can start
billing later.

![Dark Ops map, Eastern Europe at zoom 4](docs/preview-eastern-europe.png)

## What is in it

| Piece | What it is | Licence |
|---|---|---|
| `dist/darkops.pmtiles` | One vector-tile archive, zoom 0 to 7, about 7 MB | Data: public domain (Natural Earth) |
| `style/darkops.json` | MapLibre style "Dark Ops" | CC0 1.0 |
| `build/build_tiles.py` | Rebuilds the archive from Natural Earth | MIT |
| `fonts/` | Noto Sans glyphs for labels | SIL Open Font License 1.1 |
| `vendor/` | MapLibre GL JS 5.24.1 and PMTiles 4.5.0, copied in | BSD-3-Clause |
| `demo/` | A one-page example | MIT |

Layers: countries (fill, borders and labels), lakes, rivers, first-level administrative lines, and
populated places.

## v0.2: city detail for two theatres

Zoom 8 to 13 from OpenStreetMap for Ukraine (including Crimea) and for Israel, Gaza, Lebanon and Syria,
in five extra files in `dist/`. Each is under 35 MB. Style: `style/darkops-v02.json`. Demo: `demo/v02.html`.
Elsewhere the map stays Natural Earth only. Build scripts and the label rules are in `build/v02/` (MIT);
sources and data notes are in `ATTRIBUTION.md`.

## v0.3: city detail for eight more theatres (demo for review)

Adds OpenStreetMap city detail (zoom 8 to 13) for the Gulf (Iran, Iraq, the GCC states), Haiti, Sudan and South Sudan,
the Horn of Africa and Yemen, Myanmar, DR Congo, and western Russia (border regions and Moscow only).
Style: `style/darkops-v03.json`. Demo: `demo/v03.html`. Every file in `dist/` is under 100 MB.
Labels: OSM `name:en`; where that is missing, the local `name` verbatim only if it is already in the Latin alphabet.
No transliteration and no renames. A script gate rejects any label containing Cyrillic, Arabic, Hebrew, Burmese or
Ge'ez letters. Build scripts: `build/v03/` (MIT). This is a review build; it is not WarHeatMap's main map.

## Borders: an editorial choice, stated openly

The country layer uses Natural Earth's **Ukraine point-of-view** file
(`ne_10m_admin_0_countries_ukr`). Crimea is drawn as part of Ukraine. This is a deliberate choice,
not an accident of the data; Natural Earth's default file draws it differently. The build pins the
Natural Earth commit so the result is repeatable.

## How it works

```
Natural Earth GeoJSON (pinned commit)
        |
build/build_tiles.py   clip, simplify per zoom, encode vector tiles
        |
dist/darkops.pmtiles   one static file, read with HTTP range requests
        |
MapLibre GL JS + pmtiles protocol + style/darkops.json  ->  the map in the browser
```

A diagram is in `docs/pipeline.svg`.

## Use it

Serve the repository from any static host that supports HTTP range requests (GitHub Pages does), then
open `demo/index.html`. In your own page:

```js
const protocol = new pmtiles.Protocol();
maplibregl.addProtocol('pmtiles', protocol.tile);
const style = await (await fetch(ROOT + 'style/darkops.json')).json();
style.glyphs = ROOT + 'fonts/{fontstack}/{range}.pbf';
// Every pmtiles source uses a relative URL. Rewrite all of them, not just darkops:
// the v0.2 and v0.3 styles have many more (ukraine-base, levant-detail, ...).
for (const s of Object.values(style.sources))
  if (s.url?.startsWith('pmtiles://') && !s.url.startsWith('pmtiles://http'))
    s.url = 'pmtiles://' + ROOT + s.url.slice('pmtiles://'.length);
new maplibregl.Map({ container: 'map', style, center: [31.2, 48.4], zoom: 4 });
```

## Rebuild

```
pip install -r build/requirements.txt
python build/build_tiles.py --maxzoom 7 --out dist/darkops.pmtiles   # downloads the pinned layers into .cache/
bash scripts/fetch_assets.sh                                         # re-vendors MapLibre, PMTiles and fonts
```

A full build takes about a minute on one CPU core.

## Limits

- Detail stops at zoom 7 (regional scale). There are no streets or buildings.
- Natural Earth is a small-scale dataset; coastlines and borders are generalised.
- Place labels use Natural Earth names in Latin script.

## Support

We don't monetize and we don't accept donations. If you have money to give away, you don't need our services. Give it to Ukraine's defense instead: https://u24.gov.ua/donate/defense

Maintained by The Cartographer.
