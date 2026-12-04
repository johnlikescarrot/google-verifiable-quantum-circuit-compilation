"""Evolve three-AND target restorations over native data and the bank's live nonlinear witnesses."""
from cubesolve import *
import time
def solve():
 K,F,CC,Y,ncare=get()
 b=Basis();b.add(F,'one')
 for k,z in K.items():b.add(z,k)
 keys=[k for k in b.src if k!='one'];vec=[K[k]for k in keys];n=len(keys)
 Q=basis(dict(zip(keys,vec)),F);nf=nf_func(Q);T=nf(Y)
 print('residual degree',bool(T),'quadratic dim',len(Q.src),'input dim',n,flush=True)
 xs=[0];sets=[()]
 for j,x in enumerate(vec):xs += [z^x for z in xs];sets +=[s+(j,)for s in sets]
 # Normalize every pure triple once for fast inlining across sparse factors.
 norm3=[[[nf(x&y&z)for z in vec]for y in vec]for x in vec]
 good=[];tested=0;seen=set();start=time.time();cand=sorted(range(1,1<<n),key=lambda w:(len(sets[w]),w))
 for ii,u in enumerate(cand):
    if len(sets[u])>3:break
    node=[[reduce(xor,(norm3[i][j][k]for i in sets[u]))for k in range(n)]for j in range(n)]
    for v in cand[:ii]:
      prod=xs[u]&xs[v]
      if prod in seen:continue
      seen.add(prod);tested+=1
      cols=[reduce(xor,(node[j][k]for j in sets[v]))for k in range(n)]
      q=Basis()
      for k,z in enumerate(cols):q.add(z,k)
      cc=q.sol(T)
      if cc is None:continue
      # Build full kernel of possible outer factors that realize the desired cubic chart.
      qb=Basis();null=[]
      for j,z in enumerate(cols):
          r,co=qb.reduce(z);label=1<<j
          if r:qb.add(z,label)
          else:
             for k,coef in enumerate(qb.src):
                 if co>>k&1:label^=coef
             null.append(label)
      iC=sum(1<<j for j in cc);pool=[iC]
      for z in null: pool +=[m^z for m in pool]
      for c in pool:
         good.append((u,v,c))
      if len(good)>40000:print('stopped large cubic class',len(good));return
 print('checked',tested,'matches',len(good),'in',time.time()-start,flush=True)
 caches={};qmap=[[vec[i]&vec[j] for j in range(n)]for i in range(n)]
 for u,v,c in good:
    H=xs[u]&xs[v];C=xs[c];yy=Y^(H&C)
    # All H and C*affine terms are free alongside the two cubic gates.
    B=Basis();B.add(F,('one',))
    for k,x in zip(keys,vec):B.add(x,('lin',k))
    B.add(H,('H',))
    for k,x in zip(keys,vec):B.add(C&x,('inner',k))
    nr=nf_func(B);goal=nr(yy)
    candidates=cand[:1000]
    pair=[[nr(x)for x in row]for row in qmap]
    for w in candidates:
        Bd=Basis()
        for j in range(n):Bd.add(reduce(xor,(pair[i][j]for i in sets[w])),j)
        zz=Bd.sol(goal)
        if zz is not None:
            jz=sum(1<<j for j in zz);cost=3 if jz else 2
            ext=B.sol(yy^(xs[w]&xs[jz]));disp=lambda m:[keys[j]for j in sets[m]]
            sol=dict(cost=cost,u=disp(u),v=disp(v),c=disp(c),w=disp(w),z=disp(jz),extra=ext)
            print('FOUND',sol,flush=True);(HERE/'bank_three.json').write_text(json.dumps(sol,indent=1)+'\n');return sol
 print('no compact decomposition in tested residuals')
if __name__=='__main__':solve()
