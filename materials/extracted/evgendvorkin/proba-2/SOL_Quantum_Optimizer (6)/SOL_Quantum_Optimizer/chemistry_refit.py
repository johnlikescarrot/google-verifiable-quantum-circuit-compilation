"""Constrained DF-THC coefficient optimization with a fixed ANGLE table.
Requires NumPy, SciPy and the official dfthcsos verifier on PYTHONPATH.
The output is a factorization, not an independently verified submission.
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from dfthcsos.verify import load_inputs, evaluate_words, passes_accuracy, E_GAP_FLOOR
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors

class Refit:
    def __init__(self, params):
        self.params = {k:np.array(v) for k,v in params.items()}
        self.inputs=load_inputs(params)
        r,b,c=params['W'].shape; self.shape=(r,b,c)
        vec=reconstruct_u_vectors(params['angle_words']/64,params['tree_edges'])
        vec/=np.linalg.norm(vec,axis=1,keepdims=True)
        n=vec.shape[1]; self.n=n; self.v=vec[:n]
        u=vec[n:].reshape(r,b,n)
        self.D=np.einsum('rbp,rbq->rbpq',u,u).reshape(r,b,n*n)
        ref=self.inputs.ref; S=self.inputs.S; self.h0=ref['oei']-0.5*np.einsum('prrq->pq',ref['tei'])-.5*ref['electrons']*S+self.inputs.beta_1*np.eye(n)
        self.target=np.asarray(ref['tei'],dtype=float).copy()
        ix=np.arange(n);self.target[:,:,ix,ix]+=.5*S[:,:,None];self.target[ix,ix,:,:]+=.5*S[None,:,:]
        self.target=self.target.reshape(n*n,n*n)
        self.x0=np.r_[params['W'].ravel(),params['H2_I'].ravel()].astype(float)
        self.mask=np.abs(self.x0)>1e-6
    def unpack(self,x):
        w=x[:np.prod(self.shape)].reshape(self.shape);h=x[np.prod(self.shape):].reshape(self.shape[0],self.shape[2]);return w,h
    def calculate(self,x,grad=True):
        r,b,c=self.shape;n=self.n;w,h=self.unpack(x);N=h-w.sum(axis=1)
        X=np.einsum('rbd,rbc->rcd',self.D,w,optimize=True)
        H=self.h0-np.einsum('rc,rcd->d',N,X).reshape(n,n)
        e,Q=np.linalg.eigh(H);idx,jdx=linear_sum_assignment(-np.abs(self.v@Q));ev=np.empty_like(e);ev[idx]=e[jdx]
        R1=np.einsum('i,ip,iq->pq',ev,self.v,self.v)-H;e1=np.linalg.norm(R1)
        Y=X.reshape(r*c,n*n);R2=Y.T@Y-self.target;e2=np.linalg.norm(R2)
        l=np.abs(w).sum(axis=1)+np.abs(h);L=np.abs(e).sum()+.25*np.sum(l*l)
        inp=self.inputs;gap=inp.energy_upper-(inp.ref['ecore']-inp.ref['electrons']*inp.beta_1-(np.abs(e).sum()-e.sum())-.5*np.sum(N*N));f=np.sqrt(gap*(2*L-gap));values=np.array([e1,e2,gap,L,f])
        if not grad:return values
        def flat(dw,dh):return np.r_[dw.ravel(),dh.ravel()]
        def hgrad(A):
            A=A.ravel();a=np.einsum('rcd,d->rc',X,A);d=np.einsum('rbd,d->rb',self.D,A);return flat(a[:,None,:]-N[:,None,:]*d[:,:,None],-a)
        a=np.einsum('ip,pq,iq->i',self.v,R1,self.v);aa=np.empty_like(a);aa[jdx]=a[idx];g1=hgrad(((Q*aa)@Q.T-R1)/e1)
        dy=(2/e2)*(Y@R2);g2=flat(np.einsum('rbd,rcd->rbc',self.D,dy.reshape(r,c,n*n),optimize=True),np.zeros_like(h));del R2,dy
        sg=(Q*np.sign(e))@Q.T;gL=hgrad(sg)+flat(.5*l[:,None,:]*np.sign(w),.5*l*np.sign(h));gg=hgrad(sg-np.eye(n))+flat(-np.broadcast_to(N[:,None,:],w.shape),N)
        gf=(gap*gL+(L-gap)*gg)/f
        return values,np.stack([g1,g2,gg])[:,self.mask],gf[self.mask]
    def save(self,x,path):
        w,h=self.unpack(x);a=dict(self.params);a.update(W=w,H2_I=h);np.savez(path,**a);return a

def optimize(params,margin=1e-11,steps=(0.,1e-8,1e-7,1e-6,1e-5)):
    m=Refit(params);x0=m.x0;v,J,g=m.calculate(x0);target=np.array([.02-margin,.02-margin,E_GAP_FLOOR+margin]);P=np.linalg.pinv(J,rcond=1e-12);direction=-(g-P@(J@g));direction/=max(np.linalg.norm(direction),1e-30)
    print('initial',v.tolist(),flush=True);best=x0.copy();bestf=v[-1];results=[]
    for step in steps:
        x=x0.copy();x[m.mask]+=step*direction+P@(target-v[:3])
        for _ in range(3):
            vv,JJ,_=m.calculate(x);res=target-vv[:3]
            if np.max(np.abs(res))<2e-12:break
            x[m.mask]+=np.linalg.pinv(JJ,rcond=1e-12)@res
        vv=m.calculate(x,False);w,h=m.unpack(x);a=dict(params);a.update(W=w,H2_I=h)
        # Independent official physical evaluation, not a gate simulation.
        inp=m.inputs; from dfthcsos.verify import native_inputs
        nw,nH,_,_=native_inputs(a)
        from dfthcsos.scoreinfra.dfthc_math import evaluate_dfthc_angle_words
        met=evaluate_dfthc_angle_words(a['angle_words'],nw,nH,inp.S,inp.beta_1,inp.ref,brot=7,tree_edges=a['tree_edges'],energy_upper=inp.energy_upper)
        valid=passes_accuracy(met);f=met['lambda_eff'];row={'step':step,'valid':bool(valid),'metrics':met};results.append(row);print(json.dumps(row),flush=True)
        if valid and f<bestf:best,bestf=x.copy(),f
    return m,best,results

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--margin',type=float,default=1e-11);ap.add_argument('--steps',type=float,nargs='+',default=[0.,1e-8,1e-7,1e-6,1e-5]);args=ap.parse_args()
    with np.load(args.input,allow_pickle=False) as z:params={k:z[k] for k in z.files}
    m,x,results=optimize(params,args.margin,args.steps);m.save(x,args.output);args.output.with_suffix('.json').write_text(json.dumps(results,indent=2));print('selected',m.calculate(x,False).tolist(),flush=True)
