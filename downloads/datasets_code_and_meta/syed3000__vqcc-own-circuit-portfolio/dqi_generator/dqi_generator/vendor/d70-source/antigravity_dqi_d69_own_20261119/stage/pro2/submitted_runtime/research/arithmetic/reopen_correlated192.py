# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own192term fullGF24correlatedpair usingone rank12GF16sharedsite."""
from pathlib import Path
import json,itertools,hashlib,random,time
import reopen_elliptic173 as E
import reopen_correlated_gf16 as S
import reopen_correlated_gf8 as G
K=E.K;m=S.mul;m24=E.f24

def power(a,n):return E.pw(a,n,m)
def inverse(a):assert a;return power(a,14)
def invmat(A):
 n=len(A);M=[list(r)+[int(i==j) for j in range(n)] for i,r in enumerate(A)]
 for j in range(n):
  p=next(i for i in range(j,n) if M[i][j]);M[j],M[p]=M[p],M[j];z=inverse(M[j][j]);M[j]=[m(z,x) for x in M[j]]
  for i in range(n):
   if i!=j and M[i][j]:z=M[i][j];M[i]=[x^m(z,y) for x,y in zip(M[i],M[j])]
 return [r[n:] for r in M]

def tensor16():
 beta=next(x for x in range(2,16) if m(x,x)^x^1==0)
 emb=lambda x:(x&1)^((x>>1)*beta)
 theta=next(x for x in range(2,16) if m(x,x)^x^beta==0)
 rows=E.invbin([1,beta,theta,m(theta,beta)]);terms=[]
 for kind,w in [(0,1^theta),(1,beta),(2,theta)]:
  chosen=rows[:2] if kind==0 else rows[2:] if kind==1 else [a^b for a,b in zip(rows[:2],rows[2:])]
  for l,r,o in [(1,1,3),(2,2,1),(3,3,2)]:terms.append((E.compose(l,chosen),E.compose(r,chosen),m(w,emb(o))))
 assert len(terms)==9
 for a,b in itertools.product(range(16),repeat=2):assert E.value(terms,a,b)==m(a,b)
 return terms

def base_data():
 beta=next(x for x in range(2,4096) if K.pow(x,4)^x^1==0)
 cols=[K.pow(beta,i) for i in range(4)]
 def emb(v):
  out=0
  for i,x in enumerate(cols):
   if v>>i&1:out^=x
  return out
 for small in range(4096):
  theta=4096^small;basis=[m24(E.pw(theta,i,m24),emb(1<<j)) for i in range(6) for j in range(4)]
  try:rows=E.invbin(basis)
  except (StopIteration,ValueError):continue
  break
 points=list(range(11));V=invmat([[power(p,k) for k in range(11)] for p in points]);weights=[]
 for j in range(11):
  w=0
  for k in range(11):w^=m24(emb(V[k][j]),E.pw(theta,k,m24))
  weights.append(w)
 evalrows=[]
 for p in points:
  values=[]
  for bit in range(24):
   v=E.apply(rows,1<<bit);out=0
   for i in range(6):out^=m((v>>(4*i))&15,power(p,i))
   values.append(out)
  evalrows.append(E.colsrows(values,4))
 t16=tensor16();terms=[]
 for er,w in zip(evalrows,weights):
  for l,r,o in t16:terms.append((E.compose(l,er),E.compose(r,er),m24(w,emb(o))))
 for i,j in itertools.product(range(24),repeat=2):assert E.value(terms,1<<i,1<<j)==m24(1<<i,1<<j)
 return terms,evalrows,weights,emb,dict(GF16_beta=beta,generator=theta,points=points)
BASE,ROWS,W,EMB,META=base_data()
CORR=json.loads(Path(__file__).with_name('reopen_correlated_gf16.json').read_text())['terms']

def L(H,q):
 iq=K.invert(q);return (K.mul(H&4095,iq)^(H>>12))|(K.mul(H>>12,iq)<<12)

def sig(rows,cols):return sum(E.apply(rows,x)<<(4*j) for j,x in enumerate(cols))
def inv24(a):return E.pw(a,(1<<24)-2,m24)

def build(q=1,identity=False,anchor0=0,anchor1=0):
 lc=[(1<<j) if identity else L(1<<j,q) for j in range(24)];dc=[m24(1<<j,1<<j) for j in range(24)]
 s_cols=[sig(ROWS[anchor1],[m24(1<<i,x) for x in lc]) for i in range(24)]
 sigma=G.solve(sig(ROWS[anchor0],[1<<j for j in range(24)]),s_cols);assert sigma
 r_cols=[sig(ROWS[anchor1],[m24(1<<i,x) for x in dc]) for i in range(24)]
 target=sum(m(E.apply(ROWS[anchor0],1<<j),E.apply(ROWS[anchor0],1<<j))<<(4*j) for j in range(24))
 rho=G.solve(target,r_cols);assert rho
 hrows=E.colsrows([m24(sigma,x) for x in lc],24);drows=E.colsrows([m24(rho,x) for x in dc],24);isr=inv24(m24(sigma,rho));terms=[]
 for j,t in enumerate(BASE):
  if j//9!=anchor0:terms.append(t)
 for j,(a,b,w) in enumerate(BASE):
  if j//9!=anchor1:terms.append((E.compose(a,hrows),E.compose(b,drows),m24(isr,w)<<24))
 for a,b,out in CORR:
  lo=out&15;hi=out>>4;weight=m24(W[anchor0],EMB(lo))|(m24(isr,m24(W[anchor1],EMB(hi)))<<24)
  terms.append((E.compose(a,ROWS[anchor0]),E.compose(b,ROWS[anchor0]),weight))
 assert len(terms)==192
 return terms,dict(q=q,identity=identity,sigma=sigma,rho=rho,anchor_main=anchor0,anchor_second=anchor1)

def main():
 start=time.monotonic();cases=[];saved=None
 for q,ident in [(1,False),(2,False),(17,False),(4095,False),(1,True)]:
  terms,param=build(q,ident)
  for i,j in itertools.product(range(24),repeat=2):
   H,D=1<<i,1<<j;HH=H if ident else L(H,q)
   assert E.value(terms,H,D)==m24(H,D)|(m24(HH,m24(D,D))<<24)
  rng=random.Random(2026111393+q)
  for _ in range(256):
   H,D=rng.randrange(1<<24),rng.randrange(1<<24);HH=H if ident else L(H,q)
   assert E.value(terms,H,D)==m24(H,D)|(m24(HH,m24(D,D))<<24)
  cases.append(dict(**param,rank=192,basis_pair_checks=576,random_checks=256,tensor_sha256=hashlib.sha256(json.dumps(terms,separators=(',',':')).encode()).hexdigest()))
  if saved is None:saved=terms
 report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='EXACT192T_GF16_CORRELATED_FULL_GF24_TENSOR',map='low24=H*D;high24=(H/q+H_hi)*D^2',field24_delta=2048,base= META,cases=cases,total_rank=192,terms=saved,base_terms=BASE,base_eval_rows=ROWS,base_weights=W,paired_rank_with173=365,seconds=time.monotonic()-start,limitations=['JSONtermsstoreq1; build(q) isrequiredforeachpublicq.','No fullcircuit or wholedecodercostclaim.'])
 Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('terms','base_terms','base_eval_rows','base_weights')},indent=2))
if __name__=='__main__':main()
