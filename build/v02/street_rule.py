"""B2 street-name drop rule: the Cartographer's REVIEWED DROP LIST (ruling fa51d3a3, 2026-12-06, under Pete's
"go with your recommendations", 19:01 ET 2026-12-05). Every street name is KEPT by default. A name is dropped only when a
listed surname word appears and every other word is a street-type word, a number/ordinal, an initial, a title (5a only), or
one of that person's own given names (5a: from the UINP entry; 5b: the explicit list in the ruling). MIT."""
import json, re, sys
here=__file__.rsplit('/',1)[0]; sys.path.insert(0,here); from romanize_uk import romanize
A5 = """Lenina Kirova Chapaieva Frunze Sverdlova Marksa Enhelsa Kuibysheva Shchorsa Petrovskoho Parkhomenka Dzerzhynskoho Krupskoi
Ordzhonikidze Kotovskoho Vorovskoho Telmana Liuksemburh Tsetkin Voikova Budonnoho Libknekhta Dymytrova Lunacharskoho Menzhynskoho
Volodarskoho Voroshylova Bliukhera Urytskoho Lazo Postysheva Krasina Kosiora Tukhachevskoho Uborevycha Podvoiskoho Manuilskoho
Shaumiana Dzhaparidze Fioletova Azina Kvirinha Toreza Toliatti Hotvalda Zhdanova Biednoho Dundycha Fedka Bozhenka Furmanova
Haidara Halana Hamarnyka Zhloby Dybenka Kedrova Olminskoho Babushkina Semashka Baumana Chycherina Karbysheva Papanina Liadova
Barbiusa""".split()
# 5a entries with an explicit qualifier set in the ruling (still 5a-strength: bare or the named form)
A5_EXPLICIT = {"Ulianova": {"Volodymyra"}, "Vasylevskoi": {"Vandy"}}
B5 = {"Kalinina":{"Mykhaila"}, "Artema":set(), "Ostrovskoho":{"Mykoly"}, "Kosmodemianskoi":{"Zoi","Zoy"},
      "Morozova":{"Pavlyka","Pavla","Pavlika","Pavlik"}, "Korchahina":{"Pavla"}, "Stakhanova":{"Oleksiia"}, "Zhukova":{"Marshala","Heorhiia"},
      "Yaroslavskoho":{"Omeliana"}}
B5_REQUIRES_QUALIFIER = {"Morozova", "Zhukova"}   # "Pavlyka or Pavla only", "Marshala or Heorhiia only": bare stays
TITLES = {"Marshala","Henerala","Akademika","Komandarma","Komdyva","Komisara","Admirala","Tovarysha"}
STREET = set("""vulytsia provulok prospekt bulvar ploshcha proizd uzviz shose naberezhna tupyk alleia maidan kvartal mikroraion
liniia spusk skver park zavulok shliakh doroha vul prov prosp pl bulv
vizd vulytsi ulytsa ulytsia ulitsa pereulok proezd ploshchad tupik""".split())
ORD = set("""Pershyi Druhyi Tretii Chetvertyi Piatyi Shostyi Somyi Vosmyi Deviatyi Desiatyi Persha Druha Tretia""".split())
def _given_forms(g):
    """Nominative, genitive and dative of a Ukrainian given name (street names use genitive, some use dative)."""
    f={g}; stems={g}
    # vowel alternation in the last syllable: Яків -> Якова, Федір -> Федора
    if len(g)>2 and g[-2]=='і' and g[-1] in 'бвгґджзклмнпрстфхцчшщ': stems|={g[:-2]+'о'+g[-1], g[:-2]+'е'+g[-1]}
    if g.endswith('ія'): f|={g[:-1]+'ї'}
    elif g.endswith('а'): f|={g[:-1]+'и', g[:-1]+'і'}
    elif g.endswith('о'): f|={g[:-1]+'а', g[:-1]+'ові', g[:-1]+'у'}
    elif g.endswith('ій'): f|={g[:-2]+'ія', g[:-2]+'ію', g[:-2]+'ієві'}
    elif g.endswith('ь'): f|={g[:-1]+'я', g[:-1]+'ю', g[:-1]+'еві'}
    elif g[-1:] and g[-1] in 'бвгґджзклмнпрстфхцчшщ':
        for st in stems: f|={st+'а', st+'у', st+'ові'}
    return {romanize(x) for x in f}
