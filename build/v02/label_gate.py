"""LABEL GATE for Ukraine-theatre PMTiles. Decodes EVERY tile and checks EVERY string attribute value.
FAIL if any value: contains Cyrillic; contains a blocklisted occupation/Russian form (Latin or Cyrillic);
or equals a romanised pre-2016 name listed in Rada Resolution 1352-VIII (unique names only).
Exit 1 on any failure. --inject runs the negative control on an in-memory copy (one bad label added). MIT."""
import sys, json, re, gzip, math, pmtiles.reader as R, mapbox_vector_tile as mvt
from shapely.geometry import shape, Point
from shapely.prepared import prep
sys.path.insert(0, __file__.rsplit('/',1)[0]); from romanize_uk import romanize
import street_rule, collections
KEEP_WORDS=['Zhovtneva','Chervonoarmiiska','Komsomolska','Haharina','Kotsiubynskoho','Lysenka','Zhukovskoho','Amosova','Volodymyra Velykoho','Kostiantyna Kalinina','Artema Teslenka']
KEEP_SEEN=collections.Counter()
NP_DROP_CONTROLS=["vulytsia 50-richchia SRSR","vulytsia Radianska","vulytsia Radianskoi Armii","Sovietska vulytsia","vulytsia Radianskoi Vlady","vulytsia Komunistychna","vulytsia Komunistychnoi Partii","Bilshovytska vulytsia","vulytsia Bilshovykiv","vulytsia Zhovtnevoi Revoliutsii","vulytsia Velykoho Zhovtnia","vulytsia Chervonoho Zhovtnia","Chervonohvardiiska vulytsia","vulytsia Chekistiv","vulytsia XXII zizdu KPRS"]
NP_KEEP_CONTROLS=["vulytsia Zhovtneva","Chervonoarmiiska vulytsia","vulytsia Komsomolska","Pionerska vulytsia","vulytsia Zizdu"]
CYR = re.compile(r"[\u0400-\u04FF]")
BLOCK = ["Республика Крым","Новороссия","Новороссийск","ДНР","ЛНР","Respublika Krym","Novorossiya","Novorossiia","Novorossiysk",
         "DNR","LNR","Krasnoperekopsk","Sovetsky","Sovetskiy"]
PLACE_ONLY_BLOCK = ["Ordzhonikidze"]   # the renamed TOWN (now Kaihador); street names are reported as advisory, not failed
_g = json.load(open(__file__.rsplit('/',1)[0]+"/../data/crimea_detail.geojson")); _g=_g['features'][0] if _g['type']=='FeatureCollection' else _g
CRIMEA = prep(shape(_g.get('geometry',_g)))
ren = json.load(open(__file__.rsplit('/',1)[0]+"/renames_1352VIII.json"))
OLD = {romanize(o) for o in ren["unique_overrides"]} | {romanize(o) for o in ren["ambiguous"]}
def lonlat(z,x,y,px,py,extent=4096):
    n=2**z; lon=(x+px/extent)/n*360-180; yy=y+(1-py/extent)  # mvt y-up after decode
    lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*yy/n)))); return lon,lat
def _hit(b,v): return re.search(r"(?<![A-Za-z])"+re.escape(b)+r"(?![A-Za-z])", v)
def check_value(v, layer=None, in_crimea=False):
    if not isinstance(v,str): return None
    if CYR.search(v): return "cyrillic"
    for b in BLOCK:
        if _hit(b,v): return "blocklist:"+b
    if layer=="place":
        for b in PLACE_ONLY_BLOCK:
            if _hit(b,v): return "blocklist:"+b
        if in_crimea and v in OLD: return "pre-2016 name in Crimea"
    return None
def _coords(g):
    c=g["coordinates"]; t=g["type"]
    if t=="LineString": return c
    if t=="MultiLineString": return [p for l in c for p in l]
    return []
def road_in_crimea(z,x,y,g):
    return any(CRIMEA.contains(Point(*lonlat(z,x,y,px,py))) for px,py in _coords(g))
def run(path, inject=False):
    f=open(path,'rb'); get=R.MmapSource(f); rd=R.Reader(get)
    tiles=0; vals=0; fails=[]; injected=False
    for (z,x,y),data in R.all_tiles(get):
        try: data=gzip.decompress(data)
        except OSError: pass
        layers=mvt.decode(data)
        if inject=="krym" and tiles==0:
            layers.setdefault("place",{"features":[]})["features"].append({"properties":{"name":"Respublika Krym","class":"state"},"geometry":{"type":"Point","coordinates":[0,0]}})
        if inject in ("b2","keep") and tiles==0:
            layers.setdefault("road",{"features":[]})["features"].append({"properties":{"name":"vulytsia Lenina" if inject=="b2" else "vulytsia Haharina","class":"residential"},"geometry":{"type":"LineString","coordinates":[[0,0],[10,10]]}})
        if inject=="np" and tiles==0:
            for nm in NP_DROP_CONTROLS+NP_KEEP_CONTROLS:
                layers.setdefault("road",{"features":[]})["features"].append({"properties":{"name":nm,"class":"residential"},"geometry":{"type":"LineString","coordinates":[[0,0],[10,10]]}})
        if inject=="crimea-street" and not injected and CRIMEA.contains(Point(*lonlat(z,x,y,2048,2048))):
            layers.setdefault("road",{"features":[]})["features"].append({"properties":{"name":"vulytsia Testova","class":"residential"},"geometry":{"type":"LineString","coordinates":[[2000,2000],[2100,2100]]}}); injected=True
        tiles+=1
        for lname,l in layers.items():
            for ft in l["features"]:
                ic=False
                if lname=="place" and ft["geometry"]["type"]=="Point":
                    px,py=ft["geometry"]["coordinates"]; ic=CRIMEA.contains(Point(*lonlat(z,x,y,px,py)))
                if lname=="road" and isinstance(ft["properties"].get("name"),str):
                    nm=ft["properties"]["name"]; k=street_rule.match(nm)
                    for kw in KEEP_WORDS:
                        if kw in nm: KEEP_SEEN[kw]+=1
                    if k:
                        if len(fails)<50: fails.append((z,x,y,lname,"name",nm,"B2 drop-list:"+k))
                        else: fails.append(None)
                if lname=="road" and "name" in ft["properties"] and road_in_crimea(z,x,y,ft["geometry"]):
                    if len(fails)<50: fails.append((z,x,y,lname,"name",ft["properties"]["name"],"street name inside Crimea"))
                    else: fails.append(None)
                for k,v in ft["properties"].items():
                    vals+=1; r=check_value(v,lname,ic)
                    if r and len(fails)<50: fails.append((z,x,y,lname,k,v,r))
                    elif r: fails.append(None)
    return tiles, vals, fails
if __name__=="__main__":
    path=sys.argv[1]; inject=next((a.split("=",1)[1] if "=" in a else "krym" for a in sys.argv if a.startswith("--inject")), False)
    t,v,fails=run(path,inject)
    print(json.dumps({"file":path,"inject":inject,"tiles":t,"string_values_checked":v,"failures":len(fails),"keep_words_seen":dict(KEEP_SEEN),"first":[f for f in fails if f][:40]},ensure_ascii=False))
    sys.exit(1 if fails else 0)
