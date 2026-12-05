#!/usr/bin/env python3
"""Build darkops.pmtiles from Natural Earth (public domain).

Pipeline: download pinned Natural Earth GeoJSON -> clip and simplify per zoom ->
encode Mapbox Vector Tiles -> write one PMTiles archive (gzip tiles).
No API keys, no tile server, no paid services.

Usage: python build/build_tiles.py [--maxzoom 7] [--out dist/darkops.pmtiles]
"""
import argparse, gzip, json, math, os, sys, time, urllib.request
import numpy as np
from shapely.geometry import shape, box, mapping
from shapely.ops import transform
from shapely.strtree import STRtree
import mapbox_vector_tile
from pmtiles.tile import zxy_to_tileid, TileType, Compression
from pmtiles.writer import Writer

# Pinned Natural Earth commit (change deliberately, never float).
NE_COMMIT = "ca96624a56bd078437bca8184e78163e5039ad19"
NE_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{c}/geojson/{f}.geojson"
R = 6378137.0
MAXLAT = 85.0511287798

# layer name -> (Natural Earth file, min zoom, properties to keep)
LAYERS = {
    # Ukraine point-of-view countries: Crimea is shown as part of Ukraine (editorial choice, see README).
    "countries":   ("ne_10m_admin_0_countries_ukr", 0, ["NAME", "ISO_A3"]),
    "lakes":       ("ne_10m_lakes", 2, ["name", "scalerank"]),
    "rivers":      ("ne_10m_rivers_lake_centerlines", 3, ["name", "scalerank"]),
    "admin1_lines":("ne_10m_admin_1_states_provinces_lines", 4, []),
    "places":      ("ne_10m_populated_places_simple", 2, ["name", "scalerank", "pop_max", "adm0cap"]),
}

def fetch(name, cache):
    os.makedirs(cache, exist_ok=True)
    p = os.path.join(cache, name + ".geojson")
    if not os.path.exists(p):
        url = NE_URL.format(c=NE_COMMIT, f=name)
        print("download", url, file=sys.stderr)
        urllib.request.urlretrieve(url, p)
    return json.load(open(p, encoding="utf-8"))

def to_merc(x, y, z=None):
    x = np.asarray(x); y = np.clip(np.asarray(y), -MAXLAT, MAXLAT)
    return x * math.pi / 180 * R, R * np.log(np.tan(np.pi / 4 + np.radians(y) / 2))

def tile_bounds(z, x, y):
    n = 2 ** z; size = 2 * math.pi * R / n; o = math.pi * R
    return (-o + x * size, o - (y + 1) * size, -o + (x + 1) * size, o - y * size)

def simplify_tol(z):
    # metres per pixel at this zoom (256 px tiles), simplify to ~0.6 px
    return (2 * math.pi * R / (256 * 2 ** z)) * 0.6

def place_minzoom(p):
    sr = p.get("scalerank", 10) or 10
    return 2 if p.get("adm0cap") else max(2, min(8, int(sr) - 1))

def keep_feature(layer, props, z):
    sr = props.get("scalerank")
    if layer == "rivers" and sr is not None and sr > z + 2: return False
    if layer == "lakes" and sr is not None and sr > z + 3: return False
    if layer == "places" and place_minzoom(props) > z: return False
    if layer == "country_labels" and (props.get("min_label") or 5) > z + 2: return False
    return True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maxzoom", type=int, default=7)
    ap.add_argument("--out", default="dist/darkops.pmtiles")
    ap.add_argument("--cache", default=".cache/naturalearth")
    a = ap.parse_args()
    t0 = time.time()
    data = {}
    for lname, (fname, minz, keep) in LAYERS.items():
        gj = fetch(fname, a.cache)
        feats = []
        for f in gj["features"]:
            if not f.get("geometry"): continue
            g = transform(to_merc, shape(f["geometry"]))
            if g.is_empty: continue
            if not g.is_valid: g = g.buffer(0)
            props = {k.lower(): f["properties"].get(k) for k in keep if f["properties"].get(k) is not None}
            feats.append((g, props))
        data[lname] = (feats, STRtree([g for g, _ in feats]), minz)
        print(lname, len(feats), "features", file=sys.stderr)
    # country label points from Natural Earth's own label anchors (one label per country, not per tile piece)
    from shapely.geometry import Point
    gj = fetch(LAYERS["countries"][0], a.cache); lab = []
    for f in gj["features"]:
        p = f["properties"]
        if p.get("LABEL_X") is None: continue
        g = transform(to_merc, Point(p["LABEL_X"], p["LABEL_Y"]))
        lab.append((g, {"name": p.get("NAME"), "min_label": p.get("MIN_LABEL", 5)}))
    data["country_labels"] = (lab, STRtree([g for g, _ in lab]), 1)
    LAYERS["country_labels"] = (LAYERS["countries"][0], 1, ["name", "min_label"])
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    n_tiles = 0
    with open(a.out, "wb") as fh:
        w = Writer(fh)
        entries = []
        for z in range(0, a.maxzoom + 1):
            tol = simplify_tol(z); n = 2 ** z
            for x in range(n):
                for y in range(n):
                    b = tile_bounds(z, x, y); buf = (b[2] - b[0]) * 8 / 256
                    clipbox = box(b[0] - buf, b[1] - buf, b[2] + buf, b[3] + buf)
                    layers = []
                    for lname, (feats, tree, minz) in data.items():
                        if z < minz: continue
                        out = []
                        for i in tree.query(clipbox):
                            g, props = feats[i]
                            if not keep_feature(lname, props, z): continue
                            gc = g.intersection(clipbox) if g.geom_type != "Point" else g
                            if gc.is_empty: continue
                            if gc.geom_type != "Point": gc = gc.simplify(tol, preserve_topology=True)
                            if gc.is_empty: continue
                            out.append({"geometry": gc.wkb, "properties": props})
                        if out: layers.append({"name": lname, "features": out})
                    if not layers: continue
                    mvt = mapbox_vector_tile.encode(layers, default_options={"quantize_bounds": b, "extents": 4096, "y_coord_down": False})
                    entries.append((zxy_to_tileid(z, x, y), gzip.compress(mvt, 9)))
            print("zoom", z, "done", len(entries), "tiles so far", round(time.time() - t0, 1), "s", file=sys.stderr)
        for tid, blob in sorted(entries): w.write_tile(tid, blob)
        n_tiles = len(entries)
        header = {"tile_type": TileType.MVT, "tile_compression": Compression.GZIP,
                  "min_zoom": 0, "max_zoom": a.maxzoom,
                  "min_lon_e7": -1800000000, "min_lat_e7": -850000000, "max_lon_e7": 1800000000, "max_lat_e7": 850000000,
                  "center_zoom": 2, "center_lon_e7": 300000000, "center_lat_e7": 300000000}
        meta = {"name": "darkops-map", "attribution": "Made with Natural Earth",
                "description": "Dark Ops basemap built from Natural Earth (public domain)",
                "vector_layers": [{"id": k, "fields": {p.lower(): "String" for p in v[2]}, "minzoom": v[1], "maxzoom": a.maxzoom} for k, v in LAYERS.items()]}
        w.finalize(header, meta)
    print("wrote", a.out, n_tiles, "tiles", os.path.getsize(a.out), "bytes", round(time.time() - t0, 1), "s", file=sys.stderr)

if __name__ == "__main__":
    main()
