"""Fit original 13-bit interpolation to a low-rank XOR chart of its 64-entry table."""
from margins import *
import itertools
def native_margin():
    f=HERE/'table_margins.npz'
    if f.exists():return np.load(f)['margins']
    M=np.full((4096,9),1<<62,np.int64)
    for a in range(1,LIM+1,CHUNK):
        x=np.arange(a,min(a+CHUNK,LIM+1));v,h,k,d,se,m=inputs(x)
        r=[isqrt((1<<130)//int(z)) for z in x];tar=np.fromiter((((z+1)>>1)&((1<<64)-1) for z in r),np.uint64,len(r));tol=np.fromiter((z>>25 for z in r),np.int64,len(r))
        cache={}
        for j,de in enumerate(STEPS):
            dd=d+de;ss=seedfull(v,dd)//2;wd=prod(dd,ss,h,0,True);mm=((wd+8192)&16383)-8192
            bad=((wd>>14^wd>>13)&1)!=1
            if np.any(bad):M[v[bad],j]=-1<<62
            for e in np.unique(mm-m):
                use=(mm-m)==e
                if abs(e)>24:
                    ph=phase(phase_word(v[use],2*mm[use],k[use]),k[use])<<np.uint64(2)
                    np.minimum.at(M[:,j],v[use],tol[use]-np.abs((ph-tar[use]).view(np.int64)));continue
                if e not in cache:
                    ph=phase(phase_word(v,2*(m+e),k),k)<<np.uint64(2);cache[e]=tol-np.abs((ph-tar).view(np.int64))
                use=(mm-m)==e;np.minimum.at(M[:,j],v[use],cache[e][use])
    for a in range(1<<20,1<<22,CHUNK):
        n=np.arange(a,min(1<<22,a+CHUNK));q=np.sqrt(16*n).astype(np.int64);v=q-4096;h=(64*n-(2*q+1)**2)//64
        for j,de in enumerate(STEPS):
            dd=D[v]+de;ss=seedfull(v,dd)//2;w=prod(dd,ss,h,0,True);bad=((w>>14^w>>13)&1)!=1
            if np.any(bad):M[v[bad],j]=-1<<62
    np.savez_compressed(f,margins=M);return M
def options(m):
    rows=[];gids=np.arange(64)
    for a0,s0,g in zip(A,B,gids):
        v=np.arange(g*64,g*64+64);r=[]
        for a,s in itertools.product(range(max(0,a0-6),min(8191,a0+6)+1),range(max(0,s0-8),min(127,s0+8)+1)):
            ds=coef(a,s,v,13);step=ds-D[v]
            if abs(step).max()>4:continue
            margin=int(m[v,step+4].min())
            if margin>0:r.append((a,s,margin))
        rows.append(r)
    return rows
def fit(cols,baseline,feat):
    # Each root tile either accepts both or forces a column value. Search affine expressions of retained signals.
    v=np.arange(64)
    def pack(z):return int.from_bytes(np.packbits(z,bitorder='little').tobytes(),'little')
    for target in range(20):
        old=(baseline>>target)&1
        opts=[{} for _ in range(64)]
        for g,rs in enumerate(cols):
            for a,s,m in rs:
                word=(int(s)<<13)|int(a);diff=word^int(baseline[g])
                if diff&~(1<<target):continue
                new=word>>target&1;opts[g][new]=m
        srcs=[('1',np.ones(64,np.int64))]+[(f'g{i}',((v>>i)&1)) for i in range(6)]+[(f'b{i}',(baseline>>i)&1)for i in range(20)if i!=target]
        levels=sorted({r for row in opts for r in row.values()})
        def solv(tt):
            flip=np.array([r.get(0,-1)<tt for r in opts]);must=np.array([min(r.get(0,-1),r.get(1,-1))<tt for r in opts])
            if any(max(r.values(),default=-1)<tt for r in opts):return None
            foo,rank=solve([pack(f[must])for _,f in srcs],pack(flip[must]));return foo
        lo=-1;hi=len(levels)
        while lo+1<hi:
            mid=(lo+hi)//2
            if solv(levels[mid]) is None:hi=mid
            else:lo=mid
        if lo<0:continue
        th=levels[lo];cc=solv(th);names=[nm for j,(nm,row)in enumerate(srcs)if cc>>j&1];y=np.zeros(64,np.int64)
        for j,(_,vec)in enumerate(srcs):
            if cc>>j&1:y^=vec
        yield dict(target=target,margin=th,xor=names,changed=int((y!=old).sum()),table=list(map(int,baseline^((old^y)<<target))))
if __name__=='__main__':
    r=options(native_margin());w=(B<<13)|A
    p=list(fit(r,w,None));(HERE/'table_compression.json').write_text(json.dumps(dict(fits=p,choices=r),indent=1,default=int))
    print('alternative options over base',sum(map(len,r))-64,'fits',[(x['target'],x['margin'],x['changed'])for x in p],flush=True)
