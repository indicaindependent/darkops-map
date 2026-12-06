"""Ukrainian -> Latin romanisation per Cabinet of Ministers of Ukraine Resolution No. 55 of 27 Jan 2010
(as amended to 12 Jan 2016). Source: https://zakon.rada.gov.ua/go/55-2010-%D0%BF (read 2026-12-05).
Rules: position-dependent Є Ї Й Ю Я (initial vs other); "зг" -> "zgh"; soft sign and apostrophe dropped;
each letter rendered separately. Licence: MIT (this code)."""
import re
BASE = {'а':'a','б':'b','в':'v','г':'h','ґ':'g','д':'d','е':'e','ж':'zh','з':'z','и':'y','і':'i','к':'k','л':'l',
        'м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'kh','ц':'ts','ч':'ch','ш':'sh',
        'щ':'shch','ь':'','\u2019':'',"'":'','ʼ':''}
POS = {'є':('ye','ie'),'ї':('yi','i'),'й':('y','i'),'ю':('yu','iu'),'я':('ya','ia')}
LETTERS = set(BASE)|set(POS)
def _word(w):
    out=[]; i=0; started=False; n=len(w)
    while i<n:
        orig=w[i]; ch=orig.lower() if len(orig.lower())==1 else orig
        nxt=w[i+1].lower() if i+1<n and len(w[i+1].lower())==1 else ''
        if ch=='з' and nxt=='г': rep='zgh'; step=2
        elif ch in POS: rep=POS[ch][0 if not started else 1]; step=1
        elif ch in BASE: rep=BASE[ch]; step=1
        else: rep=orig; step=1
        if rep and orig!=ch and orig.isupper(): rep=rep[0].upper()+rep[1:]
        out.append(rep)
        if ch not in ("ь","'","\u2019","ʼ"): started = started or orig.isalpha()
        i+=step
    r=''.join(out)
    return r.upper() if len(w)>1 and w.isupper() else r
def romanize(s):
    # a word starts after any non-letter (space, hyphen, digit, punctuation)
    return re.sub(r"[^\W\d_]+(?:['\u2019ʼ][^\W\d_]+)*", lambda m:_word(m.group(0)), s)
