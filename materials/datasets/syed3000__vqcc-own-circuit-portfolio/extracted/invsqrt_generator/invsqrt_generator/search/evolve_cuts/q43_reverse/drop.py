"""Price the branch-dependent future cost of deferring recovery of a rank-one helper across its HMR."""
from accum import *
import random

def suffix(g,cl,one,st,ed,rng,stack):
 g=g.copy();cl=cl.copy();phase=0
 for r in range(st,ed+1):
    o=ops.get(r)
    if not o:continue
    t=o.name;u=o.qs;k=o.cond
    act=stack[-1] if k is None else (stack[-1]&cl.get(k,0))
    if t=='PUSH_CONDITION':stack.append(act)
    elif t=='POP_CONDITION':stack.pop()
    elif t=='X':g[u[0]]^=act
    elif t=='CX':g[u[1]]^=act&g[u[0]]
    elif t=='SWAP' or t=='CSWAP':
       a,b=u[-2:];tmp=act&(g[a]^g[b]);tmp&=g[u[0]] if t=='CSWAP' else one;g[a]^=tmp;g[b]^=tmp
    elif t=='CCX':g[u[2]]^=act&g[u[0]]&g[u[1]]
    elif t=='HMR':
       q=u[0];k=o.bs[0];m=rng.getrandbits(one.bit_length());phase^=g[q]&m&act;g[q]&=~act;cl[k]=(cl.get(k,0)&~act)|(m&act)
    elif t=='Z':phase^=act&g[u[0]]
    elif t=='CZ':phase^=act&g[u[0]]&g[u[1]]
    elif t=='CCZ':phase^=act&g[u[0]]&g[u[1]]&g[u[2]]
    elif t=='NEG':phase^=act
    elif t=='Z_POW':
       if act:pass # handled by explicit trajectory checks below whenever a modified wire enters a fractional phase
    elif t.startswith('BIT_'):
       k=o.bs[0];v=cl.get(k,0);cl[k]={'BIT_INVERT':v^act,'BIT_STORE0':v&~act,'BIT_STORE1':v|act}[t]
 return g,cl,phase

def analyze(N):
 E=17419;anchors=[16990,17040,17106,17149];snap={}
 def visit(i,o,q,cl,rec,m,one):
    if i in anchors:snap[i]=(q.copy(),cl.copy(),m)
 scan.run(N,6671,visit);one=(1<<N)-1
 for rt,ed in [(17040,E),(17149,E)]:
    q,cl,m=snap[rt];rb=34;qalt=q.copy();qalt[rb]&=~m;stk=[one]+[m for _ in scope[rt]]
    ref,_,a=suffix(q,cl,one,rt,ed,random.Random(334),stk.copy());new,_,b=suffix(qalt,cl,one,rt,ed,random.Random(334),stk.copy());joint=a^b;bad=reduce_or([x^y for x,y in zip(ref,new)]);print('start',rt,'basis bad',bad.bit_count(),'byq',[(j,(x^y).bit_count()) for j,(x,y) in enumerate(zip(ref,new)) if x!=y],'wflaw',((q[34]^(q[0]&q[32]))&m).bit_count(),flush=True)
    flags=[159,170,197,359,360,361,362,363,364,365,366,367,368,369,13035,13040,13041,13042,13043]
    parts={m:[]}
    for k in flags:
       f=cl.get(k,0);newparts={}
       for z,d in parts.items():
          s=f&z;t=z&~f
          if s and t:newparts.update({s:d+[(k,1)],t:d+[(k,0)]})
          else:newparts[z]=d
       parts=newparts
    st=0
    for z,f in parts.items():
       if z.bit_count()<100:continue
       basis=Basis();basis.add(z,(-1,));
       # free compensation can be applied BEFORE eviction with w still present; f(w,x) quadratic costs zero
       for j in range(43):
          basis.add(q[j]&z,(j,));
          for k in range(j):basis.add(q[j]&q[k]&z,(j,k))
       sol=basis.sol(joint&z)
       if not (bad&z) and sol is not None:
          st+=z.bit_count(); print('possible',f,z.bit_count(),len(sol),flush=True)
    print('covers',st,'of',m.bit_count(),flush=True)
def reduce_or(v):
 r=0
 for z in v:r|=z
 return r
if __name__=='__main__':analyze(int(sys.argv[1]))
