"""Price a second parked carry by testing its HMR phase payment without reconstructing the missing predecessor."""
from park import *
N=49152;M={};Q={};base={}
check=[19200,19260,19262,19287,19600,20034,20061,20121,20171,20468,20523,20550,20564,20594,20603,20618,20648,20671,20840,21120,21338,21361,21384,21403,21416,21426,21436,21446,21456,21466,21476,21486,21496,21506,21516,21601]

def visit(i,o,q,b,rec,m,one):
 if i in check:Q[i]=q.copy();M[i]=m;base[i]=b.copy()
scan.run(N,29818,visit);ch=M[20034]|M[20061]|M[20121]|M[20171];f=Q[19287][8];
for i in check:
 if i<20523 or i not in Q:continue
 for k,g in [('all',ch),('half',ch&~base[i].get(193,0))]:
    p=Q[i];B=Basis();B.add(g,());drop={13,31,26,8}
    for j,a in enumerate(p):
       if j in drop:continue
       B.add(a&g,(j,));
       for h in range(j):
          if h not in drop:B.add(a&p[h]&g,(j,h))
    sol=B.sol(f&g)
    if sol is not None:print('recover c5 for free',i,k,qrnk(sol),sol,flush=True)
