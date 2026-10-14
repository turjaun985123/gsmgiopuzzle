"""073e: apply the page's own a-i -> 1-9 digit rule to TAIL570 / LEAD91 / decoded rails: hex bytes, base-9/base-10 ints, gate."""
import sys, itertools
sys.path.insert(0,"../071-endpoint-instructions-2026-10-14"); sys.path.insert(0,"../069-prime-balance-2026-10-13")
from endpoint_probe import inputs
import offline_oracle as O
x=inputs(); c=x["compact"]; tail=c[195:765].upper(); lead=c[:91].upper()
def digs(s): return [ord(ch)-64 for ch in s]
mats={}
for nm,s in (("tail",tail),("lead91",lead),("tail-rev",tail[::-1]),("tail-even",tail[0::2]),("tail-odd",tail[1::2])):
    dg=digs(s)
    for off in (0,1):
        d2=dg[off:]; d2=d2[:len(d2)//2*2]
        mats[f"{nm}/hexpairs/{off}"]=bytes(d2[i]*16+d2[i+1] for i in range(0,len(d2),2))
    for base in (9,10):
        v=0
        for dd in dg: v=v*base+(dd-(1 if base==9 else 0))
        mats[f"{nm}/int-b{base}"]=v.to_bytes((v.bit_length()+7)//8,"big")
    mats[f"{nm}/ascii-digits"]="".join(map(str,dg)).encode()
n=0;hits=[]
for k,m in mats.items():
    pr=sum(32<=b<127 for b in m)/len(m)
    wins=[m]+[m[i:i+32] for i in range(0,max(1,len(m)-31))]
    for w in wins:
        for fn,key in O.key_forms(w).items():
            n+=1
            if len(key)==32:
                g=O.gate(key)
                if g: hits.append((k,fn,g))
    print(k,len(m),"printable %.2f"%pr)
print("gated",n,"hits",hits)
