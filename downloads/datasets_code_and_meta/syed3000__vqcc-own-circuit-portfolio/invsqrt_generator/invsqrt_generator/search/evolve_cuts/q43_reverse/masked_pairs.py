"""Identify pairs of cubic phases sharing two independent affine factors on a reachable classical sub-branch."""
from accum import *
from bisect import bisect_left
from collections import defaultdict
virt=[]
for v in json.loads((H.parent/'carry_agent/virtual.json').read_text()):
 i=v['row'];off=8 if i>=17400 else 0
 if ops.get(i+off) and ops[i+off].name=='CCX' and ops[i+off].qs[:2]==tuple((v['a'],v['b'])):
    j=i+off;virt.append(dict(row=j,a=v['a'],b=v['b'],L=v['L'],constant=v['constant'],stop=v['stop']+off))
for i,o in ops.items():
 if o.name=='CCZ':virt.append(dict(row=i,a=o.qs[0],b=o.qs[1],L=[o.qs[2]],constant=0,stop=i))
virt.sort(key=lambda v:v['row']);V={v['row']:v for v in virt};states={};N=32768

def visit(i,o,q,b,rec,m,one):
 if i not in V:return
 r=V[i];t=one if r['constant'] else 0
 for k in r['L']:t^=q[k]
 a=q[r['a']];bb=q[r['b']];gs=[a,bb,a^bb,t,a^t,bb^t,a^bb^t];seen={}
 for k in list(range(159,160))+list(range(359,372))+sorted(rec,key=rec.get,reverse=True)[:50]+[k for k in b if k>=8000]:
    y=b.get(k,0);seen.setdefault(y,k)
 states[i]=(gs,m,seen)
scan.run(N,68390,visit)
P=(1<<2048)-1;hits=[]
for h,u in enumerate(virt):
 i=u['row'];one=(1<<N)-1;A,ia,flags=states[i]
 for v in virt[h+1:]:
    j=v['row']
    if j-i>6500:break
    if u['stop']>=j:continue
    B,ja,_=states[j];both=ia&ja
    if both.bit_count()<256:continue
    # Screen all masks using a distributed prefix on differences before exact retesting.
    delta=[(ii+1,jj+1,(a^b)&both) for ii,a in enumerate(A) for jj,b in enumerate(B)]
    masks={both:None}
    for y,k in flags.items():
       for bit,m in ((1,both&y),(0,both&~y)):
          if m.bit_count()>=256 and (m&P).bit_count()>=20:masks.setdefault(m,(k,bit))
    for m,g in masks.items():
       z=m&P;match=[]
       for ii,jj,f in delta:
          x=f&z
          if (not x and not (f&m)) or (x==z and f&m==m):match.append((ii,jj,int(bool(x))))
       if len(match)>=3:
          hits.append(dict(first=i,second=j,flags=g,coverage=m.bit_count()/N,overlap=both.bit_count()/N,virtual=(u['stop']>i,v['stop']>j),matches=match))
          if g is None:break
print('entries',len(V),'initial',len(virt),'hits',len(hits),flush=True)
for v in sorted(hits,key=lambda v:-v['coverage'])[:130]:print(v,flush=True)
(H/'masked_pairs.json').write_text(json.dumps(hits,indent=1))
