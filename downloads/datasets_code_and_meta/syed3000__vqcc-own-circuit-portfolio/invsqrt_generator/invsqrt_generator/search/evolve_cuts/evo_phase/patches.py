"""Compress phase-exception transpositions by shearing a word once per Hamming difference."""
from pathlib import Path
import json,sys
from collections import defaultdict
import numpy as np
HERE=Path(__file__).resolve().parent;BASE=HERE.parent/'anchor8_numeric/integer'
sys.path.insert(0,str(BASE))
import emit_nw as G
def encoded(q,J):
    n=np.arange(16*q*q,16*(q+1)**2,dtype=np.int64);v=q-256;t=(n-4*(2*q+1)**2+8192)&16383;ww=J['weights'][v];W=np.full(len(n),ww[0],np.int64)
    for i,x in enumerate(ww):W+=(1-2*((t>>i)&1))*x
    y=W//2;A=J['anchor'][v];c=np.asarray(J['c'][A[1]])
    return (y+c[np.where(y<0,~y,y)>>J['drop']]+A[2]+8192)&262143
def shortmask(X,target,pivot):
    # Isolate a single unordered pair on the reachable word set. Drop redundant controls greedily.
    test=X^target;possible=test!=0;cs=[]
    while possible.any():
        rem=test[possible];counts=[int(np.count_nonzero(rem&(1<<k))) if k!=pivot else 0 for k in range(18)]
        pick=int(np.argmax(counts));assert counts[pick]>0
        cs.append(pick);possible&=(test&(1<<pick))==0
    return cs
def permutations(J,w,v,sp):
    out=[];groups=defaultdict(list)
    for q,a,b in J['phase_patches']:groups[q].append((a,b))
    for addr,pairs in groups.items():
        word=encoded(256+addr,J)
        h=G.match(v,addr,sp[0],sp[1:]);out+=h
        for a,b in pairs:
            delta=a^b; piv=(delta&-delta).bit_length()-1
            sh=[G.gate('CX',w[piv],w[j]) for j in range(18) if j!=piv and delta>>j&1]
            other=delta^(1<<piv);aff=word^(((word>>piv)&1)*other);ta=a^(((a>>piv)&1)*other)
            # Remove pivot influence to identify both endpoints.
            coords=aff&~(1<<piv);target=ta&~(1<<piv);controls=shortmask(coords,target,piv)
            idx=np.ones(len(word),dtype=bool)
            for k in controls:idx&=(((aff^ta)>>k)&1)==0
            hit=word[idx];assert np.all((hit==a)|(hit==b)) and np.count_nonzero(hit==a)==1
            packed=sum(((ta>>k)&1)<<j for j,k in enumerate(controls))|(1<<len(controls))
            out+=sh+G.match([w[k] for k in controls]+[sp[0]],packed,w[piv],sp[1:])+sh[::-1]
            word[idx]^=delta
        out+=h[::-1]
    return out
def build():
    J=json.loads((BASE/'model_nw.json').read_text());G.transpositions=permutations;F,U,L=G.build(J)
    dest=HERE/'shear';dest.mkdir(exist_ok=True)
    for name,ops in [('forward',F),('inverse',U)]:
        (dest/(name+'.kmx')).write_text('\n'.join(ops)+'\n');c=G.section(ops);L[name]=dict(ops=len(c),toffoli_like=c.operation_statistics().num_toffoli_like)
    (dest/'loader_layout.json').write_text(json.dumps(L,indent=2));print(L['forward'],L['inverse'],flush=True)
if __name__=='__main__':build()
