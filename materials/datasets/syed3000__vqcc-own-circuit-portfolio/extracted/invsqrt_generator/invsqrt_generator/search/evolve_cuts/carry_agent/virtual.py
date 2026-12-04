"""Compute exact Clifford/HMR side payments and synthetic cubic phases for local dead CCX."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scan import SRC,parse_line,solve
HERE=Path(__file__).resolve().parent
lines=SRC.read_text().splitlines()
ops=[None]+[parse_line(s) for s in lines]
scope={};stack=[]
for k,z in enumerate(ops):
    if not z:continue
    scope[k]=tuple(stack)
    if z.name=='PUSH_CONDITION':stack.append(k)
    if z.name=='POP_CONDITION':stack.pop()
C=1<<43
out=[]
def affine_terms_sol(q,x):
    cols=[C]+[(v or 0) for v in q]
    sol=solve(cols,x)
    return None if sol is None else [-1 if j==0 else j-1 for j in sol]
def phase_and(A,B,flag):
    from collections import Counter
    v=Counter(tuple(sorted(set(w for w in (a,b) if w>=0))) for a in A for b in B)
    return [('NEG' if not e else ('Z' if len(e)==1 else 'CZ')+' '+ ' '.join('q'+str(x) for x in e))+f' if b{flag}' for e,n in v.items() if n%2]
for i,o in enumerate(ops):
    if not o or o.name!='CCX' or o.cond is not None or 8400<=i<=9500:continue
    a,b,t=o.qs;D={t};F=0;cor={};q=[1<<x for x in range(43)]
    for k in range(i+1,min(len(ops),i+2200)):
        z=ops[k];u=z.qs; n=z.name
        if scope[k][:len(scope[i])]!=scope[i] or 8400<=k<=9500:break
        un=scope[k]==scope[i] and z.cond is None
        f=D.intersection(u)
        if n=='X':
            q[u[0]]=None if q[u[0]] is None or not un else q[u[0]]^C
        elif n=='CX':
            if u[0] in D:
                if not un:break
                D.symmetric_difference_update([u[1]])
            q[u[1]]=None if q[u[1]] is None or q[u[0]] is None or not un else q[u[1]]^q[u[0]]
        elif n=='SWAP':
            if not un:
                if f:break
                q[u[0]]=q[u[1]]=None
            else:
                if len(f)==1:D.symmetric_difference_update(u)
                q[u[0]],q[u[1]]=q[u[1]],q[u[0]]
        elif n=='CCX':
            if D.intersection(u[:2]):break
            q[u[2]]=None
        elif n=='CSWAP':
            if u[0] in D or len(f)==1:break
            q[u[1]]=q[u[2]]=None
        elif n=='HMR':
            if f:
                if not un:break
                D.remove(u[0]);q[u[0]]=0
                A=affine_terms_sol(q,1<<a);B=affine_terms_sol(q,1<<b)
                if A is None or B is None:break
                cor[k]=phase_and(A,B,z.bs[0])
            q[u[0]]=0 if un else None
        elif n=='Z' and f:
            if not un:break
            F^=C
        elif n=='CZ' and f:
            if not un:break
            x,y=u;missing=False
            if x in D:
                if q[y] is None:break
                F^=q[y]
            if y in D:
                if q[x] is None:break
                F^=q[x]
            if x in D and y in D:F^=C
        elif n in ('CCZ','Z_POW') and f:break
        if not D:
            out.append(dict(row=i,a=a,b=b,L=[j for j in range(43) if F>>j&1],constant=int(bool(F&C)),after=cor,stop=k))
            break
(HERE/'virtual.json').write_text(json.dumps(out,indent=1));print(len(out),len([v for v in out if not v['L']]),flush=True)
