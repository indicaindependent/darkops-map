"""Check C: for Crimea place nodes whose name:uk is a 1352-VIII old name, find the OSM raion (admin_level 6)
containing them and compare with the raion/council named in the resolution entry. MIT."""
import json, re, sys, osmium
from shapely import wkb
from shapely.geometry import shape, Point
from shapely.prepared import prep
ren=json.load(open('build/renames_1352VIII.json')); OLD={p['old'] for p in ren['pairs']}
g=json.load(open('data/crimea_detail.geojson')); g=g['features'][0] if g['type']=='FeatureCollection' else g
CR=shape(g.get('geometry',g)); PC=prep(CR); x0,y0,x1,y1=CR.bounds
fab=osmium.geom.WKBFactory(); areas=[]; places=[]
class H(osmium.SimpleHandler):
    def node(self,n):
        t=n.tags; uk=t.get('name:uk')
        if t.get('place') and uk in OLD and n.location.valid():
            p=Point(n.location.lon,n.location.lat)
            if PC.contains(p): places.append({"osm":"n%d"%n.id,"uk":uk,"place":t.get('place'),"lon":round(p.x,4),"lat":round(p.y,4)})
    def area(self,a):
        t=a.tags
        if t.get('boundary')=='administrative' and t.get('admin_level') in ('6',):
            try: geom=wkb.loads(fab.create_multipolygon(a),hex=True)
            except Exception: return
            b=geom.bounds
            if b[2]<x0 or b[0]>x1 or b[3]<y0 or b[1]>y1: return
            areas.append((t.get('name:uk') or '',t.get('name') or '',prep(geom),geom))
H().apply_file(sys.argv[1],locations=True,idx='flex_mem')
def stem(s):
    s=s.lower().replace('’',"'")
    for w in ('район','районна','міська','рада','округ','городской','муниципальный','городской округ','сільська','селищна'): s=s.replace(w,' ')
    s=re.sub(r"(ського|ській|ський|ська|ське|ский|ская|ського|ькі|ий|ая)\b"," ",s); return s.strip()[:6]
out=[]
for p in places:
    pt=Point(p['lon'],p['lat']); r=[a for a in areas if a[2].contains(pt)]
    p['osm_raion']=[(a[0],a[1]) for a in r]
    cands=[q for q in ren['pairs'] if q['old']==p['uk']]
    rs={stem(a[0] or a[1]) for a in r}|{stem(a[1]) for a in r}
    p['candidates']=[{"new":q['new'],"context":q['context'],"match":any(s and s in q['context'].lower().replace('’',"'") for s in rs)} for q in cands]
    m=[c for c in p['candidates'] if c['match']]
    p['verdict']="match:"+m[0]['new'] if len(m)==1 else ("no-match" if not m else "multi-match")
    out.append(p)
json.dump({"n_raion_areas":len(areas),"raions":sorted({(a[0],a[1]) for a in areas}),"places":out},open('logs/raion_check.json','w'),ensure_ascii=False,indent=1)
import collections; print(len(areas),"raion areas;",len(out),"places;",collections.Counter(p['verdict'].split(':')[0] for p in out))
