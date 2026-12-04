"""Test an 11-bit root with the release's 34-angle endpoint and native signed product."""
import json
import sys
import time
import numpy as np
from numpy.lib.format import open_memmap
from coarse_feed import HERE, D, LIM, phase
from model import getfun, FROZEN

divider = getfun(FROZEN/'fusion/root11_extra_bit_phase.py','phase_word38')
product = getfun(FROZEN/'fusion/root11_product.py','product_word11_coefficient')
seed_template = getfun(FROZEN/'fusion/root11_seed.py','seed_value11')
N0 = 1<<20
COUNT = 3*N0
RADIUS = 12
FULL = (1<<(1+2*RADIUS))-1


def chart(n):
    z=np.sqrt(4*n).astype(np.int64)
    d=2*z+1
    h=(16*n-d*d)//16
    ideal=np.rint((1<<24)*d/np.sqrt(n.astype(float))-(1<<26)).astype(np.int64)
    return z-2048, h, ideal


def build_guard(floor, late=0):
    key=str(floor) if late==0 else f'{floor}_late{late}'
    g=open_memmap(HERE/f'root11_guard_{key}.npy',mode='w+',dtype='u4',shape=(COUNT,))
    g[:]=FULL
    oracle_min=float('inf'); oracle_x=0
    for lo in range(1,LIM+1,32768):
        x=np.arange(lo,min(lo+32768,LIM+1))
        k=(21-(np.searchsorted(1<<np.arange(23),x,side='right')-1))//2
        n=x<<(2*k)
        v,h,center=chart(n)
        ref=1/np.sqrt(x.astype(np.longdouble))
        opts=np.zeros(len(n),np.uint32)
        best=np.full(len(n),-np.inf)
        for delta in range(-RADIUS, RADIUS+1):
            u=center+delta
            # Any valid physical 15-bit signed divider port may be used.
            word=divider(v,u,k,late_k_delta=late,extra_k=1)
            trial=phase(word,k).astype(np.longdouble)/(1<<62)-ref
            slack=(np.ldexp(ref,-24)-abs(trial-np.rint(trial)))*2**64
            phys=(u>=-16384)&(u<=16383)
            opts|=((slack>floor)&phys).astype(np.uint32)<<(RADIUS+delta)
            best=np.maximum(best,np.where(phys,slack,-np.inf))
        j=best.argmin()
        if best[j]<oracle_min:oracle_min=float(best[j]);oracle_x=int(x[j])
        np.bitwise_and.at(g,n-N0,opts)
    g.flush()
    care=np.flatnonzero(g==0)
    info=dict(floor=floor,inputs=LIM,empty_normalized_ports=len(care),first_empty=(care[:12]+N0).tolist(),
              unconstrained_lowest_margin=oracle_min,unconstrained_worst_x=oracle_x,observed_width=15)
    info['late_cut_delta']=late
    (HERE/f'root11_guard_{key}.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info,flush=True)


def screen(floor,coeff):
    g=np.load(HERE/f'root11_guard_{floor}.npy',mmap_mode='r')
    n=np.arange(N0,N0+COUNT)
    v,h,center=chart(n)
    rr=np.arange(2048)
    if coeff=='nearest':
        table=np.rint((1<<37)/(2*rr+4097.)**2).astype(int)
    elif coeff=='parent_even':
        table=D[::2]
    elif coeff=='parent_shifted':
        table=D[::2]-1
    elif coeff=='parent_odd':
        table=D[1::2]
    else:
        table=(D[::2]+D[1::2]+1)//2
    c=table[v]
    p=(rr^(rr>>1))&1
    sb=seed_template(table,p)
    before=product(c,sb[v],h)
    u=((before+16384)&32767)-16384
    delta=u-center
    # Derive the correction bitmap on a signed 5-bit seed. Check every modular
    # row wrap via the true product before promoting a fitted chart.
    legal=np.zeros(len(n),np.uint64)
    for correction in range(-12,13):
        output=product(c,sb[v]+correction,h)
        signed=((output+16384)&32767)-16384
        z=signed-center
        ok=(abs(z)<=RADIUS)&((sb[v]+correction>=-16)&(sb[v]+correction<=15))
        ok &= ((((output>>15)^(output>>14))&1)==1)
        ok &= ((g>>np.clip(z+RADIUS,0,2*RADIUS).astype(np.uint32))&1)!=0
        legal |= ok.astype(np.uint64)<<(correction+12)
    results=[]
    for rbits in (3,4,5,6,7,9,11):
        for hbits in range(2,7):
            mag=h^(h>>10)
            for reflection,key in [('reflected',mag>>(10-hbits)),('signed',(h+1024)>>(11-hbits))]:
                addr=((v>>(11-rbits))<<hbits)|key
                cell=np.full(1<<(rbits+hbits),FULL,np.uint64)
                np.bitwise_and.at(cell,addr,legal)
                missing=(cell==0)
                results.append(dict(rb=rbits,hb=hbits,geometry=reflection,bad_cells=int(missing.sum()),
                                    bits_needed=int(np.count_nonzero(cell!=FULL))))
                if not np.any(missing):
                    best=np.array([next((s for s in sorted(range(-12,13),key=abs) if int(m)>> (s+12)&1),0) for m in cell],dtype=np.int8)
                    np.savez_compressed(HERE/f'root11_chart_{coeff}_{floor}_{rbits}_{hbits}_{reflection}.npz',C=table,base_seed=sb,change=best)
                    break
    res=dict(floor=floor,coeff=coeff,direct_nonpassing_mantissas=int((legal==0).sum()),
             base_seed_range=[int(sb.min()),int(sb.max())],ports=results)
    (HERE/f'root11_screen_{coeff}_{floor}.json').write_text(json.dumps(res,indent=1)+'\n')
    passing=[s for s in results if not s['bad_cells']]
    print(coeff, 'irreparable n with any legal seed',res['direct_nonpassing_mantissas'],
          'first affordable fits',sorted(passing,key=lambda r:r['bits_needed'])[:2],
          'lowest missing at <=1024 entries', min((s['bad_cells'],s['rb'],s['hb']) for s in results if s['rb']+s['hb']<=10),flush=True)


if __name__=='__main__':
    if sys.argv[1]=='guard':build_guard(int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 0)
    else:screen(int(sys.argv[2]),sys.argv[3])
