"""Move a data-producing Toffoli onto two affine charts and transport the intervening parity."""
from window_scan import HERE,ROOT,OPS,Packed,samples,Span
from bisect import bisect_left
import json,sys
D=[[29560,29575,29583],[28570,28585]]
def setup(n,seed):
 xs=samples(n,seed);p=Packed(xs,seed);snap={};uset={};full=p.ones
 touch=[[] for _ in range(43)]
 for i,o in enumerate(OPS):
  for w in o.qs:touch[w].append(i)
  if (i<5200 or i>20000) and p.g[-1]==full and o.cond is None:
   if o.name in ('CCX','HMR','CSWAP') or i%28==0:snap[i]=tuple(p.q)
   if o.name=='CCX':uset[i]=tuple(p.q)
  p.step(o)
 return full,snap,uset,touch
def build(vec,idx,full):
 sp=Span();sp.add(full,-1)
 for i in idx:sp.add(vec[i],i)
 return sp
def search(n):
 one,sn,us,touch=setup(n,11033);out=[];keys=sorted(sn.keys())
 cases=D+[[i] for i in us if i<5156 or i>=21361]
 for seq in cases:
  loc=seq[0];vec=us[loc];t=OPS[loc].qs[-1]
  delta=0
  for j in seq:
   a,b,_=OPS[j].qs;delta^=us[j][a]&us[j][b]
  options=[]
  for w in range(43):
   init=w==t
   idx=[j for j in range(43)if j not in (w,t)]
   basis=build(vec,idx,one)
   e=basis.labels_for(vec[w]);old=basis.labels_for(vec[t])
   if not init and (e is None or old is None):continue
   hits=touch[w];pos=bisect_left(hits,loc)
   lower=hits[pos-1]+1 if pos else 0
   if lower>=loc:continue
   upper=bisect_left(keys,loc);choices=keys[bisect_left(keys,max(lower,loc-9000)):upper]
   if not choices:continue
   options.append((-len(choices),w,e,old,basis,choices))
  found=False;seen_charts=set()
  for _,w,e,old,base,choices in sorted(options):
   # A single future basis is reused. Source representatives are tried from nearest first.
   for at in reversed(choices):
    if (at,w) in seen_charts:continue
    seen_charts.add((at,w))
    src=sn[at];sp=Span();sp.piv=base.piv.copy();sp.labels=[('dst',x) for x in base.labels]
    for k,v in enumerate(src):
     if k!=w:sp.add(v,('src',k))
    sol=sp.labels_for(delta)
    if sol is None:continue
    aa=[j for m,j in sol if m=='src'];bb=[j for m,j in sol if m=='dst']
    if not aa:continue
    ans=dict(at=at,location=loc,remove=seq,target=t,carrier=w,clear_old_carrier=e,clear_old_target=old,src=aa,dst=bb)
    out.append(ans);print('hit',seq,'from',at,'via',w,'sizes',len(aa),len(bb),flush=True);found=True;break
   if found:break
  if loc%1000<3:print('cursor',loc,flush=True)
 (HERE/'transport_data.json').write_text(json.dumps(out,indent=1));print('total',len(out))
if __name__=='__main__':search(int(sys.argv[1]) if len(sys.argv)>1 else 4096)
