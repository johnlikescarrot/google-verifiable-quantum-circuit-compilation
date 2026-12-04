"""Create compact in-project numerical features and physical snapshots for angular synthesis."""
import json
import sys
from pathlib import Path

import numpy as np
import kickmix as km

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT/'q43_pair'))
from port_fit import raw, J, GAUGE
N = 3133452
PARENT = ROOT/'phase_agent/invsqrt.kmx'
CUTS=(0,2630,3800,5156,7980,8487,8998)
BATCH=16384

def snapshot(sim,ws):
    bits=sim.read_across_shots(ws)
    out=np.zeros(bits.shape[1],np.uint64)
    for j,bs in enumerate(bits):
        out|=bs.astype(np.uint64)<<j
    return out


def prepare():
    from numpy.lib.format import open_memmap
    F=open_memmap(HERE/'features.npy',mode='w+',dtype='i1',shape=(N,34))
    errs=open_memmap(HERE/'errors.npy',mode='w+',dtype='f8',shape=(N,))
    maps={c:open_memmap(HERE/f'port{c}.npy',mode='w+',dtype='u8',shape=(N,)) for c in CUTS}
    lines=PARENT.read_text().splitlines();chunks=[km.Circuit('\n'.join(lines[a:b])) for a,b in zip(CUTS,CUTS[1:])]
    ws=[km.q(i) for i in range(43)]
    for l in range(0,N,BATCH):
        sl=slice(l,min(l+BATCH,N));x=np.arange(sl.start+1,sl.stop+1,dtype=np.uint64)
        (ff,yy),_=raw(x.astype(np.int64))
        F[sl]=ff;errs[sl]=yy*8192/np.sqrt(x)
        sim=km.Simulator(len(x),seed=l+17)
        init=np.zeros((43,len(x)),bool)
        for j in range(22):
            init[j]=(x>>j)&1
        sim.write_across_shots(ws,init)
        maps[0][sl]=x
        for c,ch in zip(CUTS[1:],chunks):
            sim.do(ch);maps[c][sl]=snapshot(sim,ws)
    for a in [*maps.values(),errs,F]:a.flush()
    print('ready',N,len(CUTS),flush=True)


if __name__=='__main__':prepare()
