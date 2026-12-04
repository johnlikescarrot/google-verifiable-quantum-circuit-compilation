"""Mixed-place GF8/GF64 joint product (HD, H_hi*D^2), <=178 T.
All field and CRT maps are derived; the result is checked on all basis pairs.
"""
import sys,json,time
from pathlib import Path
sys.dont_write_bytecode=True
import kickmix as km
sys.modules['circ']=km
root=Path('bundle/dqi_lean_v3/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder').resolve();sys.path[:0]=[str(root),str(root.parent)]
from exp.arithmetic.field import tensor,apply,inverse_columns,_solve_output_vectors,extension_columns
f12,f24,f8,f64=[km.GF2Field(k)for k in (12,24,3,6)];K=2048
cols,back,_=extension_columns(K)
def emul(a,b):
 p=f12.mul(a&4095,b&4095);q=f12.mul(a>>12,b>>12);s=f12.mul((a&4095)^(a>>12),(b&4095)^(b>>12))
 return(p^f12.mul(K,q))|((s^p)<<12)
def epow(a,n):
 out=1
 while n:
  if n&1:out=emul(out,a)
  a=emul(a,a);n>>=1
 return out
def pull(mask,columns):return sum(((mask&v).bit_count()%2)<<j for j,v in enumerate(columns))
def evpoly_binary(f,poly,x):
 out=0
 for i in reversed(range(poly.bit_length())):out=f.mul(out,x)^((poly>>i)&1)
 return out
def getroot(f,degree):
 step=((1<<f.degree)-1)//((1<<degree)-1);sub=km.GF2Field(degree)
 return next(f.pow(f.primitive_element,step*i)for i in range(1,1<<degree)if evpoly_binary(f,sub.modulus,f.pow(f.primitive_element,step*i))==0)
eta12=getroot(f12,3);eta24=apply(cols,eta12);eta64=getroot(f64,3)
sub24=[f24.pow(eta24,i)for i in range(3)];sub64=[f64.pow(eta64,i)for i in range(3)]
basis=[f24.mul(v,f24.pow(f24.primitive_element,j))for j in range(8)for v in sub24];ib=inverse_columns(basis)
coordinates=[apply(ib,v)for v in cols]
evals=[];types=[]
for point in list(range(8))+[None]:
 ev=[]
 for co in coordinates:
  if point is None:v=co>>21
  else:
   v=0
   for j in reversed(range(8)):v=f8.mul(v,point)^((co>>(3*j))&7)
  ev.append(v)
 evals.append(ev);types.append(3)
ks=[]
for kap in range(8):
 tr=kap;x=kap
 for _ in range(2):x=f8.square(x);tr^=x
 if tr==1:ks.append(kap)
for kap in ks[:3]:
 kval=apply(sub64,kap);z=next(x for x in range(64)if f64.square(x)^x==kval)
 ev=[]
 for co in coordinates:
  v=0
  for j in reversed(range(8)):v=f64.mul(v,z)^apply(sub64,(co>>(3*j))&7)
  ev.append(v)
 evals.append(ev);types.append(6)
assert len(evals)==12
masks=[]
for ev,k in zip(evals,types):
 for mask,v in tensor(k):masks.append(pull(mask,ev))
assert len(masks)==99
eq=[]
for i in range(24):
 for j in range(i,24):eq.append((sum((((m>>i)&1)&((m>>j)&1))<<r for r,m in enumerate(masks)),emul(1<<i,1<<j)))
outs=_solve_output_vectors(eq,99);mixed=list(zip(masks,outs));assert all(outs)
E=evals[0];low=tensor(3)
ON=_solve_output_vectors([(v,w)for(m,v),(mm,w)in zip(low,mixed[:6])],3)
# Recover the scalar GF12 tensor's first GF8 evaluation and output maps.
t12=tensor(12);E12cols=[]
# solve each original mask = pull(small_mask,E12)
rows=_solve_output_vectors([(m,a)for(m,v),(a,w)in zip(low,t12[:6])],3)
E12cols=[sum(((r>>j)&1)<<i for i,r in enumerate(rows))for j in range(12)]
O12=_solve_output_vectors([(v,w)for(m,v),(a,w)in zip(low,t12[:6])],3)
def E12(x):return apply(E12cols,x)
def solve_scalar(rows,n):
 values=_solve_output_vectors(rows,n);assert all(v in (0,1)for v in values);return sum(v<<i for i,v in enumerate(values))
