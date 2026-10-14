"""073c: is the lag-0 selector/letter dependence (chi^2=110.7) explained by the source bag alone?
Null: uniformly shuffle the 570-letter source, Bifid-decode with the same square, recompute."""
import sys, random
sys.path.insert(0, "../071-endpoint-instructions-2026-10-14")
from endpoint_probe import inputs, B
from collections import Counter
x=inputs(); sq=x["square"]; src=x["compact"][195:765].upper()
def chi(a,b):
    n=len(a); ca=Counter(a); cb=Counter(b); cab=Counter(zip(a,b))
    return sum((cab[(u,v)]-ca[u]*cb[v]/n)**2/(ca[u]*cb[v]/n) for u in ca for v in cb)
def stat(dec): return chi(dec[0::2],dec[1::2])
real=stat(x["decoded"]); rng=random.Random(11); null=[]
s=list(src)
for _ in range(1500):
    rng.shuffle(s); null.append(stat(B.decode("".join(s),sq)))
null.sort()
print("real",round(real,1),"null mean",round(sum(null)/len(null),1),"max",round(null[-1],1),"p",(1+sum(v>=real for v in null))/1501)
