"""Price a shared output-curvature correction instead of a per-root residual lookup."""
import json
import sys
import numpy as np
from root11_port import chart, HERE, D, FULL, N0, COUNT, RADIUS, getfun, FROZEN, seed_template

balanced=getfun(FROZEN/'fusion/root11_product.py','balanced_u11')


def bits_for_offset(g, drift):
    # A bit at position RADIUS+b is set precisely when drift+b is admissible.
    d=np.clip(drift,-32,32)
    return ((g.astype(np.uint64)<<np.maximum(0,-d).astype(np.uint64))
            >>np.maximum(0,d).astype(np.uint64)) & np.uint64(FULL)


def group_masks(bits, starts):
    return np.bitwise_and.reduceat(bits,starts)


def seed_mask(s):
    ms=np.zeros(len(s),np.uint64)
    for b in range(-RADIUS,RADIUS+1):
        ms|=((s+b>=-16)&(s+b<=15)).astype(np.uint64)<<(b+RADIUS)
    return ms


def masks_for(rows, nroot, seed, g, before, center, h, mode):
    # The upper physical bit of the original 5+11 input word is recovered
    # from the retained sign. Enforce that at the physical forward boundary.
    weights=np.arange(-RADIUS,RADIUS+1,dtype=np.int64)
    port=np.zeros(len(before),np.uint64)
    for j,b in enumerate(weights):
        u=before+b
        port|=((u>=-16384)&(u<=16383)&((u<0)==(h>=0))).astype(np.uint64)<<j
    seed_ok=seed_mask(seed)
    summary=[]
    for width in mode:
        if width==0:
            correction=np.zeros_like(before)
        else:
            shift=0 if width==15 else 15-width
            # For signed magnitudes use bin centres to keep the correction bounded.
            approx=(abs(before)>>shift)<<shift
            if shift:approx+=1<<(shift-1)
            correction=(3*approx*approx+(1<<26))>>27
        opts=bits_for_offset(g,before-center+correction)&port
        valid=group_masks(opts,rows)&seed_ok
        summary.append(valid)
    return np.stack(summary)


def run(floor):
    n=np.arange(N0,N0+COUNT)
    v,h,center=chart(n)
    starts=np.flatnonzero(np.r_[True,v[1:]!=v[:-1]])
    g=np.load(HERE/f'root11_guard_{floor}.npy',mmap_mode='r')
    rr=np.arange(2048)
    ideal=(1<<37)/(2*rr+4097.)**2
    coeffs=[('C_nearest'+str(z),np.rint(ideal).astype(int)+z) for z in [0,-1,1,-2,2,-3,3]]
    coeffs += [('parent_even',D[::2]),('parent_odd',D[1::2]),('parent_e_minus1',D[::2]-1)]
    mode=[0,2,3,4,5,6,7,8,15]
    out=[]
    qall=[]
    for label,table in coeffs:
        seed=seed_template(table,(rr^(rr>>1))&1)
        base=balanced(table[v],seed[v],h)
        res=masks_for(starts,len(rr),seed,g,base,center,h,mode)
        qall.append(res)
        counts=np.count_nonzero(res,axis=1).tolist()
        print(label,'root coverage',dict(zip(mode,counts)),flush=True)
        out.append(dict(coeff=label,coverage=counts))
    arr=np.stack(qall)
    any_coeff=np.any(arr!=0,axis=0)
    all_roots=any_coeff.sum(axis=1).tolist()
    result=dict(floor=floor,curvature_bits=mode,models=out,free_rootwise_coefficients=all_roots,
                formula='delta = floor(3 * centre(abs(U))^2 / 2^27 + 1/2)',root_count=len(rr))
    np.savez_compressed(HERE/f'root11_curv_{floor}.npz',masks=arr,modes=mode,coefs=np.stack([c for _,c in coeffs]))
    (HERE/f'root11_curv_{floor}.json').write_text(json.dumps(result,indent=1)+'\n')
    print('phase+physical sign, free rootwise coeffs',dict(zip(mode,all_roots)),flush=True)


if __name__=='__main__':
    run(int(sys.argv[1]))