rows=[]
for i in range(24):
 images=[apply(E,emul(1<<i,1<<j))for j in range(24)];rhs=E12((1<<i)>>12)
 for k in range(3):rows.append((sum(((v>>k)&1)<<j for j,v in enumerate(images)),(rhs>>k)&1))
lam=solve_scalar(rows,24);mu=epow(lam,(1<<24)-2);assert emul(lam,mu)==1
lc=[emul(lam,1<<i)for i in range(24)];mc=[emul(mu,1<<i)for i in range(24)]
aE=[apply(E,v)for v in lc];bE=[apply(E,v)for v in mc]
assert aE==[E12((1<<i)>>12)for i in range(24)]
rows=[]
for i in range(24):
 d0,d1=(1<<i)&4095,(1<<i)>>12
 images=[]
 for j in range(24):
  cv=f12.mul(1<<(j%12),d0 if j<12 else d1);images.append(E12(f12.square(cv)))
 rhs=f8.square(bE[i])
 for k in range(3):rows.append((sum(((v>>k)&1)<<j for j,v in enumerate(images)),(rhs>>k)&1))
uv=solve_scalar(rows,24);u,v=uv&4095,uv>>12;assert u or v
C=[];C2=[]
for i in range(24):
 d0,d1=(1<<i)&4095,(1<<i)>>12
 C.append(f12.mul(u,d0)^f12.mul(v,d1));C2.append(d1 if u else d0)
CS=[f12.square(x)for x in C];C2S=[f12.square(x)for x in C2]
assert [E12(x)for x in CS]==[f8.square(x)for x in bE]
if u:
 ui=f12.invert(u);w=f12.square(ui);z=f12.square(f12.mul(v,ui))^K
 mapP=[f12.mul(w,1<<i)for i in range(12)]
 mapQ=[f12.mul(z,1<<i)|((1<<i)<<12)for i in range(12)]
else:
 w=f12.square(f12.invert(v));mapP=[f12.mul(K,f12.mul(w,1<<i))|(f12.mul(w,1<<i)<<12) for i in range(12)];mapQ=[1<<i for i in range(12)]
OP=[apply(mapP,x)for x in O12]
terms=[]
pair=json.loads(Path('out/work/pair3_exact.json').read_text())['terms']
assert len(pair)==7
for a,b,w in pair:
 w0=apply(ON,w&7);w1=apply(OP,w>>3)
 terms.append((pull(a,aE),pull(b,bE),w0|(w1<<24)))
terms +=[(pull(m,lc),pull(m,mc),w)for m,w in mixed[6:]]
hcols=[(1<<i)>>12 for i in range(24)]
terms +=[(pull(m,hcols),pull(m,CS),apply(mapP,w)<<24)for m,w in t12[6:]]
terms +=[(pull(m,hcols),pull(m,C2S),apply(mapQ,w)<<24)for m,w in t12]
assert len(terms)==178
merged={}
for a,b,w in terms:merged[a,b]=merged.get((a,b),0)^w
terms=[(a,b,w)for(a,b),w in merged.items()if w]
for i in range(24):
 for j in range(24):
  got=0
  for a,b,w in terms:
   if(a>>i)&(b>>j)&1:got^=w
  want=emul(1<<i,1<<j)|(emul((1<<i)>>12,emul(1<<j,1<<j))<<24)
  assert got==want,(i,j,hex(got),hex(want))
result=dict(status='EXACT_PASS',rank=len(terms),basis_pairs=576,terms=terms,lambda_head=lam,mu_denominator=mu,u=u,v=v,evals=evals,types=types,mixed_field_tensor=mixed,proof='GF8 mixed-degree CRT plus shared GF8 product/Frobenius-product block')
Path('out/work/joint_zero178.json').write_text(json.dumps(result,indent=2)+'\n')
Path('out/work/joint_zero178.txt').write_text(str(len(terms))+'\n'+''.join(f'{a} {b} {w}\n'for a,b,w in terms))
print('EXACT_PASS rank',len(terms),'576 basis pairs','lambda',lam,'u,v',u,v,flush=True)
