"""Price actual 12-bit frontend interpolation against the whole-domain phase care lattice."""
from model import *
from care import coef,seedfull
from itertools import product
STEPS=np.arange(-4,5);OFFS=np.arange(-2,3)
def lattice():
 allok=np.zeros((4096,len(STEPS),len(OFFS)),bool)
 root=np.arange(4096)
 for sj,step in enumerate(STEPS):
    match=(D+step)%2==0
    allok[match,sj,:]=True
 for first in range(1,LIM+1,CHUNK):
    x=np.arange(first,min(first+CHUNK,LIM+1));v,h,k,d,se,m=inputs(x)
    for sj,step in enumerate(STEPS):
        new=d+step
        for oj,off in enumerate(OFFS):
            if step==0 and off==0:continue
            active=allok[v,sj,oj]
            if not np.any(active):continue
            vv=v[active];dd=new[active];ss=seedfull(vv,dd)//2+off
            word=prod(dd,ss,h[active],0,True)
            mm=((word+8192)&16383)-8192
            err,_=truth(x[active],vv,k[active],mm)
            bad=(err>=1)|(((word>>14^word>>13)&1)!=1)
            if np.any(bad):allok[vv[bad],sj,oj]=False
 # Include unreferenced normalized mantissas in the top-wire proof.
 for first in range(1<<20,1<<22,CHUNK):
    n=np.arange(first,min(1<<22,first+CHUNK));q=np.sqrt(16*n).astype(np.int64);v=q-4096;h=(64*n-(2*q+1)**2)//64
    for sj,step in enumerate(STEPS):
        for oj,off in enumerate(OFFS):
            valid=allok[v,sj,oj]
            if not np.any(valid):continue
            vv=v[valid];dd=D[vv]+step;ss=seedfull(vv,dd)//2+off;word=prod(dd,ss,h[valid],0,True)
            bad=((word>>14^word>>13)&1)!=1
            if np.any(bad):allok[vv[bad],sj,oj]=False
 np.savez_compressed(HERE/'interpolate_lattice.npz',D=D,steps=STEPS,offsets=OFFS,ok=allok)
 return allok
def fit(ok):
 results=[]
 for group in range(64):
    v=np.arange(64*group,64*(group+1));d0=D[v];A0=int(A[group]);S0=int(B[group]);rows=[]
    AA=np.arange(max(0,A0//2-6),min(4095,A0//2+6)+1)
    SS=np.arange(max(0,S0//2-9),min(63,S0//2+9)+1)
    for a,s in product(AA,SS):
       dd=2*coef(int(a),int(s),v,12);diff=dd-d0;legal=np.abs(diff)<=4
       kk=ok[v,np.clip(diff,-4,4)+4].copy();kk[~legal]=False
       fixed=np.sum(~kk,axis=0)
       rows.append(dict(a=int(a),s=int(s),no_seed=int(fixed[2]),best_constant=int(np.min(fixed)),
                        offset=int(OFFS[np.argmin(fixed)]),oracle=int((~kk.any(axis=1)).sum())))
    res={}
    for name in ('no_seed','best_constant','oracle'):
        r=min(rows,key=lambda x:(x[name],x['no_seed'],abs(x['a']-A0/2),abs(x['s']-S0/2)))
        res[name]=r
    results.append(res)
 print([(name,sum(r[name][name] for r in results),sum(r[name][name]>0 for r in results)) for name in ('no_seed','best_constant','oracle')],flush=True)
 (HERE/'direct_interpolation.json').write_text(json.dumps(results,indent=1))
if __name__=='__main__':
 z=HERE/'interpolate_lattice.npz';fit(np.load(z)['ok'] if z.exists() else lattice())