def _uinp_given():
    import banned_streets as B
    out={}
    for e in json.load(open(here+'/uinp_persons.json'))['entries']:
        head=e.split('(')[0].split()
        if len(head)<2: continue
        given=head[1].rstrip('.')
        gf=_given_forms(given) if len(given)>1 else set()
        for s in B.surnames(e):
            for f in B.forms(s): out.setdefault(romanize(f),set()).update(gf)
    return out
GIVEN=_uinp_given()
A5_QUAL={w:(GIVEN.get(w,set())|TITLES) for w in A5}
for w,q in A5_EXPLICIT.items(): A5_QUAL[w]=set(q)
# Documented spelling variants of a UINP given name (the UINP spelling stays; the variant is added). Each is reported.
GIVEN_VARIANTS = {"Hotvalda": "Клемент"}   # UINP "Готвальд Климент"; streets use Клемент (Czech: Klement)
for w,g in GIVEN_VARIANTS.items(): A5_QUAL[w] |= _given_forms(g)
NP_WORDS = {"srsr","radianska","radianskoi","sovietska","komunistychna","komunistychnoi","bilshovytska","bilshovykiv",
            "chervonohvardiiska","chekistiv"}
NP_PHRASES = [("zhovtnevoi","revoliutsii"),("velykoho","zhovtnia"),("chervonoho","zhovtnia")]   # 'Radianskoi Vlady' is covered by 'radianskoi'
CONGRESS_CTX = re.compile(r"^(?:[IVXLC]+|\d+(?:-\w+)?|kprs|kp\(b\)u|kpu|partii)$", re.I)
def match_nonperson(toks):
    # ruling cd642145: a hyphenated compound counts as its parts ("Chekistiv-Haino")
    low=[p.lower() for t in toks for p in t.split('-') if p]
    for w in low:
        if w in NP_WORDS: return w
    for a,b in NP_PHRASES:
        for i in range(len(low)-1):
            if low[i]==a and low[i+1]==b: return a+" "+b
    if "zizdu" in low and any(CONGRESS_CTX.match(t) for t in toks if t.lower()!="zizdu"): return "zizdu+congress"
    return None
TOK=re.compile(r"[\w'’ʼ\-\.]+", re.U)
def _generic(t):
    tl=t.lower().rstrip('.')
    return tl in STREET or any(ch.isdigit() for ch in t) or t in ORD or re.fullmatch(r"[A-Z][a-z]{0,2}\.", t) is not None
def match(name):
    """Return the pattern key that drops this name, or None (keep)."""
    if not name: return None
    toks=TOK.findall(name)
    np_=match_nonperson(toks)
    if np_: return "5d:"+np_
    for key,qual,need in ([(w,A5_QUAL[w],False) for w in A5_QUAL] + [(w,q,w in B5_REQUIRES_QUALIFIER) for w,q in B5.items()]):
        if key not in toks: continue
        rest=[t for t in toks if t!=key and not _generic(t)]
        ql={q.lower() for q in qual}   # ruling cd642145: titles (and qualifiers) match case-insensitively
        if all(t.lower() in ql for t in rest) and (not need or any(t.lower() in ql for t in rest)):
            return key
    return None

def blockers(name):
    """For a name that contains a drop word but is NOT dropped: the tokens that kept it up."""
    if not name or match(name): return None
    toks=TOK.findall(name)
    for key,qual in list(A5_QUAL.items())+list(B5.items()):
        if key in toks:
            ql={q.lower() for q in qual}
            return key,[t for t in toks if t!=key and not _generic(t) and t.lower() not in ql]
    return None
