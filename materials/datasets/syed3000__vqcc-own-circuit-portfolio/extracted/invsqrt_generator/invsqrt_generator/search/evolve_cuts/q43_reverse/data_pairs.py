"""Inventory recurring physical AND products including positive classical intersections and writable destination paths."""
from accum import *
from collections import Counter
N=16384;data={};ag={};minimum=.025

def see(i,o,q,b,rec,m,one):
 if i<9372:return
 if o.name in ('CCX','CSWAP'):
    a,bb,t=o.qs;p=q[a]&(q[bb]^(q[t] if o.name=='CSWAP' else 0));
    data[i]=(p,m)
 ag[i]=m
scan.run(N,374851,see)
keys=sorted(data);found=[]
for n,i in enumerate(keys):
 x,m=data[i]
 for j in keys[n+1:]:
    if j-i>10000:break
    y,o=data[j];u=m&o
    if u.bit_count()<N*minimum or (x^y)&u or not x&u or not (~x)&u:continue
    t=ops[j].qs[-1];touch=[]
    for k in ops:
       if k<=i:continue
       if k>=j:break
       g=ops[k]
       if t not in g.qs or not ag.get(k,0)&u:continue
       touch.append((k,g.name,g.qs.index(t)))
    ct=Counter((tt,p) for _,tt,p in touch)
    found.append(dict(i=i,j=j,p=u.bit_count()/N,pi=m.bit_count()/N,pj=o.bit_count()/N,target=t,thru=len(touch),ct=str(ct),head=touch[:3],tail=touch[-3:]))
print('pairs',len(found));
for e in sorted(found,key=lambda z:(len([a for a in z['ct']]),z['j']-z['i']))[:40]:print(e)
(H/'data_pairs.json').write_text(json.dumps(found,indent=1))
