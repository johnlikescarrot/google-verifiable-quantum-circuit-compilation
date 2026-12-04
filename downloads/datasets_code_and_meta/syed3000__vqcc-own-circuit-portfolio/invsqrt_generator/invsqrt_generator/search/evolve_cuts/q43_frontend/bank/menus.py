import ast,sys
from pathlib import Path
from probe import ROOT,HERE,R,OPS
kit=ROOT/'fusion3_reduced_anchor/kit_release/F16plus/src/build_f16_plus_v1.py'
def load():
 ctx={'np':__import__('numpy')}
 tree=ast.parse(kit.read_text())
 for n in tree.body:
  if isinstance(n,ast.FunctionDef) and n.name=='eval_pure_phase_block':
   exec(compile(ast.Module([n],[]),str(kit),'exec'),ctx)
 return ctx[nm] if (nm:='eval_pure_phase_block') in ctx else None
sys.path.insert(0,str(ROOT/'fusion43_cuts'))
from transport import Span
from itertools import combinations
F16=(ROOT/'fusion3_reduced_anchor/reproduced/F16plus/work/f16.kmx').read_text().splitlines()
def cube_terms(n):return [sum(1<<a for a in range(1<<n) if a>>j&1) for j in range(n)]
for lo,hi,extra in ((34272,34348,[39,7,17,18]),(34378,34436,[39,7,17])):
 lines=[s for s in F16 if s.strip() and not s.startswith('#')]
 w=list(R)+extra;n=len(w);fun=load()(lines[lo-1:hi],w)
 primitive=cube_terms(n);space=Span();space.add((1<<(1<<n))-1,0)
 for i,t in enumerate(primitive):space.add(t,0)
 for i,j in combinations(range(n),2):space.add(primitive[i]&primitive[j],0)
 piv=sorted(space.piv.items(),reverse=True)
 def reduce(v):
  for j,(row,_) in piv:
   if (v>>(j-1))&1:v^=row
  return v
 rem=reduce(fun);a0=[]
 for m in range(1,64):
  v=0
  for j in range(6):
   if m>>j&1:v^=primitive[j]
  a0.append((m,v))
 matches=[]
 for a,u in a0:
  for b,v in a0:
   if not a<b<a^b:continue
   p=u&v;X=Span()
   for t in primitive:X.add(reduce(t&p),0)
   if X.labels_for(rem) is not None:matches.append((a,b))
 print(lo,hi,matches)
