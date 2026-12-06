"""Levant gate (L3 + layer check), plus the L4 report from the tiles themselves. Decodes every tile, checks every string value.
Fails on: any Hebrew (U+0590-05FF) or Arabic (U+0600-06FF, U+0750-077F, U+08A0-08FF, U+FB50-FDFF, U+FE70-FEFF) character;
any layer outside water/waterway/urban/road/rail/place (so no boundary layer can slip in).
--inject=hebrew | --inject=arabic | --inject=boundary : negative controls on an in-memory copy. MIT."""
import sys, gzip, json, re, collections
import pmtiles.reader as R, mapbox_vector_tile as mvt
BAD = re.compile(r"[\u0590-\u05FF\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
OK_LAYERS = {"water","waterway","urban","road","rail","place"}
L4 = ["persian gulf","arabian gulf","abu musa","tunb","kurdistan","occupied","daesh","isis","islamic state","houthi","ansar allah","hezbollah","martyr","liberated","zionist","israel"]
def run(path, inject=None):
    tiles=vals=0; fails=[]; l4=collections.Counter(); layers_seen=collections.Counter()
    for (z,x,y),d in R.all_tiles(R.MmapSource(open(path,'rb'))):
        try: d=gzip.decompress(d)
        except OSError: pass
        L=mvt.decode(d)
        if tiles==0 and inject:
            if inject=="hebrew": L.setdefault("place",{"features":[]})["features"].append({"properties":{"name":"ירושלים"},"geometry":{"type":"Point","coordinates":[0,0]}})
            if inject=="arabic": L.setdefault("road",{"features":[]})["features"].append({"properties":{"name":"شارع"},"geometry":{"type":"LineString","coordinates":[[0,0],[9,9]]}})
            if inject=="boundary": L["boundary"]={"features":[{"properties":{},"geometry":{"type":"LineString","coordinates":[[0,0],[9,9]]}}]}
        tiles+=1
        for ln,l in L.items():
            layers_seen[ln]+=len(l["features"])
            if ln not in OK_LAYERS: fails.append((z,x,y,ln,"","","layer not allowed"))
            for ft in l["features"]:
                for k,v in ft["properties"].items():
                    if not isinstance(v,str): continue
                    vals+=1
                    if BAD.search(v): fails.append((z,x,y,ln,k,v,"Hebrew/Arabic script"))
                    if k=="name" and ln in ("place","road") and z in (11,13):
                        lo=v.lower()
                        for t in L4:
                            if t in lo: l4[f"{t} | {v}"]+=1
    return tiles,vals,fails,l4,layers_seen
if __name__=="__main__":
    p=sys.argv[1]; inj=next((a.split("=",1)[1] for a in sys.argv if a.startswith("--inject=")),None)
    t,v,f,l4,ls=run(p,inj)
    print(json.dumps({"file":p,"inject":inj,"tiles":t,"string_values_checked":v,"failures":len(f),"first":f[:10],"layers":dict(ls),"l4_hits_z11_z13":dict(l4.most_common())},ensure_ascii=False))
    sys.exit(1 if f else 0)
