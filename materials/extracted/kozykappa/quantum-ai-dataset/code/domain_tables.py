"""Integer minimax calibration on the exact reachable normalized domain."""
import math,functools
import numpy as np
import compact_horner as H
H.fitc=functools.lru_cache(None)(H.fitc)
MAX_X=3133452

def valid_residuals(e,a):
    d=np.arange(1<<H.DB,dtype=np.int64);xn=(1<<H.MB)+(a<<H.DB)+d
    mask=(d%2==0) if e else ((xn<=MAX_X)|(d%4==0))
    return d[mask]

def calibrate_segment(cfg,e,a,c_radius=1,b_radius=3):
    d=valid_residuals(e,a);lo=1+a*2.**(H.DB-H.MB);mid=lo+((1<<H.DB)-1)/2**(H.MB+1)
    scale=2**((e-1)/2);co=H.fitc(lo,lo+2.**(H.DB-H.MB),mid,scale)
    f=scale/np.sqrt(lo+d*2.**-H.MB);target=f*2**cfg.fy;w=1/f
    K2c=round(co[2]*2**cfg.f2);K1c=round(-co[1]*2**cfg.f1);best=None;quant=1<<cfg.gy
    for K2 in range(max(0,K2c-c_radius),min((1<<cfg.w2)-1,K2c+c_radius)+1):
        for K1 in range(K1c-b_radius,K1c+b_radius+1):
            R,Q=H.pipeline(cfg,K2,K1,d)
            if R.min()<0:continue
            vals=target+Q;center=.5*(vals.min()+vals.max())+.5*(quant-1)
            k0s=np.arange(math.floor(center)-quant-1,math.ceil(center)+quant+2,dtype=np.int64)
            # The stored high anchor and the carry must keep the leading one fixed.
            k0s=k0s[k0s <= (1<<cfg.fy)-1+int(Q.min())]
            if len(k0s)==0:continue
            y=((k0s[:,None]-Q)>>cfg.gy)<<cfg.gy
            scores=np.max(abs(y-target)*w,axis=1)/2**cfg.fy;i=int(scores.argmin())
            v=float(scores[i]);K0=int(k0s[i])
            if best is None or v<best[0]:best=(v,K2,K1,K0)
    if best is None:raise RuntimeError('No legal coefficient triple')
    return best

def build_tables(cfg,refine_threshold=.95):
    tabs={};ratios=[]
    for e in(0,1):
        for a in range(128):
            best=calibrate_segment(cfg,e,a)
            if best[0]*2**24>refine_threshold:
                alt=calibrate_segment(cfg,e,a,c_radius=4,b_radius=7)
                if alt[0]<best[0]:best=alt
            tabs[(e,a)]=best[1:];ratios.append(best[0]*2**24)
    return tabs,dict(worst_ratio=max(ratios),worst_key=[int(np.argmax(ratios))//128,int(np.argmax(ratios))%128],reachable_normalized_inputs=sum(len(valid_residuals(e,a)) for e in(0,1) for a in range(128)))
