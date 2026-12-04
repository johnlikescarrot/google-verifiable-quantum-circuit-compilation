"""Extract actual phase polynomials of both earlier dirty-target sandwiches, then seek a clean equivalent stage."""
from accum import *
from functools import reduce
from operator import xor
P=1<<43

def mul(a,b):
 out=set()
 for x in a:
    for y in b:out^={x|y}
 return out

def factors(l,h,bit,flag):
 def state(withp):
    q=[{1<<j} for j in range(43)];cl={bit:flag,13041:1,13043:1};st=[1];p=set();cc=[]
    for i in range(l,h+1):
       o=ops[i];u=o.qs;t=o.name;enabled=st[-1] and (o.cond is None or cl.get(o.cond,0))
       if t=='PUSH_CONDITION':st.append(enabled)
       elif t=='POP_CONDITION':st.pop()
       elif not enabled:continue
       elif t=='BIT_INVERT':cl[o.bs[0]]=1-cl.get(o.bs[0],0)
       elif t=='X':q[u[0]]^={0}
       elif t=='CX':q[u[1]]^=q[u[0]]
       elif t=='CCX':
          assert i in (l,h)
          if withp:q[u[2]]^={P}
       elif t=='Z':p^=q[u[0]]
       elif t=='CZ':p^=mul(q[u[0]],q[u[1]])
       elif t=='CCZ':
          if withp:cc.append([q[j].copy() for j in u])
       else:raise ValueError(o.line)
    return q,p,cc
 old,op,cc=state(1);new,np,_=state(0);assert old==new and len(cc)==1;cf=cc[0];idx=next(j for j,s in enumerate(cf) if P in s);T=cf.pop(idx)^{P};C,D=cf;E={x^P for x in op^np};assert all(x&P for x in op^np);assert all(x.bit_count()<=1 for x in T|C|D|E)
 def ids(c):return sorted(x.bit_length()-1 for x in c)
 a,b,_=ops[l].qs;res=[[a],[b],ids(C),ids(D),ids(T),ids(E)];return res

N=65536;R=(16990,17106);ends=[17040,17149];fb={16990:13035,17106:13040};S={};at={};queue=set();last=0;prev=0
for i,o in ops.items():
 if not 15785<=i<=18450:continue
 if o.name in ('CCX','CCZ','HMR','CSWAP') or prev or (not scope[i] and i-last>40):queue.add(i);last=i
 prev=o.name in ('CCX','HMR','CSWAP')
def v(i,o,q,b,rec,m,one):
 if i in queue and (o.cond is None or not scope[i]):S[i]=(q.copy(),m if scope[i] else one)
 if i in R:at[i]=(q.copy(),m,b.copy())
scan.run(N,887615,v);out={}
for rt,ed in zip(R,ends):
 q0,orig,cl=at[rt];fc=fb[rt];one=(1<<N)-1
 for flag in (0,1):
    fs=factors(rt,ed,fc,flag);print(rt,flag,fs,flush=True);m=orig&(cl[fc] if flag else ~cl[fc]);X=[reduce(xor,[one if j<0 else q0[j] for j in coords],0) for coords in fs];res=[]
    for i,(q,g) in S.items():
       if rt<=i<=ed or m&~g:continue
       B=Basis();B.add(m,-1);clean=[]
       for j,p in enumerate(q):
          z=B.sol(p&m)
          if z is not None:clean.append((j,z))
          B.add(p&m,j)
       if not clean:continue
       forms=[B.sol(x&m) for x in X];
       if any(s is None for s in forms):continue
       res.append(dict(row=i,clean=clean,forms=forms,mask=flag))
    out[f'{rt}_{flag}']=res;print('found',len(res),'best',sorted(res,key=lambda e:sum(map(len,e['forms']))+min(len(z[1]) for z in e['clean']))[:1],flush=True)
(H/'early_quarts.json').write_text(json.dumps(out))
