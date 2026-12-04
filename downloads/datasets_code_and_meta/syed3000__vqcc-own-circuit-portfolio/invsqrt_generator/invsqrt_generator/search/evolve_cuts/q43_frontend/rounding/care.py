"""Find minimal forced directions and test the interpolation shape used by the actual generator."""
from model import *
from itertools import combinations
coef=getfun(FROZEN/'fusion64/numeric/coefficient64.py','coefficient')
seedfull=getfun(FROZEN/'fusion64/numeric/coefficient64.py','seed_full')
def run():
 z=np.load(HERE/'even_options.npz');v=np.arange(4096);odd=v[D&1==1];ok=z['feasible'][odd].copy()
 original=S[odd]
 # Exclude options which fail the original complement-of-top-bit retirement on any normalized mantissa.
 cut=np.zeros_like(z['feasible'])
 for first in range(1<<20,1<<22,CHUNK):
    n=np.arange(first,min(1<<22,first+CHUNK));qroot=np.sqrt(16*n).astype(np.int64);root=qroot-4096
    hh=(64*n-(2*qroot+1)**2)//64;sel=(D[root]&1)==1;root=root[sel];hh=hh[sel]
    for ei,step in enumerate((-1,1)):
        for oi,off in enumerate(range(-4,5)):
            word=prod(D[root]+step,S[root]+off,hh,0,True)
            bad=((word>>14^word>>13)&1)!=1
            if np.any(bad):cut[root[bad],ei,oi]=True
 ok &= ~cut[odd];np.savez_compressed(HERE/'retirement.npz',top_bad=cut)
 unc=~ok[:,:,4].any(axis=1);possible=ok.any(axis=2)
 print('top bad',int(cut.sum()), 'no direction even after seed',int((~possible.any(1)).sum()),'must up/down even after seed',int((~possible[:,0]).sum()),int((~possible[:,1]).sum()),flush=True)
 rows=[]
 for ei,step in enumerate((-1,1)):
    ss=seedfull(odd,D[odd]+step)//2
    rows.append(dict(step=step,seed_changed_count=int(np.count_nonzero(ss!=original)),auto_fails=int(np.count_nonzero(~ok[np.arange(len(odd)),ei,ss-original+4]))))
 badlist=[dict(root=int(root),D=int(D[root]),seed=int(S[root]),down=list((np.flatnonzero(ok[r,0])-4).astype(int).tolist()),up=list((np.flatnonzero(ok[r,1])-4).astype(int).tolist())) for r,root in enumerate(odd) if unc[r]]
 print('five',badlist,flush=True)
 features={'1':np.ones(len(odd),np.int64)}
 for base,data,bits in [('v',odd,12),('D',D[odd],13),('A',A[odd>>6],13),('B',B[odd>>6],7),('S',S[odd],6)]:
    for bit in range(bits):features[f'{base}{bit}']=data>>bit&1
 for mode,pool in [('zero',ok[:,:,4]),('any',possible)]:
    wanted=(~pool[:,0]);important=(pool[:,0]^pool[:,1])
    def pack(t):
       return int.from_bytes(np.packbits(t,bitorder='little').tobytes(),'little')
    col=[pack(f[important]) for f in features.values()];target=pack(wanted[important]);s,rank=solve(col,target)
    # Screen low-complexity linear expressions even when a global exact parity is impossible.
    names=list(features);vals=[pack(q) for q in features.values()];down=pack(~pool[:,0]);up=pack(~pool[:,1]);full=(1<<len(odd))-1
    ranked=[]
    for degree in range(4):
        for idx in combinations(range(1,len(names)),degree):
            value=0
            for j in idx:value^=vals[j]
            for inv in (0,1):
                c=value^(full if inv else 0);miss=((~c&down)|(c&up)).bit_count()
                if len(ranked)<15 or miss<ranked[-1][0]:ranked.append((miss,[names[j] for j in idx],inv));ranked=sorted(ranked)[:15]
    print(mode,'care',important.sum(),'rank',rank,'exact',s,'best',ranked[:4],flush=True)
    rows.append(dict(mode=mode,care=int(important.sum()),rank=rank,affine_solution=None if s is None else [names[j] for j in range(len(names)) if s>>j&1],fewest=ranked))
 (HERE/'round_direction.json').write_text(json.dumps(dict(top_interior_forbidden=int(cut[odd].sum()),fundamental_exceptions=badlist,screens=rows),indent=2))
if __name__=='__main__':run()
