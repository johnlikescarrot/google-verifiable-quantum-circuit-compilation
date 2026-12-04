#!/usr/bin/env python3
"""Pairwise exact-gauge coordinate search for the THC Lambda2 l1 objective."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import minimize_scalar
sys.path.insert(0, '/home/user/quantum-competition/verifiers')
from dfthcsos import verify
from dfthcsos.scoreinfra import dfthc_math as dm


def obj_pair(xi, xj, theta):
    c, s = np.cos(theta), np.sin(theta)
    return .25 * (np.abs(c*xi+s*xj).sum()**2 + np.abs(-s*xi+c*xj).sum()**2)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input',required=True); ap.add_argument('--out',required=True)
    ap.add_argument('--sweeps',type=int,default=4); ap.add_argument('--grid',type=int,default=41)
    ap.add_argument('--seed',type=int,default=1)
    a=ap.parse_args(); rng=np.random.default_rng(a.seed)
    pack=np.load(a.input,allow_pickle=False)
    w=np.array(pack['W'],dtype=np.float64,copy=True); h=np.array(pack['H2_I'],dtype=np.float64,copy=True)
    R,B,C=w.shape; X=np.concatenate([h[:,None,:],w],axis=1)
    hist=[]
    grid=np.linspace(-np.pi/4,np.pi/4,a.grid)
    for sw in range(a.sweeps):
        accepted=0; total_gain=0.
        for r in range(R):
            pairs=[(i,j) for i in range(C) for j in range(i+1,C)]
            rng.shuffle(pairs)
            for i,j in pairs:
                xi=X[r,:,i].copy(); xj=X[r,:,j].copy()
                vals=np.array([obj_pair(xi,xj,t) for t in grid])
                ib=int(np.argmin(vals)); step=grid[1]-grid[0]
                lo=max(-np.pi/4,grid[ib]-step); hi=min(np.pi/4,grid[ib]+step)
                if hi>lo:
                    res=minimize_scalar(lambda t: obj_pair(xi,xj,t),bounds=(lo,hi),method='bounded',options={'xatol':1e-11})
                    theta=float(res.x); new=float(res.fun)
                else: theta=float(grid[ib]); new=float(vals[ib])
                old=float(vals[np.argmin(vals)]) if abs(grid[ib])>1e-14 else float(vals[ib])
                # Compare against the unrotated value, not the grid minimum.
                old0=float(obj_pair(xi,xj,0.0))
                if new < old0 - 1e-10:
                    c,s=np.cos(theta),np.sin(theta)
                    X[r,:,i]=c*xi+s*xj; X[r,:,j]=-s*xi+c*xj
                    accepted+=1; total_gain+=old0-new
        score=.25*np.sum(np.sum(np.abs(X),axis=1)**2)
        hist.append({'sweep':sw+1,'objective':float(score),'rotations':accepted,'pair_gain':float(total_gain)})
        print(json.dumps(hist[-1]),flush=True)
    h=X[:,0,:]; w=X[:,1:,:]
    arrays={k:np.array(pack[k]) for k in pack.files}; arrays['W']=w; arrays['H2_I']=h
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); np.savez(out,**arrays)
    inp=verify.load_inputs(a.input)
    metrics=dm.evaluate_dfthc_angle_words(arrays['angle_words'],w,h-w.sum(axis=1),inp.S,inp.beta_1,inp.ref,brot=int(arrays['brot']),tree_edges=arrays['tree_edges'],energy_upper=inp.energy_upper)
    initial=.25*np.sum(np.sum(np.abs(np.concatenate([pack['H2_I'][:,None,:],pack['W']],axis=1)),axis=1)**2)
    out.with_suffix('.json').write_text(json.dumps({'input':a.input,'seed':a.seed,'sweeps':a.sweeps,'grid':a.grid,'initial_lambda2_gauge':float(initial),'final_lambda2_gauge':float(.25*np.sum(np.sum(np.abs(X),axis=1)**2)),'metrics':{k:float(v) if isinstance(v,(float,np.floating)) else bool(v) for k,v in metrics.items()},'trace':hist},indent=2,sort_keys=True)+'\n')

if __name__=='__main__': main()
