"""Search exact fixed-angle margin improvements from coefficient and seed XOR gauges."""
import math
from model import *
from care import seedfull

def load():
    out=HERE/'free_margins.npz'
    if out.exists():return np.load(out)['margins']
    # The delta seed uses original physical seed; its 5-bit wrapping is exact.
    ci=np.arange(8);si=np.arange(8)
    margin=np.full((4096,len(ci),len(si)),(1<<62),np.int64)
    for a in range(1,LIM+1,CHUNK):
        x=np.arange(a,min(a+CHUNK,LIM+1));v,h,k,d,se,m=inputs(x)
        r=[math.isqrt((1<<130)//int(xx)) for xx in x]
        tar=np.fromiter((((z+1)>>1)&((1<<64)-1) for z in r),np.uint64,len(r))
        tol=np.fromiter((z>>25 for z in r),np.int64,len(r))
        phase_m={}
        def values(de,ix):
            if abs(de)>32:
                ph=phase(phase_word(v[ix],2*(m[ix]+de),k[ix]),k[ix])<<np.uint64(2)
                return tol[ix]-np.abs((ph-tar[ix]).view(np.int64))
            if de not in phase_m:
                ph=phase(phase_word(v,2*(m+de),k),k)<<np.uint64(2)
                phase_m[de]=tol-np.abs((ph-tar).view(np.int64))
            return phase_m[de][ix]
        for c in ci:
            dd=d^c
            for s in si:
                # Reject any run whose top retirement is incorrect before updating the remaining cells.
                active=margin[v,c,s]>0
                if not np.any(active):continue
                ix=np.flatnonzero(active);vv=v[ix];word=prod(dd[ix],se[ix]^s,h[ix],0,True)
                bad=((word>>14^word>>13)&1)!=1
                if np.any(bad):margin[vv[bad],c,s]=-1
                dm=(((word+8192)&16383)-8192)-m[ix]
                large=np.abs(dm)>32
                if np.any(large):
                    ix2=ix[large];ph=phase(phase_word(v[ix2],2*(m[ix2]+dm[large]),k[ix2]),k[ix2])<<np.uint64(2)
                    np.minimum.at(margin[:,c,s],v[ix2],tol[ix2]-np.abs((ph-tar[ix2]).view(np.int64)))
                for de in np.unique(dm[~large]):
                    jj=(dm==de);good=values(int(de),ix[jj]);np.minimum.at(margin[:,c,s],vv[jj],good)
    for a in range(1<<20,1<<22,CHUNK):
        n=np.arange(a,min(a+CHUNK,1<<22));q=np.sqrt(16*n).astype(np.int64);v=q-4096;h=(64*n-(2*q+1)**2)//64
        for c in ci:
            for s in si:
                act=margin[v,c,s]>0
                if not np.any(act):continue
                vv=v[act];word=prod(D[vv]^c,S[vv]^s,h[act],0,True);bad=((word>>14^word>>13)&1)!=1
                if np.any(bad):margin[vv[bad],c,s]=-1
    np.savez_compressed(out,margins=margin)
    return margin

def pack(z):return int.from_bytes(np.packbits(z,bitorder='little').tobytes(),'little')
def gauge():
    m=load();v=np.arange(4096);orig=m[:,0,0];levels=np.unique(orig)
    cols=[np.ones(len(v),np.int64)];names=['1']
    for nm,base,nbit in [('v',v,12),('D',D,13),('seed',S,5),('class',v*(v+1)//2,3)]:
        for i in range(nbit):cols.append(base>>i&1);names.append(nm+str(i))
    best=[]
    for c in range(8):
      for s in range(8):
        if c==s==0:continue
        # Output direction may only be a function of other bit coordinates; never overwrite a signal used in its own forward toggle.
        keep=[j for j,n in enumerate(names) if not ((n.startswith('D') and (c>>int(n[1:])&1)) or (n.startswith('seed') and (s>>int(n[4:])&1)))]
        alt=m[:,c,s];bound=np.minimum(np.max(orig),np.max(np.stack([orig,alt]),axis=0).min())
        levels2=np.unique(np.r_[orig[orig<=bound],alt[(alt>=orig.min())&(alt<=bound)]])
        def feasible(t):
            flip=(orig<t);must=flip|(alt<t)
            if np.any(flip&(alt<t)):return None
            return solve([pack(cols[j][must]) for j in keep],pack(flip[must]))[0]
        low=-1;high=len(levels2)
        while low+1<high:
            mid=(low+high)//2
            if feasible(levels2[mid]) is None:high=mid
            else:low=mid
        if low<0:continue
        t=levels2[low];sol=feasible(t);ff=[j for i,j in enumerate(keep) if sol>>i&1]
        ffdata=np.zeros(len(v),np.int64)
        for j in ff:ffdata^=cols[j]
        actual=np.where(ffdata,alt,orig)
        best.append(dict(margin=int(actual.min()),c=c,s=s,xor=[names[j] for j in ff],changed=int(ffdata.sum()),binding=list(np.flatnonzero(actual==actual.min()).astype(int)),bound=int(bound)))
    best.sort(key=lambda x:-x['margin'])
    print('base',int(orig.min()),list(np.flatnonzero(orig==orig.min())),'top',best[:6],flush=True)
    (HERE/'free_gauge.json').write_text(json.dumps(best,indent=1,default=int))
if __name__=='__main__':gauge()
