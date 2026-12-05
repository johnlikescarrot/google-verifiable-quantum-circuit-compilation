"""Exact piecewise minimization of two-column DF-THC orthogonal gauges.
Rotating W and H2_I together preserves the quadratic column contractions;
changes to floating-point coefficients must still pass the official verifier.
"""
import argparse, itertools, json
from pathlib import Path
import numpy as np

def best_rotation(a,b):
    nz=(a!=0)|(b!=0)
    cuts=np.unique(np.r_[-np.pi/4,(np.arctan2(-a[nz],b[nz])+np.pi/4)%(np.pi/2)-np.pi/4,0.,np.pi/4])
    mid=(cuts[1:]+cuts[:-1])/2
    c,s=np.cos(mid),np.sin(mid)
    sa=np.sign(a[:,None]*c+b[:,None]*s);sb=np.sign(b[:,None]*c-a[:,None]*s)
    A,B,C,D=a@sa,b@sa,b@sb,-a@sb
    u,v,w=A*A+C*C,B*B+D*D,2*(A*B+C*D)
    stat=(np.arctan2(w,u-v)/2+np.pi)%np.pi-np.pi/2
    valid=(stat>cuts[:-1])&(stat<cuts[1:])
    theta=np.r_[cuts,stat[valid]];c,s=np.cos(theta),np.sin(theta)
    values=np.abs(a[:,None]*c+b[:,None]*s).sum(0)**2+np.abs(b[:,None]*c-a[:,None]*s).sum(0)**2
    k=int(values.argmin());old=np.abs(a).sum()**2+np.abs(b).sum()**2
    return float(theta[k]),float(old-values[k])

def scan(params,sweeps=1):
    m=np.concatenate([params['W'],params['H2_I'][:,None,:]],axis=1).copy(); initial=m.copy()
    objective=lambda x:float(np.sum(np.abs(x).sum(1)**2))
    moves=[];pairs=0
    for sweep in range(sweeps):
        n=0
        for r in range(len(m)):
            for i,j in itertools.combinations(range(m.shape[-1]),2):
                pairs+=1;a,b=m[r,:,i].copy(),m[r,:,j].copy();t,gain=best_rotation(a,b)
                if gain>1e-12:
                    m[r,:,i]=a*np.cos(t)+b*np.sin(t);m[r,:,j]=b*np.cos(t)-a*np.sin(t)
                    moves.append([sweep,r,i,j,t,gain]);n+=1
        if not n:break
    gram_error=float(np.max(np.abs(m@m.transpose(0,2,1)-initial@initial.transpose(0,2,1))))
    result=dict(params);result.update(W=m[:,:-1,:],H2_I=m[:,-1,:])
    return result,{'pairs':pairs,'moves':moves,'initial_l1_squared':objective(initial),'final_l1_squared':objective(m),'max_gram_error':gram_error}

def self_test():
    rng=np.random.default_rng(42);n=0
    for _ in range(100):
        a,b=rng.normal(size=(2,12));a[rng.random(12)<.2]=0;b[rng.random(12)<.2]=0
        t,g=best_rotation(a,b);c,s=np.cos(t),np.sin(t);x,y=a*c+b*s,b*c-a*s
        np.testing.assert_allclose(np.outer(a,a)+np.outer(b,b),np.outer(x,x)+np.outer(y,y),atol=1e-12)
        grid=np.linspace(-np.pi/4,np.pi/4,1001);v=np.abs(a[:,None]*np.cos(grid)+b[:,None]*np.sin(grid)).sum(0)**2+np.abs(b[:,None]*np.cos(grid)-a[:,None]*np.sin(grid)).sum(0)**2
        assert np.abs(x).sum()**2+np.abs(y).sum()**2<=v.min()+1e-10
        assert g>=-1e-10;n+=1
    return n

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--sweeps',type=int,default=1);args=ap.parse_args()
    tests=self_test()
    with np.load(args.input,allow_pickle=False) as z:p={k:z[k] for k in z.files}
    q,report=scan(p,args.sweeps);report['self_tests']=tests
    np.savez(args.output,**q);args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
