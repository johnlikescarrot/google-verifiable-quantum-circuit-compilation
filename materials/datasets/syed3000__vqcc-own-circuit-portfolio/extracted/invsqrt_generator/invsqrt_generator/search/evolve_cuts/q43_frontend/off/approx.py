"""Test actual target phase and returned data for tolerant one- and two-gate deletions."""
from pairs import *
from math import isqrt
import numpy as np
from pathlib import Path
BMARK=HERE.parent/'rounding'
def raw(xs,small,prog,items,per_shot=False,toggle=False,probes=None,data_only=False,affine=None):
    n=len(xs);tile=sum(1<<(j*n) for j in range(len(items)+1))
    q=[int.from_bytes(np.packbits((xs>>j)&1,bitorder='little').tobytes(),'little')*tile if j<22 else 0 for j in range(43)]
    pos={}
    for k,terms in enumerate(items,1):
        for i in terms:pos[i]=pos.get(i,0)|(small<<(k*n))
    units=(1<<64)
    def bits(word):return np.unpackbits(np.frombuffer(word.to_bytes((n*(len(items)+1))//8,'little'),np.uint8),bitorder='little').reshape(len(items)+1,n)
    fine=[];lo=mid=sign=0
    for i,op,ww,gg,v in prog:
        g=gg*tile
        if i in pos:
            if probes is not None:probes[i]=[a&small for a in q]
            if affine is not None:
                # Mutations replace the old gate by an affine update of the current chart.
                for j,terms in affine[i]:
                    mask=g&(small<<(n*j));value=0
                    for term in terms:
                        if not term:value^=mask
                        elif len(term)==1:value^=q[term[0]]&mask
                        else:value^=(q[term[0]]^q[term[1]])&mask
                    q[ww[-1]]^=value
                    if op=='CSWAP':q[ww[-2]]^=value
                g&=~pos[i]
            elif not toggle:g&=~pos[i]
            elif op=='CCX':q[ww[2]]^=g&pos[i]
            elif op=='CSWAP':
                f=g&pos[i];q[ww[1]]^=f;q[ww[2]]^=f
            elif op=='CCZ':sign^=g&pos[i]
        if op=='X':q[ww[0]]^=g
        elif op=='CX':q[ww[1]]^=g&q[ww[0]]
        elif op=='CCX':q[ww[2]]^=g&q[ww[0]]&q[ww[1]]
        elif op in ('SWAP','CSWAP'):
            a,b=ww[-2:];d=(q[a]^q[b])&g
            if op=='CSWAP':d&=q[ww[0]]
            q[a]^=d;q[b]^=d
        elif op=='HMR':sign^=(v*tile)&q[ww[0]];q[ww[0]]&=~g
        else:
            for a in ww:g&=q[a]
            if op!='Z_POW':sign^=g
            elif v is None:fine.append((g,int(OPS[i].exp*(1<<63))%units))
            else:
                if v&1:carry=lo&g;lo^=g;sign^=mid&carry;mid^=carry
                if v&2:sign^=mid&g;mid^=g
                if v&4:sign^=g
    bad=0
    for z in q:bad|=z^((z&small)*tile)
    if data_only:
        return [hashlib.blake2b(b''.join(((z>>(n*j)&small)^(z&small)).to_bytes(n//8,'little') for z in q),digest_size=12).hexdigest() for j in range(1,len(items)+1)]
    incorrect_bits=bits(bad).astype(bool)
    live=(np.ones(len(items)+1,bool) if per_shot else ~np.any(incorrect_bits,axis=1))
    if not np.any(live[1:]):return []
    out=np.zeros((live.sum(),n),np.uint64)
    for z,wt in fine+[(lo,1<<61),(mid,1<<62),(sign,1<<63)]:out+=bits(z)[live].astype(np.uint64)*np.uint64(wt)
    rt=[isqrt((1<<130)//int(x)) for x in xs];tar=np.array([(((z+1)>>1)%units) for z in rt],np.uint64);tol=np.array([z>>25 for z in rt],np.int64)
    each=tol-np.abs((out-tar).view(np.int64))
    if per_shot:
        failures=incorrect_bits|(each<0)
        return [int.from_bytes(np.packbits(u,bitorder='little').tobytes(),'little') for u in failures[1:]]
    margins=each.min(1)
    assert margins[0]>0,(margins[0],n)
    ptr=np.flatnonzero(live)
    return [(items[k-1],int(m)) for k,m in zip(ptr[1:],margins[1:]) if m>=0]
def exact_many(pairs,n,seed):
    xs,small,gates,_=prepare(n,seed,prior={});out=[]
    for i in range(0,len(pairs),32):
        out.extend(raw(xs,small,gates,pairs[i:i+32]))
    print('shots',n,'candidates',len(pairs),'positive',len(out),flush=True);return [r for r,margin in out]
def main():
    p,n=individual(192,922344);xs,unit,gates,flags=prepare(192,1543)
    singles=[(i,) for i in flags if any(j==i and g for j,_,_,g,_ in gates)]
    pool=exact_many(singles+p,256,38553)
    if pool:pool=exact_many(pool,3072,77411)
    if pool:pool=exact_many(pool,12288,88131)
    (HERE/'approximate_candidates.json').write_text(json.dumps(pool,indent=1));print(pool,flush=True)
if __name__=='__main__':main()
