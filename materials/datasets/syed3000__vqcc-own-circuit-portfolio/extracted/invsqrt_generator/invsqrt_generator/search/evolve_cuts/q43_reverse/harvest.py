"""Find quadratic D6 features already present in the arithmetic before the phase bank."""
from accum import *
import numpy as np
D=[sum(((k>>j)&1)<<k for k in range(64)) for j in range(6)]
def classify(vec,cells):
 sig=0
 for k,m in enumerate(cells):
    v=vec&m
    if v==m:sig|=1<<k
    elif v:return None
 return sig
def harvest():
 N=32768;st={};bfaces={};stop=35850
 def collect(i,o,q,b,rec,act,full):
    if 29500<=i<=34538 and o.name in ('CCX','CSWAP','HMR'):
        st[i]=(act,tuple(q),o)
    if i==stop:
        base=[q[j] for j in D6]
        for s in range(64):
            m=full
            for j,z in enumerate(base):m&=z if s>>j&1 else ~z
            bfaces[s]=m
 scan.run(N,321562,collect);features=[];obs=set()
 for i,(act,q,o) in st.items():
    cs=[act&m for m in bfaces.values()]
    if min(x.bit_count() for x in cs)<2:continue
    cand=[('wire',j,x) for j,x in enumerate(q)]
    if o.name=='CCX':
        a,b,t=o.qs;cand+=[('delta',t,q[a]&q[b])]
    for mode,j,v in cand:
        k=classify(v,cs)
        if k is None:continue
        tr=anf(k);nonlinear=[z for z in tr if z.bit_count()>1]
        if not nonlinear or max(z.bit_count() for z in nonlinear)>2:continue
        item=(i,mode,j)
        features.append([i,mode,j,k,act.bit_count()/N]);obs.add(tuple(nonlinear))
 (H/'d6features.json').write_text(json.dumps(features));print('occurrences',len(features),'distinct quadratic parts',len(obs),[list(t) for t in obs],flush=True)
if __name__=='__main__':harvest()
