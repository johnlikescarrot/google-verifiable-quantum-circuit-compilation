"""Fit same-width six-row coefficient arithmetic with selectable tie inputs and a shared quadratic term."""
from interpolate import *
ok=np.load(HERE/'interpolate_lattice.npz')['ok']
NUM=np.arange(64);V=((NUM[:,None]>>np.arange(6))&1)
MASK=np.arange(32);T=((MASK[:,None]>>np.arange(5))&1)
def fit(group,curv=None):
 v=group*64+NUM;d=D[v];ca=int(A[group]);cs=int(B[group])
 aa=np.arange(max(0,ca-5),min(8191,ca+5)+1)
 ss=np.arange(max(0,cs-7),min(127,cs+7)+1)
 best={};feasible=[]
 # Upper terms and A set the bin intercept. The low five tie bits set the integer slope digits.
 for s in ss:
    upper=np.array([(s>>k)&1 for k in range(5,-1,-1)]);orig_mu=sum(((s>>(4-i))&1)<<i for i in range(5))
    offset=sum((s>>(k+1))+((s>>k)&1) for k in range(6))
    coefbase=np.array([s>>k for k in range(5,-1,-1)])
    disp=offset-V@coefbase;yy=disp[None,:]-(T@V[:,:5].T)
    if curv is not None:
        i,j=curv;yy-=((1-2*T[:,i,None])*(V[:,i]*V[:,j])[None,:])
    for a in aa:
        dd=((int(a)+yy)>>1)<<1
        diff=dd-d;rr=ok[v[None,:],np.clip(diff,-4,4)+4].copy();rr[np.abs(diff)>4]=False
        nbad=(~rr[:,:,2]).sum(axis=1);bad=(~rr.any(2)).sum(axis=1)
        tile=(~rr).sum(axis=1).min(axis=1)
        for nm,counts in [('native',nbad),('oracle',bad),('tile',tile)]:
            order=np.lexsort((np.array([(int(m)^orig_mu).bit_count() for m in MASK]),nbad,counts));j=order[0]
            key=(int(counts[j]),int(nbad[j]),(int(MASK[j])^orig_mu).bit_count(),abs(int(a)-ca)+abs(int(s)-cs))
            if nm not in best or key<best[nm][0]:best[nm]=(key,dict(A=int(a),S=int(s),mask=int(MASK[j]),mask_xor_original=int(MASK[j])^orig_mu,miss=int(counts[j]),native_miss=int(nbad[j])))
 return {k:r for k,(cost,r) in best.items()}
if __name__=='__main__':
 for curv in (None,(3,5),(4,5),(2,5),(2,4)):
    result=[fit(i,curv) for i in range(64)];stats={k:dict(failures=sum(r[k]['miss'] for r in result),bins=sum(r[k]['miss']>0 for r in result),seed_exceptions=sum(r[k]['native_miss'] for r in result),tie_bit_changes=sum(r[k]['mask_xor_original'].bit_count() for r in result)) for k in result[0]}
    print(curv,stats,flush=True);tag='base' if curv is None else ''.join(map(str,curv))
    (HERE/f'ties_{tag}.json').write_text(json.dumps(dict(curve=curv,stats=stats,rows=result),indent=1,default=int))
