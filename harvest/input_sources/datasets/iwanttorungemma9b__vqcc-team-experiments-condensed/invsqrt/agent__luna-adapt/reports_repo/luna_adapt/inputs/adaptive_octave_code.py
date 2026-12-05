"""22-bit adaptive mantissa/exponent code used by invq-c screens.

The 8-bit row selects a mantissa interval. The 14-bit rank packs all valid
(exponent, local-coordinate) states in that row. No q23 flag is present.
"""
import numpy as np
N=3_133_452
ROW_COUNT=256
COORD_COUNT=1<<14

def row_offset(e):
    if e==21:return 0
    if e%2==0:
        if e>=8:
            return sum(1<<(j-7) for j in range(e+2,21,2))
        return 10922 + (6-e)//2
    if e>=7:
        return sum(1<<(j-6) for j in range(e+2,20,2))
    return 10922 + (5-e)//2

def encode_domain():
    row=np.empty(N,dtype=np.uint8);rank=np.empty(N,dtype=np.uint16);expo=np.empty(N,dtype=np.uint8);tidx=np.empty(N,dtype=np.uint16)
    for e in range(22):
        lo=1<<e;hi=min(1<<(e+1),N+1)
        if lo>=hi:continue
        x=np.arange(lo,hi,dtype=np.uint64)
        if e%2==0:
            if e>=7:b=((x-lo)>>(e-7)).astype(np.uint64)
            else:b=((x-lo)*128//lo).astype(np.uint64)
            r=128+b
            if e>=8:
                nn=1<<(e-7);base=lo+(b<<np.uint64(e-7));t=x-base
            else:
                nn=1;t=np.zeros(len(x),dtype=np.uint64)
        elif e==21:
            b=((x-lo)>>np.uint64(14)).astype(np.uint64);r=b
            nn=1<<14;base=lo+(b<<np.uint64(14));t=x-base
        else:
            if e>=6:b=((x-lo)>>(e-6)).astype(np.uint64)
            else:b=((x-lo)*(1<<(6-e))).astype(np.uint64)
            r=64+b
            if e>=7:
                nn=1<<(e-6);base=lo+(b<<np.uint64(e-6));t=x-base
            else:
                nn=1;t=np.zeros(len(x),dtype=np.uint64)
        off=row_offset(e);rr=lo-1;ss=hi-1
        row[rr:ss]=r.astype(np.uint8);rank[rr:ss]=(off+t).astype(np.uint16);expo[rr:ss]=e;tidx[rr:ss]=t.astype(np.uint16)
    return row,rank,expo,tidx

def decode(row,rank):
    row=int(row);rank=int(rank)
    if row<64:return 21,rank
    if row<128:
        intervals=[(8192,19),(10240,17),(10752,15),(10880,13),(10912,11),(10920,9),(10922,7),(10923,5),(10924,3),(10925,1)]
        for end,e in intervals:
            if rank<end:return e,rank-row_offset(e)
        raise ValueError((row,rank))
    intervals=[(8192,20),(10240,18),(10752,16),(10880,14),(10912,12),(10920,10),(10922,8),(10923,6),(10924,4),(10925,2),(10926,0)]
    for end,e in intervals:
        if rank<end:return e,rank-row_offset(e)
    raise ValueError((row,rank))
