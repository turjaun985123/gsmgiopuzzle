import json, math
exec(open("expansion_probe.py").read().split("# per-letter")[0].split("for nm,s in")[0])
V={"a":1,"b":2,"c":3}
def mat(s,n):
    e=expand(s); return [[V[e[r*n+c]] for c in range(n)] for r in range(n)]
M13=mat(LEAD,13); M35=mat(TAIL,35)
for nm,M in (("13",M13),("35",M35)):
    n=len(M)
    rs=[sum(r) for r in M]; cs=[sum(M[r][c] for r in range(n)) for c in range(n)]
    d1=sum(M[i][i] for i in range(n)); d2=sum(M[i][n-1-i] for i in range(n))
    print(nm,"total",sum(rs),"rows",rs,"\ncols",cs,"diag",d1,d2)
    for r in M[:3] if n==13 else []: print("".join(map(str,r)))
