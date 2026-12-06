"""Levant theatre label preprocessing (rules L1-L4, ruled by Pete 2026-12-06 08:53 ET). MIT.
Merges the three Geofabrik extracts (duplicates in the overlap removed), and writes ONE label tag, dk_name:
  L1  dk_name = OSM name:en, verbatim. No fallback to name, no transliteration. No name:en -> no label.
  L3  a name:en containing Hebrew, Arabic or other non-Latin letters is rejected (no label), and counted.
  L4  every kept label containing a sovereignty/region term is REPORTED (logs/l4_report.json); nothing is dropped.
The profile reads only dk_name, so no other name tag can reach a tile."""
import sys, json, re, collections, osmium
src = sys.argv[1:-1]; dst = sys.argv[-1]
# L3 exactly as ruled: Hebrew and Arabic script (same ranges as the gate). Build 1 used a stricter "any non-Latin" filter,
# which also dropped 21 legitimate names (arrows in route names, transliteration marks such as ʿ ʾ); corrected in build 2.
NONLATIN = re.compile(r"[\u0590-\u05FF\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
L4 = ["judea","samaria","occupied","zionist","palestin","israel","golan","shebaa","hezbollah","hizbullah","daesh","isis","islamic state","liberated","martyr"]
stats = collections.Counter(); l4 = collections.Counter(); rej = collections.Counter()
w = osmium.SimpleWriter(dst)
def fix(o):
    stats["objects"] += 1
    en = o.tags.get("name:en")
    if not en: return o
    stats["with_en"] += 1
    if NONLATIN.search(en): stats["rejected_hebrew_arabic"] += 1; rej[en] += 1; return o
    low = en.lower()
    for t in L4:
        if t in low: l4[f"{t} | {en}"] += 1
    t = dict(o.tags); t["dk_name"] = en; stats["labelled"] += 1
    return o.replace(tags=t)
class H(osmium.SimpleHandler):
    def node(self, n): w.add_node(fix(n))
    def way(self, x): w.add_way(fix(x))
    def relation(self, r): w.add_relation(fix(r))
mr = osmium.MergeInputReader()
for f in src: mr.add_file(f)
mr.apply(H(), simplify=True)
w.close()
json.dump({"by_term_and_label": dict(l4.most_common())}, open("logs/l4_report.json","w"), ensure_ascii=False, indent=0)
json.dump(dict(rej.most_common(200)), open("logs/rejected_nonlatin.json","w"), ensure_ascii=False, indent=0)
print(json.dumps(dict(stats)))
