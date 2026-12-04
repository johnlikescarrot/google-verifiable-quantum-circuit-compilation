"""Move curvature into the reversible seed so it need not cross the divider."""
import json
import sys
import numpy as np
from root11_validate import HERE, N0, COUNT, chart, product
from root11_port import RADIUS


def data():
    tab=np.load(HERE/'root11_64_chart.npz')
    C=tab['coefficients']; seed=tab['seed']
    n=np.arange(N0,N0+COUNT);v,h,center=chart(n)
    g=np.load(HERE/'root11_guard_20000000_late-2.npy',mmap_mode='r')
    raw=product(C[v],seed[v],h);z=((raw+32768)&65535)-32768
    valid=np.zeros(len(n),np.uint8)
    for d in range(8):
        u=(z//2)+d
        a=u-center
        ok=(abs(a)<=RADIUS)&((u<0)==(h>=0))&(u>=-16384)&(u<=16383)&(seed[v]+2*d<32)
        ok &= ((g>>np.clip(a+RADIUS,0,2*RADIUS).astype(np.uint32))&1)!=0
        valid |= ok.astype(np.uint8)<<d
    return C,seed,v,h,z,valid


def fit():
    C,seed,v,h,z,valid=data()
    mh=h^(h>>10)
    ac=C[v]; ad=v
    variants=[]
    for nb in range(1,8):
        for hb in range(2,8):
            for side,p in [('coefficient',ac>>(14-nb)),('root',ad>>(11-nb))]:
                index=(p<<hb)|(mh>>(10-hb))
                sz=1<<(nb+hb)
                cells=np.full(sz,255,np.uint8)
                np.bitwise_and.at(cells,index,valid)
                bad=np.flatnonzero(cells==0)
                rec=dict(kind=side,coefficient_or_root_bits=nb,residual_bits=hb,raw_cells=sz,
                         used_cells=int(np.sum(cells!=255)),infeasible_cells=len(bad))
                variants.append(rec)
                if not len(bad):
                    rec['file']=f'root11_precurve_{side}_{nb}_{hb}.npz'
                    np.savez_compressed(HERE/rec['file'],masks=cells)
    feasible=[r for r in variants if not r['infeasible_cells']]
    best=sorted(feasible,key=lambda a:(a['used_cells'],a['raw_cells']))[:4]
    print('original h-based shared curvature',best,'most compact in each tier',
          [(d,min((r['infeasible_cells'],r['kind'],r['coefficient_or_root_bits'],r['residual_bits']) for r in variants if r['raw_cells']==d)) for d in [16,32,64,128,256,512,1024]],flush=True)
    (HERE/'root11_precurve.json').write_text(json.dumps(dict(screens=variants,cheapest=best),indent=1)+'\n')


if __name__=='__main__':fit()
