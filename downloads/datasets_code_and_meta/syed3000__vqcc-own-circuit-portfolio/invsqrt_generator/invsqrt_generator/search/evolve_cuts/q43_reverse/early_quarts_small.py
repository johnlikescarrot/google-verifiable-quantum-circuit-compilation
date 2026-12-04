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

