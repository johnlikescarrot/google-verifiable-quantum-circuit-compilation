"""Quantify the admissible congruence classes of the actual 12-bit-anchor numerator."""
import json
import sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'q43_frontend/rounding'))
from model import LIM, phase, phase_word, inputs, prod, D, TABLE


def margin(x,v,k,u):
    p=phase(phase_word(v,2*u,k),k).astype(np.longdouble)/(1<<62)
    t=1/np.sqrt(x.astype(np.longdouble));e=p-t;e-=np.rint(e)
    return ((np.ldexp(t,-24)-np.abs(e))*2**64).astype(np.float64)


def screen(radices=(2,4,8)):
    gains={d:np.full((4096,d),np.inf)for d in radices}
    limits={d:[np.inf,0]for d in radices};bad={d:np.zeros(d,np.int32)for d in radices};worst={}
    for l in range(1,LIM+1,16384):
        x=np.arange(l,min(l+16384,LIM+1));v,h,k,d,ss,u=inputs(x)
        # Independent input-wise choice also permits two extra steps either side
        # of the nearest neighbours, covering local LSB non-monotonicity.
        rad=max(radices);ms=[margin(x,v,k,u+delta)for delta in range(-2*rad,2*rad+1)]
        for div in radices:
            spans=[]
            for c in range(div):
                m=np.full(len(x),-np.inf)
                for delta,z in enumerate(ms,-2*rad):
                    good=((u+delta)&(div-1))==c
                    np.maximum(m,z,out=m,where=good)
                np.minimum.at(gains[div][:,c],v,m)
                bad[div][c]+=np.count_nonzero(m<=0)
                if c==0:
                    j=int(m.argmin());q=limits[div]
                    if m[j]<q[0]:limits[div]=[float(m[j]),int(x[j])]
                spans.append(m)
    for div in radices:
        ar=gains[div];dirs=np.argmax(ar,axis=1);bits=(ar>0)
        worst[div]=dict(multiple_of_M_best_possible_margin=limits[div],failures_by_fixed_residue=bad[div].tolist(),
            per_root_free_residue_margin=float(np.max(ar,axis=1).min()),roots_without_any_passing_residue=int((~bits.any(axis=1)).sum()),
            forced_roots=int(np.count_nonzero(bits.sum(axis=1)==1)),chosen_counts=np.bincount(dirs,minlength=div).tolist())
        print(div,worst[div],flush=True)
    np.savez_compressed(HERE/'coarse_feed.npz',**{f'd{d}':m for d,m in gains.items()})
    (HERE/'coarse_feed.json').write_text(json.dumps(dict(legal_x=LIM,max_change=2*max(radices),results=worst),indent=2)+'\n')


if __name__=='__main__':screen(tuple(map(int,sys.argv[1:]))or(2,4,8))
