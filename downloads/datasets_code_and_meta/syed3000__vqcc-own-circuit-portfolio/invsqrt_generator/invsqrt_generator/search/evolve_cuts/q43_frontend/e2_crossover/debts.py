"""Determine surviving native phase functions with all future measurements set to zero."""
from peek import *
from functools import reduce
from operator import xor
class Quiet:
 def getrandbits(self,n):return 0
def cut(line):
 last=35833;fr={};s0=None;prog=[]
 for j,o,ps in stream():
  if j==line:s0=[v&M for v in ps.q];initial_c=ps.c.copy();allpts=ps.ones;assert len(ps.g)==1
  if line<=j<last:prog.append(o)
  if j==last:break
 def evaluate(flags):
  p=Packed(np.array([0],np.int64),1);p.q=s0.copy();p.n=4096;p.ones=M;p.g=[M];p.rng=Quiet();p.c={b:M for b in flags}
  for o in prog:p.step(o)
  assert len(p.g)==1;return p.sign,tuple(p.q)
 known=set();outer=set();depth=0
 for o in prog:
  if o.cond is not None and o.cond not in known:outer.add(o.cond)
  if o.name=='BIT_INVERT' and o.bs[0] not in known:outer.add(o.bs[0])
  if depth==0 and o.name in ('HMR','BIT_STORE0','BIT_STORE1') and o.cond is None:known.add(o.bs[0])
  depth+=(o.name=='PUSH_CONDITION')-(o.name=='POP_CONDITION')
 bas=C([allpts]);ci=[None]
 for b in sorted(outer):
  if bas.add(initial_c.get(b,0)):ci.append(b)
 coords={b:bas.reduce(initial_c.get(b,0))for b in outer}
 def ef(mask):
  return evaluate([b for b,c in coords.items()if (c&mask).bit_count()&1])
 base,z=ef(1);rec={};change=[]
 for i,b in enumerate(ci[1:],1):
  ph,data=ef(1|(1<<i));ph^=base
  if data!=z:change.append(b)
  if ph:rec[b]=ph
 ndata=0;nphase=0;xsig=set()
 for idx in range(10):
  from random import Random
  rng=Random(2903+idx);on=[b for b in ci[1:] if rng.randrange(2)]
  ph,data=ef(1+sum(1<<ci.index(b)for b in on));ndata+=int(data!=z);delta=ph^reduce(xor,(rec.get(b,0)for b in on),base);xsig.add(delta.bit_count());nphase+=int(bool(delta))
 print('flags',line,len(outer),len(ci)-1,'data charge',change,ndata,'nonlinear parity masks',nphase,sorted(xsig),flush=True)
 return s0,z,base,rec
if __name__=='__main__':
 from functools import reduce
 from operator import xor
 for l in (28825,28861,29100,29300,29434,29474,29562):
  try:q,z,base,rec=cut(l)
  except AssertionError:continue
  xx=set([M]+V+list(q)+list(z));sp=C([f for f in xx if f]);parts=C(sp.g+[a&b for a,b in combinations(sp.g[1:],2)]);inc=[b for b,v in rec.items()if parts.reduce(v)is None]
  print(l,'all external',len(rec),'old phase rank',len(C(list(rec.values())).g),'missing even with entire simultaneous original q,z,V charts',len(inc),inc,flush=True)
  (HERE/f'debt_{l}.json').write_text(json.dumps(dict(base=hex(base),targets={k:hex(x)for k,x in rec.items()},missing=inc),separators=(',',':')))
