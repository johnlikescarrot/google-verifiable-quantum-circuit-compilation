"""Exact-care screens for the Q43 final divider carry at measured rotation angles."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'q43_pair'))
from port_fit import raw
from native_tail import inputs

N=3133452
def pool():
    rows=[]
    best_margin=None
    old_margin=None
    for lo in range(1,N+1,16384):
        x=np.arange(lo,min(N+1,lo+16384))
        old,alt=raw(x)
        v,rs,_,_=inputs(x)
        a=1^((v>>11)&1)
        b=((rs[36]>>12)^(rs[36]>>14))&1
        # Native q41,q29 mapping gives old = (1-a)*b or a*(1-b); derive the measured convention separately at both ports.
        turns=np.ldexp(1/np.sqrt(x),40)
        m0=(1-np.abs(old[1]))*turns;m1=(1-np.abs(alt[1]))*turns
        hi=np.maximum(m0,m1);low=np.minimum(m0,m1)
        best=(float(hi.min()),int(x[hi.argmin()]))
        base=(float(m0.min()),int(x[m0.argmin()]))
        best_margin=min(best,best_margin) if best_margin else best
        old_margin=min(base,old_margin) if old_margin else base
        use=low<1.5e8
        rows.extend(zip(x[use].tolist(),m0[use].tolist(),m1[use].tolist()))
    arr=np.array(rows)
    (HERE/'pool.npz').write_bytes(b'') if False else None
    np.savez(HERE/'pool.npz',x=arr[:,0].astype(np.int32),m0=arr[:,1],m1=arr[:,2])
    print('full legal x',N,'pool',len(rows),'old',old_margin,'unrestricted',best_margin,flush=True)
    for threshold in (0,1e7,2e7,2.8e7,3e7,3.5e7,4e7,5e7,7.5e7,1e8):
        lo=np.minimum(arr[:,1],arr[:,2]);hi=np.maximum(arr[:,1],arr[:,2]);print(threshold,int(np.sum(lo<threshold)),int(np.sum(hi<threshold)),flush=True)
    (HERE/'base_care.json').write_text(json.dumps(dict(parent_margin=old_margin,unconstrained_margin=best_margin,inputs=N,pool=len(rows)),indent=2))
if __name__=='__main__':pool()
