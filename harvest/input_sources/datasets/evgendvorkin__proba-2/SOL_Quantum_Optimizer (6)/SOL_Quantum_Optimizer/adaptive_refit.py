"""Adaptive fixed-support DF-THC refit with independent physical acceptance."""
import argparse,json
from pathlib import Path
import numpy as np
from chemistry_refit import Refit,E_GAP_FLOOR
from dfthcsos.verify import native_inputs,passes_accuracy
from dfthcsos.scoreinfra.dfthc_math import evaluate_dfthc_angle_words

def metric(m,x,power):
    w,h=m.unpack(x);N=h-w.sum(axis=1);X=np.einsum('rbd,rbc->rcd',m.D,w,optimize=True)
    h1=np.linalg.norm(X,axis=-1);dn=np.linalg.norm(m.D,axis=-1)
    dot=np.einsum('rbd,rcd->rbc',m.D,X,optimize=True)
    d1=np.maximum(0,h1[:,None,:]**2+N[:,None,:]**2*dn[:,:,None]**2-2*N[:,None,:]*dot)
    d2=(h1[:,None,:]*dn[:,:,None])**2
    scale=np.r_[(d1+d2).ravel(),(h1*h1).ravel()][m.mask]
    return np.maximum(scale,np.quantile(scale,.1)*.1+1e-12)**(-power)

def physical(m,x):
    w,h=m.unpack(x);a=dict(m.params);a.update(W=w,H2_I=h)
    nw,nH,_,_=native_inputs(a);inp=m.inputs
    return evaluate_dfthc_angle_words(a['angle_words'],nw,nH,inp.S,inp.beta_1,inp.ref,brot=7,tree_edges=a['tree_edges'],energy_upper=inp.energy_upper)

def optimize(params,output,iterations=4,margin=1e-11,step=1e-6):
    if margin<=0 or step<=0 or iterations<1:raise ValueError('positive margin, step and iterations required')
    m=Refit(params);x=m.x0.copy();start=physical(m,x)
    if not passes_accuracy(start):raise ValueError('baseline fails physical constraints')
    best=start;target=np.array([.02-margin,.02-margin,E_GAP_FLOOR+margin]);trials=[];m.save(x,output)
    for it in range(iterations):
        v,J,g=m.calculate(x);weight=metric(m,x,[.5,1.,0.][it%3]);P=(weight[:,None]*J.T)@np.linalg.pinv((J*weight)@J.T,rcond=1e-13)
        d=-(weight*g-P@(J@(weight*g)));d/=max(np.linalg.norm(d),1e-30);accepted=False
        for s in (step*3,step,step/3,step/9,0.):
            y=x.copy();y[m.mask]+=s*d+P@(target-v[:3])
            if np.any(y[m.mask]*x[m.mask]<=0):continue
            for _ in range(4):
                vv,JJ,_=m.calculate(y);res=target-vv[:3]
                if np.max(abs(res))<2e-12:break
                PP=(weight[:,None]*JJ.T)@np.linalg.pinv((JJ*weight)@JJ.T,rcond=1e-13);y[m.mask]+=PP@res
            vv=m.calculate(y,False);valid=vv[0]<.02 and vv[1]<.02 and vv[2]>E_GAP_FLOOR and np.all(y[m.mask]*x[m.mask]>0)
            row={'iteration':it,'step':s,'analytic':vv.tolist(),'accepted':False}
            if valid and vv[-1]<best['lambda_eff']:
                met=physical(m,y);row['physical']=met
                if passes_accuracy(met) and met['lambda_eff']<best['lambda_eff']:
                    best=met;x=y;accepted=True;row['accepted']=True;m.save(x,output)
            trials.append(row);print(json.dumps(row),flush=True)
            Path(output).with_suffix('.json').write_text(json.dumps({'baseline':start,'best':best,'trials':trials},indent=2))
            if accepted:step=max(s*1.5,1e-8);break
        if not accepted:step=max(step/3,1e-9)
    return best

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--iterations',type=int,default=4);ap.add_argument('--margin',type=float,default=1e-11);ap.add_argument('--step',type=float,default=1e-6);args=ap.parse_args()
    with np.load(args.input,allow_pickle=False) as z:params={k:z[k] for k in z.files}
    optimize(params,args.output,args.iterations,args.margin,args.step)
