"""Refit small bounded interpolation tables to native 11-bit phase constraints."""
import json
import sys
import numpy as np
from root11_port import chart, HERE, N0, COUNT, RADIUS


def base_word(c, cbits, gbits, v, h, bias):
    rr=np.arange(2048)
    frac=16-((2*rr+4097)**2)%16
    # Integer half-up gives a computable seed using C and one root parity.
    den=4096*(1<<cbits)
    num=(8-frac)*(1<<gbits)*c
    s=(num+den//2)//den
    digits=np.empty((2048,11),np.int64)
    for i in range(11):
        sh=8+cbits-gbits-i
        digits[:,i]=(c+(1<<(sh-1)))>>sh if sh>0 else c<<(-sh)
    source=s+(digits.sum(axis=1)+1)//2
    y=source[v]
    for i in range(11): y-=(((h+1024)>>i)&1)*digits[v,i]
    return (y+((bias*(1<<gbits))//4))//(1<<gbits),s


def candidates(cbits,gbits,cwidth,late,bias):
    floor=20000000
    key=str(floor) if late==0 else f'{floor}_late{late}'
    guard=np.load(HERE/f'root11_guard_{key}.npy',mmap_mode='r')
    rr=np.arange(2048)
    nominal=np.rint((1<<(37+cbits))/(2*rr+4097.)**2).astype(np.int64)
    n=np.arange(N0,N0+COUNT);v,h,center=chart(n)
    starts=np.flatnonzero(np.r_[True,v[1:]!=v[:-1]])
    rad=5
    valid=np.zeros((2048,2*rad+1,7),bool)
    for ci,delta in enumerate(range(-rad,rad+1)):
        c=nominal+delta
        base,s=base_word(c,cbits,gbits,v,h,bias)
        drop=15-cwidth
        for bi,b in enumerate(range(-3,4)):
            u=base+b
            approx=((abs(u)>>drop)<<drop) + ((1<<(drop-1)) if drop else 0)
            correction=(3*approx*approx+(1<<26))>>27
            diff=u+correction-center
            ok=(abs(diff)<=RADIUS)&((u<0)==(h>=0))&(u>=-16384)&(u<=16383)
            ok &= ((guard>>np.clip(RADIUS+diff,0,2*RADIUS).astype(np.uint32))&1)!=0
            ok &= (u+correction>=-16384)&(u+correction<=16383)
            valid[:,ci,bi]=np.logical_and.reduceat(ok,starts)
    return nominal,valid


def interpolation(rows, cbits, width):
    span=2048//rows; low=span.bit_length()-1
    # The largest slope is near the lower edge, at < 4 * span in C13 units.
    slope=np.arange((4*span+4)<<cbits)[:,None]
    r=np.arange(span)[None,:]
    f=np.zeros((len(slope),span),np.int64)
    if width=='linear':
        return (slope*(span-1-2*r)+span//2)//span
    for i in range(low):
        shift=low-1-i; sign=(r>>i)&1
        if shift:
            carry=((slope>>shift)&1)*(1-sign)+((slope>>(shift-1))&1)*sign
        else:
            carry=(slope&1)*(1-sign)
        f+=(1-2*sign)*((slope>>(shift+1))+carry)
    return f


def fit(rows,cbits,kernel,nominal,valid):
    span=2048//rows;fs=interpolation(rows,cbits,kernel);around=np.arange(-4,5)
    rad=(valid.shape[1]-1)//2
    plans=[]; total=0
    for addr in range(rows):
        rr=addr*span+np.arange(span)
        centre=np.rint((nominal[None,rr]-fs).mean(axis=1)).astype(np.int64)
        vals=fs[:,None,:]+centre[:,None,None]+around[None,:,None]
        diff=vals-nominal[None,None,rr]
        ok=(abs(diff)<=rad)&valid[rr[None,None,:],np.clip(diff+rad,0,2*rad)]
        count=ok.sum(axis=2)
        # Among equal-coverage solutions, keep the coefficient closest to its nominal value.
        obj=count*100_000-abs(diff).sum(axis=2)
        m,b=np.unravel_index(obj.argmax(),obj.shape)
        bad=rr[~ok[m,b]]
        plans.append(dict(A=int(centre[m]+around[b]),S=int(m),bad=bad.tolist()))
        total+=len(bad)
    return dict(table_rows=rows,kernel=kernel,missing_roots=total,unserved_bins=sum(bool(p['bad']) for p in plans),plans=plans)


def run(cbits,gbits,cwidth,late,bias):
    id_=f'c{cbits}_g{gbits}_r{cwidth}_d{late}_b{bias}'
    nominal,valid=candidates(cbits,gbits,cwidth,late,bias)
    np.savez_compressed(HERE/f'root11_choices_{id_}.npz',nominal=nominal,valid=valid)
    result=[]
    print(id_,'no available coefficient under fixed seed offsets',
          np.count_nonzero(~valid.any(axis=1),axis=0).tolist(),'mixed',
          int((~valid.any(axis=(1,2))).sum()),flush=True)
    for se in [0,-1,1,9]:
        ok=valid.any(axis=2) if se==9 else valid[:,:,se+3]
        for bins in (32,64,128,256):
            for kernel in ('bounded','linear'):
                r=fit(bins,cbits,kernel,nominal,ok)
                r['seed_offset']=se
                result.append(r)
                if kernel=='bounded': print(bins,se,r['missing_roots'],r['unserved_bins'],flush=True)
    (HERE/f'root11_fit_{id_}.json').write_text(json.dumps(result,separators=(',',':'))+'\n')


if __name__=='__main__':
    run(*map(int,sys.argv[1:]))
