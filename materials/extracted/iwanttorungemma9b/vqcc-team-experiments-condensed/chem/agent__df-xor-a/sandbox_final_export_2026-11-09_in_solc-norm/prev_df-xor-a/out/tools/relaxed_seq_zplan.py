"""Sequence cache planner requiring closure only at compute/erase events."""
from __future__ import annotations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from seq_zplan import LIN, NL, factorizations


def solve_relaxed(needs, P, cap=8, time_limit=120.0, verbose=False):
    needs = [frozenset(n) for n in needs]
    uniq = sorted(set(needs), key=lambda s: (len(s), sorted(s)))
    uniq = [u for u in uniq if u]
    uniq = [u for u in uniq if not any(u < v for v in uniq)]
    nv = 0
    def new(n=1):
        nonlocal nv
        ids = list(range(nv, nv+n)); nv += n
        return ids if n != 1 else ids[0]
    X = {(i,m): new() for i in range(P) for m in NL}
    C = {(i,m): new() for i in range(P) for m in NL}
    D = {(i,m): new() for i in range(1,P) for m in NL}
    W = {(u,i): new() for u in range(len(uniq)) for i in range(P)}
    FN = {(i,m,f): new() for i in range(P) for m in NL for f in factorizations(m)}
    FD = {(i,m,f): new() for i in range(1,P) for m in NL for f in factorizations(m)}
    FE = {(m,f): new() for m in NL for f in factorizations(m)}
    rows=[]; cols=[]; vals=[]; lo=[]; hi=[]; r=0
    def add(coefs, lower, upper):
        nonlocal r
        for col,val in coefs:
            rows.append(r); cols.append(col); vals.append(val)
        lo.append(lower); hi.append(upper); r+=1
    # Live cache cap and exact addition/removal indicators.
    for i in range(P):
        add([(X[i,m],1) for m in NL],0,cap)
        for m in NL:
            prev = X[i-1,m] if i else None
            add([(C[i,m],1),(X[i,m],-1)]+([(prev,1)] if i else []),0,np.inf)
            add([(C[i,m],1),(X[i,m],-1)],-np.inf,0)
            if i:
                add([(C[i,m],1),(prev,1)],-np.inf,1)
    for i in range(1,P):
        for m in NL:
            prev,cur=X[i-1,m],X[i,m]
            add([(D[i,m],1),(prev,-1),(cur,1)],0,np.inf)
            add([(D[i,m],1),(prev,-1)],-np.inf,0)
            add([(D[i,m],1),(cur,1)],-np.inf,1)
    # New masks need a factorization from the next live set.
    for i in range(P):
        for m in NL:
            fs=[FN[i,m,f] for f in factorizations(m)]
            add([(C[i,m],1)]+[(f,-1) for f in fs],-np.inf,0)
            for f in factorizations(m):
                for p in set(f):
                    if p not in LIN:
                        add([(FN[i,m,f],1),(X[i,p],-1)],-np.inf,0)
    # Dropped masks need a factorization in the old live set.  The emitter
    # erases children before parents, so simultaneous drops are admissible.
    for i in range(1,P):
        for m in NL:
            fs=[FD[i,m,f] for f in factorizations(m)]
            add([(D[i,m],1)]+[(f,-1) for f in fs],-np.inf,0)
            for f in factorizations(m):
                for p in set(f):
                    if p not in LIN:
                        add([(FD[i,m,f],1),(X[i-1,p],-1)],-np.inf,0)
    # Final cache erasure after the last product phase.
    for m in NL:
        fs=[FE[m,f] for f in factorizations(m)]
        add([(X[P-1,m],1)]+[(f,-1) for f in fs],-np.inf,0)
        for f in factorizations(m):
            for p in set(f):
                if p not in LIN:
                    add([(FE[m,f],1),(X[P-1,p],-1)],-np.inf,0)
    # Every monomial need is covered by some live phase.
    for u,need in enumerate(uniq):
        add([(W[u,i],1) for i in range(P)],1,np.inf)
        for i in range(P):
            for m in need:
                add([(W[u,i],1),(X[i,m],-1)],-np.inf,0)
    A=coo_matrix((vals,(rows,cols)),shape=(r,nv)).tocsc()
    cost=np.zeros(nv)
    for v in C.values(): cost[v]=1
    res=milp(cost,integrality=np.ones(nv),bounds=Bounds(np.zeros(nv),np.ones(nv)),
             constraints=LinearConstraint(A,lo,hi),
             options={'time_limit':time_limit,'mip_rel_gap':0.0,'disp':verbose})
    if res.x is None:
        return {'feasible':False,'status':res.message,'bound':getattr(res,'mip_dual_bound',None),
                'n_unique_needs':len(uniq)}
    phases=[tuple(m for m in NL if res.x[X[i,m]]>.5) for i in range(P)]
    phases=[s for s in phases if s]
    computes=sum(len(set(phases[i])-(set(phases[i-1]) if i else set())) for i in range(len(phases)))
    return {'feasible':True,'phases':phases,'computes':computes,'status':res.message,
            'bound':getattr(res,'mip_dual_bound',None),'n_unique_needs':len(uniq),
            'active_phases':len(phases)}
