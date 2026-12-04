"""Resurrect the measured inverse-product wire using the last low-pressure native corridor."""
from map import *
sys.path.insert(0,str(HERE.parent));from bank import Basis
def fit(n=8192,seed=1944):
    tables=[];H=0;full=0
    def visit(row,op,q,b,rr,m,F):
        nonlocal H,full
        if row==26015:H=q[35];full=F
        if 28007<=row<=28618 and op.name in ('CCX','HMR','SWAP','CSWAP','X','CX'):
            tables.append((row,q.copy()))
    scan.run(n,seed,visit)
    B=Basis();B.add(full,('ONE',))
    for r,q in tables:
        if r>=28572:break
        for j,t in enumerate(q):B.add(t,(r,j))
    print('linearports',len(B.src),'free target',B.sol(H),flush=True)
    def norm(x):
        for bb,(u,c)in sorted(B.b.items(),reverse=True):
            if x>>(bb-1)&1:x^=u
        return x
    # Select unique on-wire quadratic terms, then decompose a cheaper accumulator across physical time.
    C=Basis();T=norm(H);seen=set()
    for r,q in tables:
        if r>28572:break
        for i,t in enumerate(q):
            if t in seen:continue
            seen.add(t)
            for j,p in enumerate(q):
                if i==j:continue
                z=norm(t&p)
                if z==T:
                    print('one paid',r,i,j,'Clifford',B.sol(H^(t&p)),flush=True);return
                C.add(z,(r,i,j))
    s=C.sol(T);print('quadratic expression',None if s is None else (len(s),s[:12]),flush=True)
if __name__=='__main__':fit()
