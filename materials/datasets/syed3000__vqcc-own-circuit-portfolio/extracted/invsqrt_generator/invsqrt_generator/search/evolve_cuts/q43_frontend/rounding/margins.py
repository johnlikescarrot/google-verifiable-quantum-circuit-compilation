"""Exact accepted-cell margins with the same 34 phase angles and physical top retirement."""
from interpolate import *
from math import isqrt

def build():
    ok=np.load(HERE/'interpolate_lattice.npz')['ok']
    margins=np.where(ok,np.iinfo(np.int64).max,-(1<<62)).astype(np.int64)
    worst=(1<<63)-1; xmax=-1
    for a in range(1,LIM+1,CHUNK):
        x=np.arange(a,min(a+CHUNK,LIM+1));v,h,k,d,se,m=inputs(x)
        r=[isqrt((1<<130)//int(xx)) for xx in x]
        target=np.fromiter(((((z+1)>>1)&((1<<64)-1)) for z in r),np.uint64,len(r))
        tol=np.fromiter((z>>25 for z in r),np.int64,len(r))
        phase_m={}
        def margin_values(delta):
            if delta not in phase_m:
                ph=phase(phase_word(v,2*(m+delta),k),k)<<np.uint64(2)
                err=(ph-target).view(np.int64)
                phase_m[delta]=tol-np.abs(err)
            return phase_m[delta]
        original=margin_values(0);row=int(original.argmin())
        if original[row]<worst:worst=int(original[row]);xmax=int(x[row])
        for j,step in enumerate(STEPS):
            base=seedfull(v,d+step)//2
            for i,offset in enumerate(OFFS):
                valid=ok[v,j,i]
                if not np.any(valid):continue
                vv=v[valid];word=prod(d[valid]+step,base[valid]+offset,h[valid],0,True)
                mm=((word+8192)&16383)-8192;delta=mm-m[valid]
                ix=np.flatnonzero(valid)
                for de in np.unique(delta):
                    sel=(delta==de)
                    mmargin=margin_values(int(de))[ix[sel]]
                    np.minimum.at(margins[:,j,i],vv[sel],mmargin)
    assert np.all(margins[ok]>=0)
    np.savez_compressed(HERE/'interpolate_margins.npz',ok=ok,margins=margins,baseline_margin=worst,baseline_worst_x=xmax)
    print('baseline units64',worst,xmax,'oracle best units64',int(margins.max((1,2)).min()),flush=True)
if __name__=='__main__':build()
