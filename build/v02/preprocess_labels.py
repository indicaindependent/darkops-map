"""Write dk_name = romanised name:uk onto OSM objects; the tile profile reads ONLY dk_name for labels.
Rules (Ukraine theatre):
 1. No name:uk -> no label.
 4. (B1, Pete via the Cartographer 2026-12-06) Streets (ways with highway=*) with ANY node inside the Crimea polygon -> no label;
    the geometry stays.
 2. name:uk containing letters Ukrainian does not use (ы ъ э ё) -> mis-tagged Russian/other -> no label.
 3. Places (nodes) inside the Crimea polygon whose name:uk is a pre-2016 name in Rada Resolution 1352-VIII:
    decided PER NODE by build/raion_decisions.json (OSM raion containment vs the raion named in the resolution entry).
    One matching entry -> that entry's new name. No match -> no label (it is a different settlement that shares an
    old name; the name-based gate cannot tell it apart, so we leave it blank rather than whitelist it).
Licence: MIT."""
import sys, json, osmium
from shapely.geometry import shape, Point
from shapely.prepared import prep
here = __file__.rsplit('/',1)[0]; sys.path.insert(0, here); from romanize_uk import romanize
import street_rule, collections
B2=collections.Counter(); BLK=collections.Counter()
src, dst, crimea_path = sys.argv[1], sys.argv[2], sys.argv[3]
ren = json.load(open(here+"/renames_1352VIII.json")); UNIQ = ren["unique_overrides"]; AMB = set(ren["ambiguous"])
DEC = json.load(open(here+"/raion_decisions.json"))["decisions"]
g = json.load(open(crimea_path)); g = g['features'][0] if g['type']=='FeatureCollection' else g
CRIMEA = prep(shape(g.get('geometry', g))); BOX = shape(g.get('geometry', g)).bounds
NOT_UK = set("ыъэёЫЪЭЁ")
stats = {"crimea_street_names_dropped":0, "objects":0,"with_uk":0,"labelled":0,"rejected_non_uk_letters":0,"renamed_1352":0,"suppressed_ambiguous_1352":0,"romanize_errors":0}
renamed=[]
def in_crimea(o):
    if not isinstance(o, osmium.osm.Node) or not o.location.valid(): return False
    x,y = o.location.lon, o.location.lat
    return BOX[0]<=x<=BOX[2] and BOX[1]<=y<=BOX[3] and CRIMEA.contains(Point(x,y))
def way_in_crimea(w):
    for n in w.nodes:
        if n.location.valid():
            x,y=n.location.lon,n.location.lat
            if BOX[0]<=x<=BOX[2] and BOX[1]<=y<=BOX[3] and CRIMEA.contains(Point(x,y)): return True
    return False
import os
VAR = json.load(open(here+"/variant_overrides.json"))["overrides"] if os.path.exists(here+"/variant_overrides.json") else {}
def fix(o):
    stats["objects"] += 1
    uk = o.tags.get("name:uk")
    if isinstance(o, osmium.osm.Node) and ("n%d" % o.id) in VAR and o.tags.get("place"):
        new = VAR["n%d" % o.id]; renamed.append((uk or "(no name:uk)", new)); stats["renamed_1352_variant"] = stats.get("renamed_1352_variant",0)+1
        t = dict(o.tags); t["dk_name"] = romanize(new); stats["labelled"] += 1
        return o.replace(tags=t)
    if not uk: return o
    stats["with_uk"] += 1
    if set(uk) & NOT_UK: stats["rejected_non_uk_letters"] += 1; return o
    if isinstance(o, osmium.osm.Way) and o.tags.get("highway") and way_in_crimea(o):
        stats["crimea_street_names_dropped"] += 1; return o
    if o.tags.get("place") and (uk in UNIQ or uk in AMB) and in_crimea(o):
        v = DEC.get("n%d" % o.id, "undecided")
        if not v.startswith("match:"): stats["suppressed_ambiguous_1352"] += 1; renamed.append((uk, v)); return o
        renamed.append((uk, v[6:])); uk = v[6:]; stats["renamed_1352"] += 1
    try: r = romanize(uk)
    except Exception: stats["romanize_errors"] += 1; return o
    if o.tags.get("highway"):
        k = street_rule.match(r)
        if k: B2[k] += 1; stats["b2_street_names_dropped"] = stats.get("b2_street_names_dropped",0)+1; return o
        b = street_rule.blockers(r)
        if b: BLK[b[0]+" | "+" ".join(b[1])] += 1
    t = dict(o.tags); t["dk_name"] = r; stats["labelled"] += 1
    return o.replace(tags=t)
w = osmium.SimpleWriter(dst, overwrite=True)
for o in osmium.FileProcessor(src).with_locations(): w.add(fix(o))
w.close()
stats["renamed_list"]=renamed; stats["b2_by_pattern"]=dict(B2.most_common()); json.dump(dict(BLK.most_common()), open(here+"/../logs/b2_blockers.json","w"), ensure_ascii=False, indent=0); print(json.dumps(stats, ensure_ascii=False))
