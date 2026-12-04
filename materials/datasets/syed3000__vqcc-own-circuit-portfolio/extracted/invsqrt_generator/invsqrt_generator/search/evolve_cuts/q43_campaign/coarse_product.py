"""Fit signed-digit, four-seed-bit numerators against the full-domain native phase contract."""
import sys
from pathlib import Path

import numpy as np
from numpy.lib.format import open_memmap

from coarse_feed import HERE, LIM, D, TABLE, inputs, prod, margin
import json

NORM0=1<<20
COUNT=3*NORM0
RADIUS=16
FLOORS=(0,20_000_000,28_660_648)


def guard_map():
    paths=[HERE/f'coarse_allowed_{z}.npy' for z in FLOORS]
    mats=[open_memmap(p,mode='w+',dtype='u8',shape=(COUNT,)) for p in paths]
    allbits=(1<<(2*RADIUS+1))-1
    for m in mats:m[:]=allbits
    for l in range(1,LIM+1,16384):
        x=np.arange(l,min(l+16384,LIM+1));v,h,k,d,s,u=inputs(x);idx=(x<<(2*k))-NORM0
        val=np.zeros((len(mats),len(x)),dtype=np.uint64)
        for j in range(-RADIUS,RADIUS+1):
            m=margin(x,v,k,u+j)
            for fi,thresh in enumerate(FLOORS):val[fi]|=(m>thresh).astype(np.uint64)<<(j+RADIUS)
        for fi,mat in enumerate(mats):np.bitwise_and.at(mat,idx,val[fi])
    for mat in mats:mat.flush()
    print('full legal input phase displacement tables ready',flush=True)


def coarse_word(d,seed,h,parity_bit=8,last_zero=False,round_mode=0):
    word=(seed&15)|((h&1023)<<4);word^=1<<13;parity=(d>>parity_bit)&1
    for i in range(10):
        q=(word>>(4+i))&1;shift=9-i
        if shift:
            source=d>>(shift+1);upper=(d>>shift)&1;lower=(d>>(shift-1))&1
            carry=upper^((lower^upper)*(q^parity^1))
            if round_mode==1:carry=upper
            if round_mode==2:carry=lower
        else:
            source=d>>1;carry=0 if last_zero else (d&1)*(q^parity)
        mask=(1<<(4+i))-1
        word=(word&~mask)|((word+(1-2*q)*(source+carry))&mask)
    return word^(1<<13)


def initial_arrays():
    n=np.arange(NORM0,NORM0+COUNT,dtype=np.int64);v=np.sqrt(16*n).astype(np.int64)-4096
    h=(64*n-(8193+2*v)**2)//64;d=D[v];s=np.asarray(TABLE['seed_full'],dtype=np.int64)[v]//2
    orig=((prod(d,s,h,0,True)+8192)&16383)-8192
    return v,h,d,s,orig


def screen():
    guard=np.load(HERE/'coarse_allowed_0.npy',mmap_mode='r');v,h,d,s,orig=initial_arrays();res=[]
    offsets=np.arange(-4,5)
    # Each root's available half-product seeds are candidates for genuinely smaller
    # physical seed words. Wrapped words are recomputed on the failing chart.
    for par,last,mode in [(j,b,0)for j in range(6,11)for b in (False,True)]+[(8,b,m)for b in (False,True)for m in (1,2)]:
        table=np.ones((4096,len(offsets)),bool);failcount_by_seed=[];badphysical=[]
        for idx,off in enumerate(offsets):
            ss=s//2+off
            word=coarse_word(d,ss,h,par,last,mode)
            u4=((word+4096)&8191)-4096;delta=2*u4-orig
            ok=np.abs(delta)<=RADIUS
            ok &= ((guard>>np.clip(delta+RADIUS,0,2*RADIUS).astype(np.uint64))&1)!=0
            top=((word>>13)^(word>>12))&1
            badphysical.append(int(np.sum(top!=1)))
            ok &= (ss>=-8)&(ss<=7)&(top!=0)
            table[v[~ok],idx]=False
            failcount_by_seed.append(int(np.sum(~ok)))
        bad=np.flatnonzero(~np.any(table,axis=1));chosen=np.argmax(table,axis=1)-4
        record=dict(parity_bit=par,last_zero=last,round_mode=mode,roots_without_seed=len(bad),first_bad=bad[:12].tolist(),
                     bad_normalized_per_seed=failcount_by_seed,retirement_violations=badphysical)
        res.append(record)
        print(par,last,mode,'infeasible roots',len(bad),'bad at uncorrected seed',failcount_by_seed[4],flush=True)
        np.savez_compressed(HERE/f'coarse_rows_p{par}_z{int(last)}_m{mode}.npz',allowed=table,offsets=offsets,chosen=chosen,bad=bad)
    (HERE/'coarse_rows.json').write_text(json.dumps(res,indent=2)+'\n')


if __name__=='__main__':
    if sys.argv[1]=='guards':guard_map()
    else:screen()
