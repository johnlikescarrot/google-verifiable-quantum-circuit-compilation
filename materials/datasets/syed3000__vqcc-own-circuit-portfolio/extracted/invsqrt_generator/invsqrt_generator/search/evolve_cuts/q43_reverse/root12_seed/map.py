from pathlib import Path
import sys,json,itertools
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT));import scan
sys.path.insert(0,str(ROOT/'q43_frontend'/'rounding'));from model import D,TABLE
scan.SRC=ROOT/'phase_agent/invsqrt.kmx'
def Xs(n,seed):
    rng=np.random.default_rng(seed)
    return np.concatenate([np.arange(1,1025),rng.integers(1,3133453,n//2-1024)]+
        [rng.integers(1<<k,min(3133453,2<<k),n//24+(i<n//2%12))for i,k in enumerate(range(10,22))]).astype(np.int64)
def pack(x):return int.from_bytes(np.packbits(x,bitorder='little'),'little')
def collect(rows,n=8192,seed=220):
    x=Xs(n,seed);k=(21-(np.searchsorted(1<<np.arange(23),x,side='right')-1))//2;nn=x<<(2*k)
    v=np.sqrt(16*nn).astype(int)-4096;h=(64*nn-(8193+2*v)**2)//64;d=D[v];S=np.array(TABLE['seed_full'])[v]//2;r=v*(v+1)//2;F=(1<<n)-1
    bits={f'{a}{i}':pack((s>>i)&1) for a,s,sz in [('d',d,13),('v',v,12),('s',S,5),('r',r,3),('h',h,10)] for i in range(sz)}
    slices={}
    def visit(row,g,q,b,rr,cm,full):
        if row in rows:slices[row]=(q.copy(),b.copy())
    scan.run(n,seed,visit)
    return bits,slices,F
def desc():
    rows=[3668,3674,3793,3812,28145,28174,28262,28313,28362,28367]
    bits,tab,F=collect(rows)
    names={(v^(F if f else 0)):(('!'if f else '')+k)for k,v in bits.items()for f in (0,1)};names[0]='0';names[F]='1'
    for row,(q,b)in tab.items():
        print(row,[(k,names.get(q[k],'?'))for k in range(43) if names.get(q[k],'?')!='?'])
if __name__=='__main__':desc()
