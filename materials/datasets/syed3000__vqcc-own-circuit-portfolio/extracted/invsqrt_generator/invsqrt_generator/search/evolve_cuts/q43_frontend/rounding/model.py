"""Calculate tolerated native numerator changes using the frozen 34-angle Q43 phase model."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'fusion43_cuts/anchor8_numeric'))
from fit import getfun,phase,phase_word,release
LIM=3133452;CHUNK=65536
FROZEN=release/'F16plus/frozen_source'
TABLE=json.loads((FROZEN/'fusion64/numeric/lattice_d13_half38sel.json').read_text())
FIT=json.loads((release/'kit/F15/fit.json').read_text())
assert FIT['extra_k']==1 and FIT['extra_start']==27
D=np.asarray(TABLE['D'],np.int64);S=np.asarray(TABLE['seed_half'],np.int64)
A=np.asarray(TABLE['A'],np.int64);B=np.asarray(TABLE['S'],np.int64)
norm=getfun(release/'kit/pro5_src/toggle_fit.py','norm')
prod=getfun(FROZEN/'fusion/root12_half_rounding.py','product_word')
def inputs(x):
 v,h,k=norm(x);d=D[v];se=S[v]
 word=prod(d,se,h,0,True);m=((word+8192)&16383)-8192
 return v,h,k,d,se,m
def truth(x,v,k,m):
 word=phase_word(v,2*m,k)
 y=phase(word,k);t=1/np.sqrt(x.astype(np.longdouble));error=y.astype(np.longdouble)/2**62-t
 return np.abs(error-np.rint(error))/np.ldexp(t,-24),y
def cols(x,v,h,k,d,se):
 data=[('D',d,13),('v',v,12),('h',h,10),('k',k,4),('seed',se,5),('A',A[v>>6],13),('S',B[v>>6],6),('x',x,22)]
 labels=['1'];vls=[np.ones(len(x),np.uint8)]
 for name,val,bits in data:
  for j in range(bits):labels.append(f'{name}{j}');vls.append(((val>>j)&1).astype(np.uint8))
 return labels,vls
def components(x,v,h,k,d,se,i):
 q=(h>>i)&1;shift=8-i;upper=(d>>shift)&1;lower=(d>>(shift-1))&1;par=(d>>8)&1
 old=upper^((lower^upper)*(q^par^1))
 return q,upper,lower,old
def solve(cols,t):
  piv={};trace=0
  for j,v in enumerate(cols):
    c=1<<j
    while v and v.bit_length() in piv:
      x,k=piv[v.bit_length()];v^=x;c^=k
    if v:piv[v.bit_length()]=v,c
  while t and t.bit_length() in piv:
    x,k=piv[t.bit_length()];t^=x;trace^=k
  return (trace if not t else None),len(piv)
def run():
 dig=hashlib.sha256();worst=(0,0);bplus=[];bminus=[];peak=0
 for first in range(1,LIM+1,CHUNK):
    x=np.arange(first,min(LIM+1,first+CHUNK));v,h,k,d,se,m=inputs(x)
    for de in (0,1,-1):
        e,ph=truth(x,v,k,m+de)
        if de==0:
            dig.update(ph.astype('<u8').tobytes());j=int(e.argmax());worst=max(worst,(float(e[j]),int(x[j])))
        elif de==1:bplus.append(np.asarray(x[e>=1],np.int32))
        else:bminus.append(np.asarray(x[e>=1],np.int32))
 fp=dig.hexdigest();assert fp==FIT['phase_sha256'],(fp,FIT['phase_sha256'])
 bp=np.concatenate(bplus);bm=np.concatenate(bminus);xc=np.union1d(bp,bm).astype(np.int64)
 v,h,k,d,se,m=inputs(xc);issp=np.isin(xc,bp);issm=np.isin(xc,bm)
 labels,features=cols(xc,v,h,k,d,se);out=[]
 def pack(vals):return int.from_bytes(np.packbits(vals,bitorder='little').tobytes(),'little')
 for i in range(8):
    q,up,lo,old=components(xc,v,h,k,d,se,i)
    delta=(1-2*q)*(1-2*old);must=np.where(delta>0,issp,issm)
    sol,rank=solve([pack(u[must]) for u in features],pack(old[must]))
    out.append(dict(row=i,critical=int(must.sum()),rank=rank,
                    affine_match=[nm for j,nm in enumerate(labels) if sol is not None and sol>>j&1] if sol is not None else None))
 # Save only compact integer phase-critical coordinates.
 np.savez_compressed(HERE/'critical.npz',xp=bp,xm=bm)
 data=dict(baseline_hash=fp,worst=worst,plus_fails=len(bp),minus_fails=len(bm),rows=out)
 (HERE/'single.json').write_text(json.dumps(data,indent=2));print(data,flush=True)
if __name__=='__main__':run()
