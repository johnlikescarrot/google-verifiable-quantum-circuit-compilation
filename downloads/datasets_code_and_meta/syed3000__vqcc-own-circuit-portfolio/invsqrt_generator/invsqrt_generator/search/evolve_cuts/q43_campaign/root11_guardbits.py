"""Separate coefficient precision, per-row rounding and the price of the native quotient endpoint."""
import json
import sys
import numpy as np
from root11_port import chart, HERE, N0, COUNT, RADIUS
from root11_curvature import bits_for_offset, seed_mask


def run(floor, late):
    key=str(floor) if late==0 else f'{floor}_late{late}'
    g=np.load(HERE/f'root11_guard_{key}.npy',mmap_mode='r')
    n=np.arange(N0,N0+COUNT)
    v,h,center=chart(n)
    starts=np.flatnonzero(np.r_[True,v[1:]!=v[:-1]])
    roots=np.arange(2048)
    cexact=(1<<37)/(2*roots+4097.)**2
    frac=((16-((2*roots+4097)**2)%16)%16)
    ideal_seed=-cexact*(frac/16-.5)/256
    bits=(h+1024)
    opts=[]
    compact=[]
    for cbits in (0,1,2,4):
        scale=1<<cbits
        c=np.rint(cexact*scale).astype(np.int64)
        for guardbits in (0,1,2,3,7):
            sscale=1<<guardbits
            s=np.rint(ideal_seed*sscale).astype(np.int64)
            weight=np.empty((2048,11), np.int64)
            for i in range(11):
                shift=8+cbits-guardbits-i
                weight[:,i]=(c+(1<<(shift-1)))>>shift if shift>0 else c<<(-shift)
            word=np.zeros(len(n),np.int64)
            for i in range(11):
                word+=((bits>>i)&1)*weight[v,i]
            base=s[v]+(weight.sum(axis=1)[v]+1)//2-word
            # High precision (g=7) is a useful numerical control.
            for fracbias in (0,2):
                u=(base+(sscale*fracbias)//4)//sscale
                good_before=np.zeros(len(n),np.uint64)
                for b in range(-RADIUS,RADIUS+1):
                    t=u+b
                    good_before |= ((t>=-16384)&(t<=16383)&((t<0)==(h>=0))).astype(np.uint64)<<(b+RADIUS)
                for cwidth in (3,4,6,15):
                    drop=15-cwidth
                    approx=(abs(u)>>drop)<<drop
                    if drop:approx+=1<<(drop-1)
                    curv=(3*approx*approx+(1<<26))>>27
                    av=bits_for_offset(g,u+curv-center)
                    def group(a):return np.bitwise_and.reduceat(a,starts)
                    allowing=group(av)
                    physical=group(av&good_before)
                    compact.append(physical.astype(np.uint32))
                    opts.append(dict(cbits=cbits,guardbits=guardbits,bias_quarters=fracbias,curvature_bits=cwidth,
                                     free_seed=int(np.count_nonzero(allowing)),physical=int(np.count_nonzero(physical)),
                                     all_domain=bool(physical.all())))
            best=max(opts[-8:],key=lambda z:z['physical'])
            print('extra coefficient',cbits,'guard',guardbits,'best',best['physical'],best['curvature_bits'],flush=True)
    allm=np.stack(compact)
    amounts={}
    for limit in [0,1,2,3,7]:
        allowed=[j for j,o in enumerate(opts) if o['guardbits']<=limit]
        amounts[limit]=int(np.any(allm[allowed],axis=0).sum())
    np.savez_compressed(HERE/f'root11_guardbits_{key}.npz',masks=allm)
    (HERE/f'root11_guardbits_{key}.json').write_text(json.dumps(dict(models=opts,free_choices_per_root=amounts),indent=1)+'\n')
    print('free allowed chart per root',amounts,flush=True)


if __name__=='__main__':
    run(int(sys.argv[1]),int(sys.argv[2]))
