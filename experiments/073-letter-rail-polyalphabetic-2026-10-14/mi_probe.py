"""073b: dependence between selector rail (B/C/D/E) and aligned/lagged letter rail; permutation null."""
import sys, random, json, math
sys.path.insert(0, "../071-endpoint-instructions-2026-10-14")
from endpoint_probe import inputs
from collections import Counter
d = inputs()["decoded"]; sel=d[0::2]; let=d[1::2]
def chi(a,b):
    n=len(a); ca=Counter(a); cb=Counter(b); cab=Counter(zip(a,b))
    return sum((cab[(x,y)]-ca[x]*cb[y]/n)**2/(ca[x]*cb[y]/n) for x in ca for y in cb)
rng=random.Random(7); out={}
for lag in range(-3,4):
    a = sel[max(0,-lag):len(sel)-max(0,lag)]; b = let[max(0,lag):len(let)-max(0,-lag)]
    n=min(len(a),len(b)); a,b=a[:n],b[:n]; s=chi(a,b)
    null=[chi(a,rng.sample(b,len(b))) for _ in range(2000)]
    p=(1+sum(v>=s for v in null))/2001; out[lag]=(round(s,1),round(p,4))
print(out)
# letter rail successive-pair dependence and selector successive dependence
for name,r in (("sel",sel),("let",let)):
    s=chi(r[:-1],r[1:]); null=[]
    for _ in range(1000):
        q=rng.sample(r,len(r)); null.append(chi(q[:-1],q[1:]))
    print(name,"lag1 chi",round(s,1),"p",(1+sum(v>=s for v in null))/1001)
json.dump({str(k):v for k,v in out.items()},open("mi_report.json","w"))
