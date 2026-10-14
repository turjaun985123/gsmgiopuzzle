"""074c: Does the 35x35 (and 13x13) a/b/c expansion matrix supply the missing 35-block selector/weights
for Chain-4 (1151 B = 31 + 35x32)?  Reproduce Chain-4 (documented recipe), then gate weighted combinations
of the 35 blocks against both prizes, the pubkey-X oracle f4d1bbd9..., hash160 targets and controls."""
import sys, hashlib, itertools, json
sys.path.insert(0,"../069-prime-balance-2026-10-13")
import offline_oracle as O
exec(open("expansion_probe.py").read().split("EXP=")[0].split("for nm,s")[0])
EXP={"a":"a","b":"b","c":"c","d":"bb","e":"bc","f":"cc","g":"bbc","h":"bcc","i":"ccc"}
expand=lambda s:"".join(EXP[c] for c in s)
from hashlib import md5
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
cos=open("../004-cosmic/cosmic_decrypted.bin","rb").read(); assert len(cos)==1327
MASK=bytes.fromhex("b657264f2f6e6921")
rem=cos[158:158+1168]; env=bytes(v^MASK[i%8] for i,v in enumerate(rem)); assert env[:8]==b"Salted__"
pw=bytes.fromhex("38d4f4c90cb45fdfc8cff50d0ed1c5")+bytes.fromhex("740a25de4b8e946d0a5ae2667a23a2")+bytes.fromhex("59cc")
salt=env[8:16]; g=b""; blk=b""
while len(g)<48: blk=md5(blk+pw+salt).digest(); g+=blk
dec=Cipher(algorithms.AES(g[:32]),modes.CBC(g[32:48])).decryptor(); pt=dec.update(env[16:])+dec.finalize()
pt=pt[:-pt[-1]]; assert len(pt)==1151 and hashlib.sha256(pt).hexdigest().startswith("e4269ed5") and pt[:2]==b"+-"
print("Chain-4 reproduced:",len(pt),"head",pt[:2],"blocks",len(pt[31:])//32)
blocks=[pt[31+32*i:31+32*i+32] for i in range(35)]
N=O.N; XORACLE=bytes.fromhex("f4d1bbd9")
# row/col sums and other weight lists from the 35x35 matrix
V={"a":1,"b":2,"c":3}; e=expand(TAIL); M=[[V[e[r*35+c]] for c in range(35)] for r in range(35)]
rows=[sum(r) for r in M]; cols=[sum(M[r][c] for r in range(35)) for c in range(35)]
diag=[M[i][i] for i in range(35)]; anti=[M[i][34-i] for i in range(35)]
sq=lambda L: L
digit=[ord(c)-96 for c in TAIL]
lists={"rowsum":rows,"colsum":cols,"diag":diag,"antidiag":anti,"rowsum-min":[x-min(rows) for x in rows],"colsum-min":[x-min(cols) for x in cols],
       "row-minus-col":[(a-b)%N for a,b in zip(rows,cols)],"rowsum mod2":[x%2 for x in rows],"colsum mod2":[x%2 for x in cols],
       "rowsum mod3":[x%3 for x in rows],"colsum mod3":[x%3 for x in cols]}
# also the same lists as *selectors* (index mod 35 into blocks) and matrix-vector products with block order variants
def check(label,keyint):
    k=(keyint%N)
    if k==0: return None
    kb=k.to_bytes(32,"big"); g=O.gate(kb)
    return (label,g) if g else None
hits=[];n=0
primes={2,3,5,7,11,13,17,19,23,29,31}
for ln,w in lists.items():
  for order in ("fwd","rev"):
    bl=blocks if order=="fwd" else blocks[::-1]
    for zero in ("none","prime-idx0","prime-idx1","nonprime"):
        ww=[]
        for i,x in enumerate(w):
            z={"none":False,"prime-idx0":i in primes,"prime-idx1":(i+1) in primes,"nonprime":(i+1) not in primes}[zero]
            ww.append(0 if z else x)
        for ep in ("sum","xor"):
            if ep=="sum": v=sum(x*int.from_bytes(b,"big") for x,b in zip(ww,bl))
            else:
                v=0
                for x,b in zip(ww,bl):
                    if x%2: v^=int.from_bytes(b,"big")
            for tag,val in ((ep,v),(ep+"+sha",int.from_bytes(hashlib.sha256((v % (1<<512)).to_bytes(64,"big")).digest(),"big"))):
                n+=1; r=check(f"{ln}/{order}/{zero}/{tag}",val)
                if r: hits.append(r)
                # pubkey-X oracle: compare X coordinate
                kb=(val%N)
                if kb:
                    import ecdsa
                    X=ecdsa.SigningKey.from_secret_exponent(kb,curve=ecdsa.SECP256k1).get_verifying_key().to_string()[:32]
                    if X[:4]==XORACLE: hits.append((f"{ln}/{order}/{zero}/{tag}","X-oracle"))
# selector use: pick one block (or the one at sum index) -> gate block as key
for ln,w in lists.items():
    for fn,idx in (("sum%35",sum(w)%35),("first",w[0]%35),("last",w[-1]%35),("max",w.index(max(w))),("min",w.index(min(w)))):
        for sh in (0,1):
            kb=blocks[(idx+sh)%35]; n+=1
            for nm,k in O.key_forms(kb).items():
                if len(k)==32 and O.gate(k): hits.append((f"select/{ln}/{fn}/{sh}/{nm}","gate"))
# every block itself and every single-position choice from the digit stream selection:
for i,b in enumerate(blocks):
    for nm,k in O.key_forms(b).items():
        n+=1
        if len(k)==32 and O.gate(k): hits.append((f"block{i}/{nm}","gate"))
print("combos tested",n,"hits",hits)
json.dump(dict(tested=n,hits=hits,rows=rows,cols=cols),open("chain4_weights_report.json","w"))
