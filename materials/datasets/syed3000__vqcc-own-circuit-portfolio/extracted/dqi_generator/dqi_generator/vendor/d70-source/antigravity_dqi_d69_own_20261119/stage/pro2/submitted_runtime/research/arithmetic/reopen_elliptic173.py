# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own asymmetric elliptic tensor for(H*D,H_hi*D^2); no external tensor/code.
The supplied GF64 rank15 primitive is only a leaf arithmetic building block.
"""
from pathlib import Path
import itertools,json,random,time,hashlib
import reopen_correlated_gf8 as G
import controlled_inverse_phase31 as C
from tower_inverse import kernel
K=C.B.FIELD
m=G.mul

def pw(a,n,mul=m):
 r=1
 while n:
  if n&1:r=mul(r,a)
  a=mul(a,a);n>>=1
 return r

def iv(a):assert a;return pw(a,6)

def f64(a,b):
 a0,a1=a&7,a>>3;b0,b1=b&7,b>>3
 z=m(a1,b1);return (m(a0,b0)^z)|((m(a0,b1)^m(a1,b0)^z)<<3)

def f24(a,b):
 a0,a1=a&4095,a>>12;b0,b1=b&4095,b>>12;z=K.mul(a1,b1)
 return (K.mul(a0,b0)^K.mul(2048,z))|((K.mul(a0,b1)^K.mul(a1,b0)^z)<<12)

def matinv(A):
 n=len(A);M=[list(row)+[int(i==j) for j in range(n)] for i,row in enumerate(A)]
 for j in range(n):
  p=next((i for i in range(j,n) if M[i][j]),None)
  if p is None:raise ValueError('singular')
  M[j],M[p]=M[p],M[j];z=iv(M[j][j]);M[j]=[m(z,x) for x in M[j]]
  for i in range(n):
   if i!=j and M[i][j]:z=M[i][j];M[i]=[x^m(z,y) for x,y in zip(M[i],M[j])]
 return [row[n:] for row in M]

def independent(v,rows):
 v=list(v)
 for p,row in rows:
  if v[p]:z=v[p];v=[x^m(z,y) for x,y in zip(v,row)]
 if not any(v):return False
 p=next(i for i,x in enumerate(v) if x);z=iv(v[p]);v=[m(z,x) for x in v];rows.append((p,v));rows.sort();return True

def invbin(cols):
 n=len(cols);rows=[sum(((v>>i)&1)<<j for j,v in enumerate(cols))|(1<<(n+i)) for i in range(n)]
 for j in range(n):
  p=next(i for i in range(j,n) if rows[i]>>j&1);rows[j],rows[p]=rows[p],rows[j]
  for i in range(n):
   if i!=j and rows[i]>>j&1:rows[i]^=rows[j]
 return [r>>n for r in rows]

def apply(rows,v):return sum(((r&v).bit_count()&1)<<i for i,r in enumerate(rows))
def colsrows(cols,nout):return [sum(((v>>i)&1)<<j for j,v in enumerate(cols)) for i in range(nout)]
def compose(form,rows):
 out=0
 for i,row in enumerate(rows):
  if form>>i&1:out^=row
 return out

def padd(a,b):
 out=[0]*max(len(a),len(b))
 for i,v in enumerate(a):out[i]^=v
 for i,v in enumerate(b):out[i]^=v
 return out

def pmul(a,b):
 out=[0]*(len(a)+len(b)-1)
 for i,x in enumerate(a):
  for j,y in enumerate(b):out[i+j]^=m(x,y)
 return out

def peval(a,x,mul=m):
 out=0
 for v in reversed(a):out=mul(out,x)^v
 return out

def deriv(a):return [a[j] if j&1 else 0 for j in range(1,len(a))]
def trim(a):
 a=list(a)
 while a and not a[-1]:a.pop()
 return a

def sf(F,g,A,B):return padd(pmul(F,A),pmul(g,B)),list(B)
def sprod(a,b,curve):
 r,s=a;u,v=b;sv=pmul(s,v)
 return padd(pmul(r,u),pmul(curve,sv)),padd(padd(pmul(r,v),pmul(s,u)),[0]+sv)

def coeff(p):return (p[0]+[0]*11)[:11]+(p[1]+[0]*9)[:9]
def uncoeff(v):return v[:11],v[11:]

def function_eval(p,P,negative=(),pole=20,extension=False):
 r,s=p
 if P is None:return r[pole//2] if len(r)>pole//2 else 0
 x,y=P;mul=f64 if extension else m
 if not extension and P in negative:
  yp=m(x^m(y,iv(x)),1)
  return peval(deriv(r),x)^m(peval(deriv(s),x),y)^m(peval(s,x),yp)
 return peval(r,x,mul)^mul(peval(s,x,mul),y)

def choose_curve():
 for a,b in itertools.product(range(8),range(1,8)):
  pts=[(x,y) for x,y in itertools.product(range(8),repeat=2) if m(y,y)^m(x,y)==pw(x,3)^m(a,m(x,x))^b]
  if len(pts)==13:return a,b,pts+[None]
 raise AssertionError('No14pointcurve')

def tensor8():
 out=[]
 for i in range(3):
  w=m(1<<i,1<<i)
  for j in range(3):
   if i!=j:w^=m(1<<i,1<<j)
  if w:out.append((1<<i,1<<i,w))
 for i in range(3):
  for j in range(i):out.append(((1<<i)|(1<<j),(1<<i)|(1<<j),m(1<<i,1<<j)))
 assert len(out)==6;return out

def tensor64():
 modulus=C.km.GF2Field(6).modulus
 root=next(x for x in range(2,64) if not __import__('functools').reduce(int.__xor__,(pw(x,i,f64) for i in range(7) if modulus>>i&1),0))
 cols=[pw(root,i,f64) for i in range(6)];rows=invbin(cols)
 embed=lambda v:__import__('functools').reduce(int.__xor__,(cols[i] for i in range(6) if v>>i&1),0)
 terms=[(compose(a,rows),compose(b,rows),embed(c)) for a,b,c in kernel(6)]
 assert len(terms)==15
 for a,b in itertools.product(range(64),repeat=2):assert value(terms,a,b)==f64(a,b)
 return terms

def value(terms,a,b):
 out=0
 for l,r,w in terms:
  if (l&a).bit_count()&1 and (r&b).bit_count()&1:out^=w
 return out

def main():
 started=time.monotonic();a,b,rational=choose_curve();curve=[b,0,a,1]
 beta=next(x for x in range(2,4096) if K.mul(K.mul(x,x),x)^x^1==0)
 embeds=[1,beta,K.mul(beta,beta)]
 emb=lambda v:__import__('functools').reduce(int.__xor__,(embeds[i] for i in range(3) if v>>i&1),0)
 xi=next(x for x in range(2,4096) if K.pow(x,64)!=x and C.B._trace(x^emb(a)^K.mul(emb(b),K.pow(K.invert(x),2)))==1)
 # Degree4 overGF8: excludedegree1 and2; degree4 is the only otherdivisor.
 assert K.pow(xi,4096)==xi and K.pow(xi,64)!=xi
 RHS=xi^emb(a)^K.mul(emb(b),K.pow(K.invert(xi),2))
 u=next(x for x in range(4096) if K.mul(x,x)^x==RHS^2048)
 y0=K.mul(xi,u);y1=xi;yQ=y0|(y1<<12)
 assert f24(yQ,yQ)^f24(xi,yQ)==K.pow(xi,3)^K.mul(emb(a),K.mul(xi,xi))^emb(b)
 basiscols=[K.mul(K.pow(xi,i),emb(1<<j)) for i in range(4) for j in range(3)]
 krows=invbin(basiscols)
 def kcoords(z):v=apply(krows,z);return [(v>>(3*i))&7 for i in range(4)]
 def kval(poly):
  out=0
  for c in reversed(poly):out=K.mul(out,xi)^emb(c)
  return out
 def setup(pair):
  (x1,y_1),(x2,y_2)=pair;assert x1!=x2
  F=[m(x1,x2),x1^x2,1];s=m(y_1^y_2,iv(x1^x2));g=[y_1^m(s,x1),s]
  return F,g
 nonzero=[P for P in rational if P and P[0]]
 # The chosen leftpair and its opposites must remain ordinary places for rightsection.
 chosen=None
 for R in itertools.combinations(nonzero,2):
  if R[0][0]==R[1][0]:continue
  F1,g1=setup(R);lam=kval(F1);L=K.mul(lam,K.invert(y1));special=[(x,y^x) for x,y in R]
  def sectionH(z):
   z0,z1=z&4095,z>>12;Bv=K.mul(L,z1)
   Av=z0^K.mul(K.mul(y0^kval(g1),K.invert(y1)),z1)
   return sf(F1,g1,kcoords(Av),kcoords(Bv))
  # Check the explicit sectionmap onallphysicalbasisinputs.
  for bit in range(24):
   pp=sectionH(1<<bit);got=kval(pp[0])^f24(kval(pp[1]),yQ)
   assert got==f24(lam,1<<bit)
  for T in itertools.combinations(nonzero,2):
   if T[0][0]==T[1][0] or any(P in R or P in special for P in T):continue
   F2,g2=setup(T);ilam=K.invert(lam);iF2=K.invert(kval(F2));iy1=K.invert(y1)
   def sectionD(z):
    z0=K.mul(z&4095,ilam);z1=K.mul(z>>12,ilam);Bv=K.mul(z1,iy1)
    Av=K.mul(z0^K.mul(y0^kval(g2),Bv),iF2)
    return sf(F2,g2,kcoords(Av),kcoords(Bv))
   rightforms=[colsrows([function_eval(sectionD(1<<j),S,T,pole=10) for j in range(24)],3) for S in special]
   def right(i,z):return apply(rightforms[i],z)
   def evalk(z,r):return peval(kcoords(z),r)
   M=[]
   for i,S in enumerate(special):
    r=S[0]
    sigcols=[sum(evalk(K.mul(1<<bit,1<<j),r)<<(3*j) for j in range(12)) for bit in range(12)]
    coeffs=[]
    for component in (0,1):
     target=0
     for j in range(12):
      z=1<<j;d1=K.pow(z,2048) if component else 0;d0=K.pow(K.mul(2048,z),2048) if component else K.pow(z,2048)
      rr=right(i,d0|(d1<<12));target|=m(rr,rr)<<(3*j)
     solved=G.solve(target,sigcols);assert solved is not None;coeffs.append(solved)
    M.append(coeffs)
   det=K.mul(M[0][0],M[1][1])^K.mul(M[0][1],M[1][0])
   if det:chosen=(R,T,F1,g1,F2,g2,lam,L,sectionH,sectionD,special,rightforms,M,det);break
  if chosen:break
 assert chosen
 R,T,F1,g1,F2,g2,lam,L,sectionH,sectionD,special,rightforms,M,det=chosen
 # Productspace is generatedconstructively bythetwo8dim RRbases.
 Hb=[sf(F1,g1,[int(j==i) for j in range(4)],[]) for i in range(4)]+[sf(F1,g1,[],[int(j==i) for j in range(4)]) for i in range(4)]
 Db=[sf(F2,g2,[int(j==i) for j in range(4)],[]) for i in range(4)]+[sf(F2,g2,[],[int(j==i) for j in range(4)]) for i in range(4)]
 outbasis=[];rows=[]
 for h,d in itertools.product(Hb,Db):
  z=coeff(sprod(h,d,curve))
  if independent(z,rows):outbasis.append(uncoeff(z))
 assert len(outbasis)==16
 closed=[(x,y) for x,y in itertools.product(range(64),repeat=2) if x>=8 or y>=8 if f64(y,y)^f64(x,y)==pw(x,3,f64)^f64(a,f64(x,x))^b]
 selectedplace=None
 for point in closed:
  evalmatrix=[[function_eval(f,P,R+T,pole=20) for f in outbasis] for P in rational]
  extra=[function_eval(f,point,extension=True) for f in outbasis]
  evalmatrix += [[z&7 for z in extra],[z>>3 for z in extra]]
  try:inverse=matinv(evalmatrix)
  except ValueError:continue
  selectedplace=point;break
 assert selectedplace
 outQ=[kval(f[0])^f24(kval(f[1]),yQ) for f in outbasis]
 weights=[]
 for j in range(16):
  w=0
  for k in range(16):w^=f24(emb(inverse[k][j]),outQ[k])
  weights.append(w)
 inputH=[sectionH(1<<j) for j in range(24)];inputD=[sectionD(1<<j) for j in range(24)]
 leftrows=[colsrows([function_eval(f,P,R,pole=10) for f in inputH],3) for P in rational]
 rightrows=[colsrows([function_eval(f,P,T,pole=10) for f in inputD],3) for P in rational]
 # Fullbase99 tensorfirst, independentlycheckedbeforecorrelationreplacement.
 base=[];t8=tensor8();t64=tensor64()
 for index,(left,right) in enumerate(zip(leftrows,rightrows)):
  for l,r,o in t8:base.append((compose(l,left),compose(r,right),f24(weights[index],emb(o))))
 lr64=colsrows([function_eval(f,selectedplace,extension=True) for f in inputH],6)
 rr64=colsrows([function_eval(f,selectedplace,extension=True) for f in inputD],6)
 out64=lambda z:f24(weights[14],emb(z&7))^f24(weights[15],emb(z>>3))
 for l,r,o in t64:base.append((compose(l,lr64),compose(r,rr64),out64(o)))
 assert len(base)==99
 for i,j in itertools.product(range(24),repeat=2):assert value(base,1<<i,1<<j)==f24(1<<i,1<<j)
 # TwoGF12 productsuseordinary7pointinterpolation withthetwo specialpoints included.
 special_x=[P[0] for P in special];omit=next(x for x in range(8) if x not in special_x);points=[x for x in range(8) if x!=omit]
 V=matinv([[pw(x,k) for k in range(7)] for x in points]);kw=[]
 for j in range(7):kw.append(kval([V[k][j] for k in range(7)]))
 idet=K.invert(det);invM=[[K.mul(M[1][1],idet),K.mul(M[0][1],idet)],[K.mul(M[1][0],idet),K.mul(M[0][0],idet)]];iL=K.invert(L)
 def coord(z,i):
  zz=f24(z,z);return K.mul(M[i][0],zz&4095)^K.mul(M[i][1],zz>>12)
 def extraweight(i,k):
  a=K.mul(K.mul(invM[0][i],iL),k);b=K.mul(K.mul(invM[1][i],iL),k);return a|(b<<12)
 extra_left=[colsrows([peval(kcoords(K.mul(L,(1<<j)>>12)),p) for j in range(24)],3) for p in points]
 extra_right=[[colsrows([peval(kcoords(coord(1<<j,i)),p) for j in range(24)],3) for p in points] for i in range(2)]
 terms=[];shared=[];correlated=json.loads(Path(__file__).with_name('reopen_correlated_gf8.json').read_text())['tensor_terms']
 for index,(left,right) in enumerate(zip(leftrows,rightrows)):
  if rational[index] in special:continue
  for l,r,o in t8:terms.append((compose(l,left),compose(r,right),f24(weights[index],emb(o))))
 for l,r,o in t64:terms.append((compose(l,lr64),compose(r,rr64),out64(o)))
 for i,S in enumerate(special):
  idx=rational.index(S);pindex=points.index(S[0]);alpha=extra_left[pindex];betarows=rightrows[idx]
  # Verifyleftandrightpairalignments coefficientbycoefficient.
  for j in range(24):
   assert apply(leftrows[idx],1<<j)==m(S[0],apply(alpha,1<<j))
   z=apply(betarows,1<<j);assert apply(extra_right[i][pindex],1<<j)==m(z,z)
  for term in correlated:
   out1=term['output']&7;out2=term['output']>>3
   output=f24(weights[idx],emb(m(S[0],out1)))|(f24(extraweight(i,kw[pindex]),emb(out2))<<24)
   terms.append((compose(term['left'],alpha),compose(term['right'],betarows),output))
  shared.append(dict(point=S,main_index=idx,extra_coordinate=i,extra_point_index=pindex))
  for j,p in enumerate(points):
   if j==pindex:continue
   for l,r,o in t8:terms.append((compose(l,extra_left[j]),compose(r,extra_right[i][j]),f24(extraweight(i,kw[j]),emb(o))<<24))
 assert len(terms)==173
 for i,j in itertools.product(range(24),repeat=2):
  H,D=1<<i,1<<j;want=f24(H,D)|(f24(H>>12,f24(D,D))<<24)
  assert value(terms,H,D)==want,(i,j,value(terms,H,D),want)
 rng=random.Random(2026111391)
 for _ in range(1024):
  H=rng.randrange(1<<24);D=rng.randrange(1<<24)
  assert value(terms,H,D)==f24(H,D)|(f24(H>>12,f24(D,D))<<24)
 report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='EXACT_173TERM_ASYMMETRIC_ELLIPTIC_JOINT_TENSOR_OWN_DERIVATION',map='low24=H*D;high24=H_hi*D^2',field24_delta=2048,GF8_polynomial=11,GF8_embedding_beta=beta,curve=dict(equation='y^2+x*y=x^3+a2*x^2+a6',a2=a,a6=b,rational_points=rational,closed_degree2_point=selectedplace),degree8_point=dict(x=xi,y=yQ),left_divisor_negative_points=R,right_divisor_negative_points=T,left_public_scale=lam,left_high_common_scale=L,right_extra_K_coordinates=M,right_coordinate_determinant=det,GF12_interpolation_points=points,shared_sites=shared,base_GF24_rank=99,base_terms=base,base_left_rows=leftrows,base_right_rows=rightrows,base_output_weights=weights,total_rank=173,basis_pair_checks=576,random_checks=1024,terms=terms,tensor_sha256=hashlib.sha256(json.dumps(terms,separators=(',',':')).encode()).hexdigest(),seconds=time.monotonic()-started,limitations=['This is an exact algebraic tensor, not a native quantumcomponent or a full decoder.','A usefulcaller mustactuallyneedbothH*D andH_hi*D^2; ordinary99TGF24queries do not.','No wholedecoder savings or failurelaw claimed.'])
 Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('terms','base_terms','base_left_rows','base_right_rows','base_output_weights')},indent=2))
if __name__=='__main__':main()
