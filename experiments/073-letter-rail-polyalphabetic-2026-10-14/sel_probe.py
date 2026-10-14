"""073d: the B/C/D/E selector rail read as a 2-bit data stream (all 24 symbol->2bit maps), over
three scopes (all 285; 256 aligned to retained letters; 29 aligned to dropped I/O),
both bit-packings/directions. Every 32-byte window and every key_form is gated against both
prizes (both serializations), open door and controls. Controls: the oracle's planted keys pass elsewhere."""
import sys, itertools, json
sys.path.insert(0,"../071-endpoint-instructions-2026-10-14"); sys.path.insert(0,"../069-prime-balance-2026-10-13")
from endpoint_probe import inputs
import offline_oracle as O
d=inputs()["decoded"]; sel=d[0::2]; let=d[1::2]
scopes={"all285":sel,"ret256":"".join(s for s,l in zip(sel,let) if l not in "IO"),
        "drop29":"".join(s for s,l in zip(sel,let) if l in "IO")}
print({k:len(v) for k,v in scopes.items()})
def pack(bits):
    bits=bits+[0]*(-len(bits)%8); return bytes(int("".join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
hits=[];n=0;seen=set();readable=[]
for name,s in scopes.items():
    for perm in itertools.permutations(range(4)):
        m=dict(zip("BCDE",perm))
        for rev in (0,1):
            seq=s[::-1] if rev else s
            for lsb in (0,1):
                bits=[]
                for c in seq:
                    v=m[c]; bits+= [v&1,v>>1] if lsb else [v>>1,v&1]
                raw=pack(bits)
                for pre in (raw, pack([1-b for b in bits])):
                    if pre in seen: continue
                    seen.add(pre)
                    txt=sum(32<=b<127 for b in pre)/len(pre)
                    if txt>0.8: readable.append((name,perm,rev,lsb,pre[:30]))
                    wins=[pre[i:i+32] for i in range(0,max(1,len(pre)-31))]
                    mats=[pre]+wins
                    for mat in mats:
                        for fn,k in O.key_forms(mat).items():
                            n+=1
                            if len(k)==32:
                                g=O.gate(k)
                                if g: hits.append((name,perm,rev,lsb,fn,g))
print("materials",len(seen),"gated keys",n,"hits",hits,"readable",readable[:5])
json.dump(dict(materials=len(seen),gated=n,hits=hits,readable=len(readable)),open("sel_report.json","w"))
