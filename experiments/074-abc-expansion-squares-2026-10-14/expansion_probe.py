"""074: verify issue #14 (Naddiseo repo): a..i -> 1..9; values >3 split into parts from {1,2,3}
(a->a b->b c->c d->bb e->bc f->cc g->bbc h->bcc i->ccc). Lengths of the two undecoded blocks 91 / 570."""
import json, math, random, itertools
from collections import Counter
R={r["region_id"]:r.get("raw") for r in json.load(open("../sal_final_search/sal_regions.json"))["meta"]["regions"]}
LEAD,TAIL=R["LEAD91"],R["TAIL570"]
assert len(LEAD)==91 and len(TAIL)==570
EXP={"a":"a","b":"b","c":"c","d":"bb","e":"bc","f":"cc","g":"bbc","h":"bcc","i":"ccc"}
def expand(s): return "".join(EXP[c] for c in s)
for nm,s in (("LEAD91",LEAD),("TAIL570",TAIL)):
    e=expand(s); print(nm,len(s),"expanded",len(e),"sqrt",math.sqrt(len(e)),Counter(e),"digit-sum",sum(ord(c)-96 for c in s))
# per-letter part count k(letter): 1,1,1,2,2,2,3,3,3
K={c:len(v) for c,v in EXP.items()}
# Null A: random strings of the same length drawn from the observed letter frequencies -> P(length is a perfect square)
def issq(n): r=math.isqrt(n); return r*r==n
rng=random.Random(5)
for nm,s in (("LEAD91",LEAD),("TAIL570",TAIL)):
    f=Counter(s); letters=list(f); w=[f[c] for c in letters]
    t=[sum(K[c] for c in rng.choices(letters,w,k=len(s))) for _ in range(200000)]
    print(nm,"P(length perfect square | iid same freqs)=",sum(map(issq,t))/len(t),"length mean/sd",sum(t)/len(t),(sum((x-sum(t)/len(t))**2 for x in t)/len(t))**.5)
