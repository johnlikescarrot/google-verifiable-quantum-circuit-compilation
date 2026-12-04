"""Measure which numerator residues can preserve input mantissa bits at the native quotient."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'anchor8_numeric'))
from native import div,phase

def form_intervals():
    # For all legal original x, intersect the valid half-numerator offsets for
    # each n reachable through several k. Enforce one answer for that n.
    start=1<<20
    ns=np.arange(start,1<<22,dtype=np.int64)
    q=np.sqrt(ns>>4).astype(int);v=16*(q-256)+7
    mreal=np.ldexp((32*q+15)/np.sqrt(ns),23)-(1<<26)
    base=np.rint(mreal).astype(np.int64)
    permitted=np.full(len(ns),511,np.uint16)
    seen=np.zeros(len(ns),bool);suffix=np.arange(-4,5,dtype=np.int64)[:,None]
    for lo in range(1,3133453,16384):
        x=np.arange(lo,min(lo+16384,3133453))
        k=(21-np.frexp(x)[1]+1)//2
        n=x<<(2*k);ii=n-start
        delta=suffix+base[ii];u=2*delta
        low=((u+16384)&32767)-16384
        vv=np.broadcast_to(v[ii],low.shape).ravel();kk=np.broadcast_to(k,low.shape).ravel()
        U=div(vv,low.ravel(),kk,high=((u-low)//32768).ravel())
        y=phase(U,kk).reshape(low.shape).astype(np.longdouble)*2.**-62
        goal=1/np.sqrt(x.astype(np.longdouble));d=y-goal
        err=np.abs(d-np.rint(d))/np.ldexp(goal,-24)
        mask=np.sum((err<1)*(1<<np.arange(9)[:,None]),axis=0).astype(np.uint16)
        np.bitwise_and.at(permitted,ii,mask);seen[ii]=True
    keep=np.flatnonzero(seen)
    assert np.all(permitted[keep]>0)
    return ns[keep],q[keep],base[keep],mreal[keep],permitted[keep]

def evaluate():
    n,q,base,mu,mask=form_intervals()
    h=n-16*q*(q+1)-16
    bests={};good={}
    for b in range(1,5):
        B=1<<b
        for sign in [1,-1]:
            fail=np.zeros((B,256),int)
            for bias in range(B):
                d=((sign*h+bias-base+B//2)%B)-B//2
                accept=np.zeros(len(n),bool)
                for delta in range(-4,5):
                    accept|=((delta-d)%B==0)&((mask&(1<<(delta+4)))!=0)
                fail[bias]=np.bincount((q-256)[~accept],minlength=256)
            chosen=np.argmin(fail,axis=0)
            bests[b,sign]={'fixed_offset_min':int(fail.sum(axis=1).min()),'root_offset_min':int(fail[chosen,np.arange(256)].sum()),'zero_offset':int(fail[0].sum())}
            if not fail[0].sum() and sign==1:good[b]=True
    # Constrained rounding independently in each admissible set. For recovery
    # choose m closest to the exact ideal that also carries h modulo B.
    for b in sorted(good):
        B=1<<b;err=np.full(len(n),np.inf);m=base.copy()
        for d in range(-4,5):
            y=base+d;ok=((mask&(1<<(d+4)))!=0)&(((y-h)%B)==0);e=np.abs(y-mu);m=np.where(ok&(e<err),y,m);err=np.minimum(err,np.where(ok,e,np.inf))
        assert np.isfinite(err).all()
        r0=(32*q+15)**2/64
        z=m/float(1<<26)
        t1=r0*(1-2*z)-16*q*(q+1)-16
        t2=t1+3*r0*z*z
        rr={}
        for deg,a in [(1,t1),(2,t2)]:
            diff=np.abs(a-h)
            bad=np.rint((a-(m%B))/B).astype(int)*B+(m%B)!=h
            rr[deg]={'max_distance':float(diff.max()),'bad':int(bad.sum()),'n_example':int(n[diff.argmax()])}
        good[b]={'rational_distance':float(np.max(np.abs(r0/(1+z)**2-(16*q*(q+1)+16)-h))),'inverse':rr}
    out=dict(covered_normalized=int(len(n)),physical_inputs=3133452,witnesses={f'{b}:{s}':d for (b,s),d in bests.items()},inverse=good)
    print(json.dumps(out,indent=1),flush=True);(HERE/'native_witness.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':evaluate()
