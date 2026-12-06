"""Generic gate: decode every tile; FAIL on any non-Latin letter (Lm allowed) in any string, or on any layer outside
water/waterway/urban/road/rail/place. --inject=<script> adds one bad label (negative control). MIT."""
import sys, gzip, json, unicodedata
import pmtiles.reader as R, mapbox_vector_tile as mvt
OK = {"water","waterway","urban","road","rail","place"}
BAD = {"cyrillic":"Москва","arabic":"شارع","burmese":"ရန်ကုန်","geez":"አዲስ","boundary":None}
def nonlatin(s):
    return any(unicodedata.category(c).startswith('L') and unicodedata.category(c)!='Lm' and not unicodedata.name(c,'').startswith('LATIN') for c in s)
def run(p, inj=None):
    t=v=0; fails=[]
    for (z,x,y),d in R.all_tiles(R.MmapSource(open(p,'rb'))):
        try: d=gzip.decompress(d)
        except OSError: pass
        L=mvt.decode(d)
        if t==0 and inj:
            if inj=="boundary": L["boundary"]={"features":[{"properties":{},"geometry":{"type":"LineString","coordinates":[[0,0],[9,9]]}}]}
            else: L.setdefault("place",{"features":[]})["features"].append({"properties":{"name":BAD[inj]},"geometry":{"type":"Point","coordinates":[0,0]}})
        t+=1
        for ln,l in L.items():
            if ln not in OK: fails.append([z,x,y,ln,"layer not allowed"])
            for ft in l["features"]:
                for k,s in ft["properties"].items():
                    if isinstance(s,str):
                        v+=1
                        if nonlatin(s): fails.append([z,x,y,ln,s,"non-Latin letters"])
    return t,v,fails
if __name__=="__main__":
    inj=next((a.split("=",1)[1] for a in sys.argv if a.startswith("--inject=")),None)
    t,v,f=run(sys.argv[1],inj); print(json.dumps({"file":sys.argv[1],"inject":inj,"tiles":t,"strings":v,"failures":len(f),"first":f[:5]},ensure_ascii=False)); sys.exit(1 if f else 0)
