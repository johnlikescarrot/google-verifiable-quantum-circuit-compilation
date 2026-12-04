"""Complete rank<=7 screen and rank-8 construction for (ab,ab^2) over GF8.
The 6-dimensional output row space lies in the 9-dimensional matrix space.
A rank-r decomposition spans a space of dimension <=r containing those rows.
Enumerate its annihilator among subspaces of the 3-dimensional orthogonal.
"""
import itertools,json
from pathlib import Path
import kickmix as km
f=km.GF2Field(3)
columns=[f.mul(1<<i,1<<j)|(f.mul(1<<i,f.square(1<<j))<<3)for i in range(3)for j in range(3)]
rows=[sum(((v>>k)&1)<<j for j,v in enumerate(columns))for k in range(6)]
def basis(vs):
 d={};out=[]
 for v in vs:
  x=v
  while x:
   p=x.bit_length()-1
   if p in d:x^=d[p]
   else:d[p]=x;out.append(v);break
 return out
def reduce(x,vs):
 d={v.bit_length()-1:v for v in basis(vs)} # basis() is original vectors; reduce separately below
 for v in sorted(d.values(),reverse=True):
  p=v.bit_length()-1
  if x>>p&1:x^=v
 return x
def inspan(x,vs):return len(basis(vs+[x]))==len(basis(vs))
assert len(basis(rows))==6
orth=[v for v in range(1,512)if all((v&r).bit_count()%2==0for r in rows)];assert len(orth)==7
forms=[(a,b,sum(((a>>i&1)&(b>>j&1))<<(3*i+j)for i in range(3)for j in range(3)))for a in range(1,8)for b in range(1,8)]
ledger=[];chosen=None
for dim in (3,2,1):
 seen=set()
 for vals in itertools.combinations(orth,dim):
  if len(basis(list(vals)))!=dim:continue
  space={0}
  for v in vals:space|={x^v for x in list(space)}
  key=tuple(sorted(space))
  if key in seen:continue
  seen.add(key)
  allowed=[(a,b,m)for a,b,m in forms if all((m&v).bit_count()%2==0 for v in vals)];bs=basis([m for a,b,m in allowed]);ok=all(inspan(r,bs)for r in rows)
  ledger.append(dict(annihilator_dimension=dim,annihilator=list(vals),span_rank=len(bs),spans_target=ok))
  if ok:
   chosen=[];used=[]
   for a,b,m in allowed:
    if len(basis(used+[m]))>len(used):used.append(m);chosen.append((a,b,m))
   break
 if chosen:break
assert chosen
# solve output vectors of the selected independent rank-one input matrices
piv={}
for j in range(9):
 r=sum(((m>>j)&1)<<i for i,(a,b,m)in enumerate(chosen));w=columns[j]
 while r:
  p=r.bit_length()-1
  if p in piv:r^=piv[p][0];w^=piv[p][1]
  else:piv[p]=(r,w);break
 if not r:assert w==0
out=[0]*len(chosen)
for p,(r,w)in sorted(piv.items()):
 for j in range(p):
  if r>>j&1:w^=out[j]
 out[p]=w
terms=[(a,b,w)for(a,b,m),w in zip(chosen,out)if w]
for i in range(3):
 for j in range(3):
  got=0
  for a,b,w in terms:
   if(a>>i)&(b>>j)&1:got^=w
  assert got==columns[3*i+j]
print('rank',len(terms),'ledger',ledger,'terms',terms)
Path('out/work/pair3_exact.json').write_text(json.dumps(dict(rank=len(terms),terms=terms,ledger=ledger,output_row_rank=6,orthogonal=orth,basis_pairs_checked=9),indent=2)+'\n')
