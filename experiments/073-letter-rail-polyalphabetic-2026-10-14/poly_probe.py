"""073: letter rail (odd decoded positions, 285 letters) vs polyalphabetic ciphers with
puzzle-vocabulary keys. Offline. Score = English trigram count; null = random keys of equal length."""
import sys, json, random, itertools
sys.path.insert(0, "../071-endpoint-instructions-2026-10-14")
from endpoint_probe import inputs
x = inputs(); d = x["decoded"]
letters = d[1::2]; sel = d[0::2]
A = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
TRI = "THE AND ING ION ENT FOR TIO ERE HER ATE VER TER THA ATI HAT ERS ALL ETH EST OUR OFT ITH STH HIS NTH RES ONT YOU ARE WAS ONE ESS INT MEN DTH".split()
def score(t): return sum(t.count(g) for g in TRI)
def vig(t,k,mode):
    out=[]
    for i,c in enumerate(t):
        a=A.index(c); b=A.index(k[i%len(k)])
        out.append(A[(a-b)%26] if mode==0 else A[(a+b)%26] if mode==1 else A[(b-a)%26])
    return "".join(out)
def autokey(t,k):
    out=[];ks=list(k)
    for c in t:
        p=A[(A.index(c)-A.index(ks.pop(0)))%26]; out.append(p); ks.append(p)
    return "".join(out)
words = """MODEST KMODEST SHAKMODEST SHAK BTCSEED SEED BTC YELLOW BLUE PRIMES MATRIXSUMLIST YINYANG YIN YANG
CAUSALITY MATRIX THEMATRIXHASYOU HALF BETTERHALF COSMIC DUALITY SALPHASEION ARCHITECT PRIVATEKEY LASTWORDSBEFOREARCHICHOICE
THISPASSWORD YOURLASTCOMMAND SECONDANSWER ENTER YOUWON GSMG PUZZLE FLOWER BITCOIN ZERO ONE TWO THREE FIVE SEVEN
CHOICE ILLUSION POWER DESSERT""".split()
res=[]
for rev in (0,1):
    t = letters[::-1] if rev else letters
    t = "".join(c for c in t)
    for w in words:
        for mode in (0,1,2):
            p=vig(t,w,mode); res.append((score(p),"vig%d"%mode,w,rev,p))
        res.append((score(autokey(t,w)),"autokey",w,rev,autokey(t,w)))
rng=random.Random(1); null=[]
for _ in range(20000):
    w="".join(rng.choice(A) for _ in range(rng.randint(4,10)))
    null.append(score(vig(letters,w,rng.randint(0,2))))
null.sort(); thr=null[int(.999*len(null))]
res.sort(reverse=True)
print("baseline plain score",score(letters),"rev",score(letters[::-1]),"null 99.9%",thr,"null max",null[-1])
for r in res[:8]: print(r[:4], r[4][:60])
json.dump(dict(null_p999=thr,null_max=null[-1],n_tested=len(res),top=[r[:4] for r in res[:10]]),open("poly_report.json","w"),indent=1)
