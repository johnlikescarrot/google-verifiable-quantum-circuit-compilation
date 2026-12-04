"""Find all unit-rounding patterns for half-size digit weights of the actual physical numerator."""
from coarse_product import *


def root_data():
    v,h,d,s,u=initial_arrays();q=h+512;w=np.empty((4096,10),np.int64)
    for i in range(10):
        shift=8-i
        w[:,i]=(D+(1<<(shift-1)))>>shift if shift>0 else (D if shift==0 else 2*D)
    constant=u.copy()
    for i in range(10):constant+=((q>>i)&1)*w[v,i]
    starts=np.r_[np.flatnonzero(np.r_[True,v[:-1]!=v[1:]]),len(v)]
    b=constant[starts[:-1]]
    assert np.array_equal(constant,b[v]) and len(b)==4096
    return w,b,q,starts


def run(floor):
    g=np.load(HERE/f'coarse_allowed_{floor}.npy',mmap_mode='r');w,b,q,st=root_data();pops=np.bitwise_count(np.arange(1024,dtype=np.uint16)).astype(np.int8)
    # The same ten-bit toggle pattern is meaningful at any root after XORing
    # with each weight's usual nearest-integer direction. For even weights that
    # bit has no effect. Each entry stores all passing even-intercept choices.
    allm=np.empty((4096,1024),np.uint64);choices=np.arange(1024,dtype=np.int64);bits=(1<<33)-1
    lpar=np.uint64(sum(1<<i for i in range(0,33,2)));hpar=np.uint64(bits)^lpar
    nominal_w=np.column_stack([(D+(1<<(8-i)))>>(9-i) if i<9 else D for i in range(10)])
    dirs=np.sum(((2*nominal_w>w).astype(int))*(1<<np.arange(10)),axis=1)
    for v in range(4096):
        odd=np.flatnonzero(w[v]&1);o=len(odd);nmask=1<<o
        qq=q[st[v]:st[v+1]];sig=np.zeros(len(qq),np.int64);variants=np.zeros(1024,np.int64)
        for j,k in enumerate(odd):
            sig|=((qq>>k)&1)<<j;variants|=(((choices^int(dirs[v]))>>k)&1)<<j
        vv=np.arange(nmask,dtype=int);uf=(lpar if b[v]%2==0 else hpar)
        # b' = b + intercept_delta. The allowed input displacement is
        # intercept_delta minus the signed sum of the odd weight perturbations.
        allowed=np.full(nmask,uf,np.uint64)
        masks=g[st[v]:st[v+1]]
        for j in np.unique(sig):
            gm=np.bitwise_and.reduce(masks[sig==j]);shift=2*pops[vv&j]-pops[j]
            hi=np.maximum(0,shift).astype(np.uint64);lo=np.maximum(0,-shift).astype(np.uint64)
            allowed &= (gm<<hi)>>lo
            if not np.any(allowed):break
        allm[v]=allowed[variants]
    rows=np.any(allm!=0,axis=1);counts=np.count_nonzero(allm,axis=0);best=int(np.argmax(counts))
    chosen=[];left=rows.copy()
    while left.any():
        k=int(np.argmax(np.count_nonzero(allm[left],axis=0)));covered=left&(allm[:,k]!=0)
        if not np.any(covered):break
        chosen.append((k,int(covered.sum())));left&=~covered
    res=dict(margin_floor=floor,origin='verified affine representation at every normalized word',all_root_weights_feasible=int(rows.sum()),
             unserved_roots=np.flatnonzero(~rows).tolist(),unmodified_nearest_coverage=int(counts[0]),best_global_mask=best,
             best_global_coverage=int(counts[best]),greedy_global_cover=chosen)
    np.savez_compressed(HERE/f'quarter_weights_{floor}.npz',mask=allm,weights=w,intercept=b,nominal_dirs=dirs)
    (HERE/f'quarter_weights_{floor}.json').write_text(json.dumps(res,indent=1)+'\n')
    print('floor',floor,'roots with a signed-digit solution',rows.sum(),'best global pattern',best,int(counts[best]),'cover',chosen[:12],flush=True)


if __name__=='__main__':run(int(sys.argv[1]) if len(sys.argv)>1 else 0)
