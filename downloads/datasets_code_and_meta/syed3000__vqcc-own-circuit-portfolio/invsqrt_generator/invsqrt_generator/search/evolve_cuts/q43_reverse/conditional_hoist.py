"""Find intervals made clean by advancing an untouched native measurement on the same classical sector."""
from accum import *
N=32768;state={};mark={};types={}
def visit(i,o,q,b,rec,m,one):
 state[i]=m
 if i in (16990,17106,19135,19287,20034,20061,20121,20171) or i in (10600,10901,11197,11496,11826,12557,14041):mark[i]=(q.copy(),dict(b),m)
scan.run(N,60081,visit)
for i,(q,b,m) in mark.items():
 result=[]
 for k in range(43):
    rem=m;start=i
    for j,o in ops.items():
       if j<=i or k not in o.qs:continue
       x=rem&state.get(j,0)
       if not x:continue
       if o.name=='HMR' and j>i+45:result.append((k,j,round(x.bit_count()/N,4),x.bit_count()/m.bit_count()))
       rem^=x
       if not rem:break
 print(i,result,flush=True)
