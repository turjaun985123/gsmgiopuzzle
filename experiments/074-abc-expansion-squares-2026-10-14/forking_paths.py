"""074b: how special is 'expanded lengths are 13^2 and 35^2'? Count natural per-letter weight functions
w(v), v=1..9 (a..i), whose block totals are perfect squares for LEAD91 and TAIL570 (jointly/individually)."""
import math, itertools, random
from collections import Counter
exec(open("expansion_probe.py").read().split("EXP=")[0].split("for nm,s")[0])
F=lambda s: Counter(ord(c)-96 for c in s); fl,ft=F(LEAD),F(TAIL)
issq=lambda n: n>0 and math.isqrt(n)**2==n
roman=["I","II","III","IV","V","VI","VII","VIII","IX"]
primes=[2,3,5,7]
def minparts(v,allowed):
    best=[None]*(v+1); best[0]=0
    for t in range(1,v+1):
        c=[best[t-p]+1 for p in allowed if t-p>=0 and best[t-p] is not None]; best[t]=min(c) if c else None
    return best[v]
def maxparts(v,allowed):
    best=[None]*(v+1); best[0]=0
    for t in range(1,v+1):
        c=[best[t-p]+1 for p in allowed if t-p>=0 and best[t-p] is not None]; best[t]=max(c) if c else None
    return best[v]
fam={
 "value":lambda v:v,"ceil(v/3) [issue#14]":lambda v:-(-v//3),"ceil(v/2)":lambda v:-(-v//2),"floor(v/2)+1":lambda v:v//2+1,
 "popcount":lambda v:bin(v).count("1"),"bitlen":lambda v:v.bit_length(),"roman":lambda v:len(roman[v-1]),
 "divisors":lambda v:sum(v%d==0 for d in range(1,v+1)),"minparts{1,2,3}":lambda v:minparts(v,[1,2,3]),
 "minparts{1,2,3,5,7}":lambda v:minparts(v,[1,2,3,5,7]),"minparts{2,3,5,7}|a=1":lambda v:1 if v==1 else minparts(v,primes),
 "maxparts{2,3}|a=1":lambda v:1 if v==1 else maxparts(v,[2,3]),"maxparts{1,2,3}":lambda v:maxparts(v,[1,2,3]),
 "v-1":lambda v:v-1,"v+1":lambda v:v+1,"v mod 3":lambda v:v%3,"v mod 2":lambda v:v%2,"v^2":lambda v:v*v,
 "isprime":lambda v:int(v in primes),"v//3+1":lambda v:v//3+1,"v//4+1":lambda v:v//4+1,"v%4":lambda v:v%4,
 "english letters":lambda v:len(["one","two","three","four","five","six","seven","eight","nine"][v-1]),
}
rows=[]
for k,f in fam.items():
    try: a=sum(f(v)*n for v,n in fl.items()); b=sum(f(v)*n for v,n in ft.items())
    except TypeError: continue
    rows.append((k,a,b,issq(a),issq(b))); print(f"{k:28s} LEAD {a:6d} sq={issq(a)!s:5} TAIL {b:6d} sq={issq(b)}")
print("both square:",[r[0] for r in rows if r[3] and r[4]],"of",len(rows),"functions;",
      "LEAD sq:",sum(r[3] for r in rows),"TAIL sq:",sum(r[4] for r in rows))
# Monte Carlo: random weight functions w:{1..9}->{0..3} ; how often are BOTH totals squares?
rng=random.Random(3); hit=tot=0
for w in itertools.product(range(0,4),repeat=9):
    a=sum(w[v-1]*n for v,n in fl.items()); b=sum(w[v-1]*n for v,n in ft.items()); tot+=1
    if issq(a) and issq(b): hit+=1
print("all",tot,"weight functions w:{a..i}->{0..3}; both-square count",hit,"=",hit/tot)
