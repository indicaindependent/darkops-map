"""Generic theatre label preprocessing, same rules as the approved Levant L1-L5. MIT.
dk_name = OSM name:en verbatim; else the local name verbatim ONLY if it is Latin-script (v2); no transliteration, no renames.
Script gate: a name:en containing any LETTER that is not Latin (Unicode name not starting LATIN; modifier letters Lm allowed,
e.g. transliteration marks) is rejected and counted. Usage: OUT.pbf IN1.pbf [IN2.pbf ...]"""
import sys, os, json, collections, unicodedata, osmium
BUMP = os.environ.get("DK_BUMP") == "1"  # fast path: emit an OSC change file, version+1, applied by the osmium CLI
out, ins = sys.argv[1], sys.argv[2:]
def nonlatin(s):
    for ch in s:
        cat = unicodedata.category(ch)
        if cat.startswith('L') and cat != 'Lm' and not unicodedata.name(ch, '').startswith('LATIN'): return True
    return False
stats = collections.Counter()
class H(osmium.SimpleHandler):
    def __init__(self, w): super().__init__(); self.w = w
    def _f(self, o):
        stats["objects"] += 1
        t = {k: v for k, v in o.tags if k != "dk_name"}
        en = t.get("name:en"); nm = t.get("name")
        if en:
            stats["with_en"] += 1
            if nonlatin(en): stats["rejected_nonlatin_letters"] += 1
            else: t["dk_name"] = en; stats["labelled"] += 1; stats["labelled_from_name_en"] += 1
        # v2 (2026-12-06): where name:en is absent or rejected, use the local `name` ONLY if it is already Latin-script
        # (Haiti, South Sudan, Somalia, DR Congo). No transliteration, no renames: the local name verbatim, or nothing.
        if "dk_name" not in t and nm and any(c.isalpha() for c in nm) and not nonlatin(nm):
            t["dk_name"] = nm; stats["labelled"] += 1; stats["labelled_from_latin_name"] += 1
        return o.replace(tags=t, version=o.version + 1) if BUMP else o.replace(tags=t)
    def node(self, n): self.w.add_node(self._f(n))
    def way(self, w): self.w.add_way(self._f(w))
    def relation(self, r): self.w.add_relation(self._f(r))
mr = osmium.MergeInputReader()
for f in ins: mr.add_file(f)
w = osmium.SimpleWriter(out, overwrite=True); mr.apply(H(w), simplify=True); w.close()
print(json.dumps(dict(stats)))
