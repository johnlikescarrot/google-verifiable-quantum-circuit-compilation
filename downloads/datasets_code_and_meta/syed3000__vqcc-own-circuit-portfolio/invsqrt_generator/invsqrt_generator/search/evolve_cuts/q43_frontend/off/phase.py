"""Find paid updates whose only observed full-circuit consequence is a sign, then fit it on old coins."""
from test import HERE,ROOT,OPS,prepare,propagate
import json,sys
sys.path.insert(0,str(ROOT/'fusion43_cuts'))
from transport import Span
from phase_windows import Packed
def part(n,seed,prior=None):
 xs,one,gates,flags=prepare(n,seed,prior)
 sites=list(flags);allowed=dict()
 for start in range(0,len(sites),64):
  sub=sites[start:start+64];diff=propagate(xs,one,gates,sub,True)
  for i,(data,sgn) in diff.items():
   if not data:allowed[i]=sgn
 print('all data-invariant',len(allowed),'of',len(sites),flush=True)
 return xs,one,allowed
def run(n,seed,old=None):
 xs,one,target=part(n,seed,old);p=Packed(xs,seed);coins=[];deltas={};cnt={}
 for i,o in enumerate(OPS):
  if i in target:
   g=p.g[-1] if o.cond is None else p.g[-1]&p.c.get(o.cond,0);a,b,t=o.qs
   deltas[i]=(g & p.q[a] & ((p.q[b]^p.q[t]) if o.name=='CSWAP' else p.q[b]));cnt[i]=len(coins)
  p.step(o)
  if o.name=='HMR':
   g=p.g[-1] if o.cond is None else p.g[-1]&p.c.get(o.cond,0)
   coins.append((i,p.c[o.bs[0]]&g))
 result=[]
 for i,ph in target.items():
  d=deltas[i];j=cnt[i]
  if (ph&~d) or d.bit_count()<110:continue
  W=Span();W.add(d,-1)
  for ix in range(max(0,j-15),min(len(coins),j+95)):
   row,c=coins[ix];W.add(c&d,row)
  sol=W.labels_for(ph)
  if sol is not None and len(sol)<=12:
   result.append(dict(row=i,gate=OPS[i].line,receipt=sol,weight=d.bit_count()))
 print('simple linear receipts',len(result),[(r['row'],r['receipt']) for r in result[:30]],flush=True)
 return target,result
if __name__=='__main__':
 t,_=run(512,17418)
 t,res=run(3072,11414,t)
 (HERE/'all_sign_only.json').write_text(json.dumps(sorted(t)))
 (HERE/'receipts.json').write_text(json.dumps(res))
