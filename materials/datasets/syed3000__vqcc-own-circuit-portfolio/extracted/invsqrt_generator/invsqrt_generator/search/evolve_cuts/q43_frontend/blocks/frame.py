"""Transport a bit flip through affine rewiring and commuting reversible gates before a paid update."""
import itertools,json
from window_scan import HERE,ROOT,OPS,Packed,samples,Span
from cache_data import setup,build,D

def scan(n,seed):
 one,shots,us,_=setup(n,seed)
 source=set(shots);out=[];cases=D+[[r] for r in us if r<5156 or r>=21361]
 stack=[];guards=[]
 for op in OPS:
  guards.append(tuple(stack)+((op.cond,) if op.cond is not None else ()))
  if op.name=='PUSH_CONDITION':stack.append(op.cond)
  elif op.name=='POP_CONDITION':stack.pop()
 for seq in cases:
  row=seq[0];t=OPS[row].qs[-1];vec=us[row];delta=0
  for j in seq:
   a,b,_=OPS[j].qs;delta^=us[j][a]&us[j][b]
  base=build(vec,[w for w in range(43) if w!=t],one)
  mask=1<<t;debt=[]
  for i in range(row-1,max(-1,row-8000),-1):
   o=OPS[i];k=o.name;qs=o.qs;g=guards[i]
   if k in ('CX','SWAP','CCX','CSWAP','HMR','Z','CZ','CCZ','Z_POW'):
    if k=='CX':
     a,b=qs
     if mask>>a&1:
      if g:break
      mask^=1<<b
    elif k=='SWAP':
     a,b=qs
     if (mask>>a^mask>>b)&1:
      if g:break
      mask^=(1<<a)|(1<<b)
    elif k=='CCX':
     if any(mask>>w&1 for w in qs[:2]):break
    elif k=='CSWAP':
     a,b,c=qs
     if mask>>a&1 or (mask>>b^mask>>c)&1:break
    elif k=='HMR':
     if mask>>qs[0]&1:break
    elif k=='Z':
     if mask>>qs[0]&1:debt.append((i,g))
    elif any(mask>>w&1 for w in qs):break
   if i not in source:continue
   sp=Span();sp.piv=base.piv.copy();sp.labels=[('use',x) for x in base.labels]
   for w,v in enumerate(shots[i]):
    if not mask>>w&1:sp.add(v,('source',w))
   sol=sp.labels_for(delta)
   if sol is None:continue
   ss=[x for l,x in sol if l=='source'];uu=[x for l,x in sol if l=='use']
   if not ss:break
   out.append(dict(use=row,remove=seq,source=i,frame=[j for j in range(43)if mask>>j&1],sf=ss,uf=uu,debt=debt))
   print('candidate',seq,i,len(debt),flush=True);break
 (HERE/'frame.json').write_text(json.dumps(out,indent=2));return out
if __name__=='__main__':scan(6144,48121)
