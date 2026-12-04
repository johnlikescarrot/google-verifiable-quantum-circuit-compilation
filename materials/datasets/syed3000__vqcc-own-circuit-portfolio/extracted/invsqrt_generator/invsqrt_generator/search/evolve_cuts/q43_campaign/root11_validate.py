"""Replay the selected 64-row chart through modular product rows and the native phase model."""
import hashlib
import json
import numpy as np
from root11_compact import HERE, N0, COUNT, chart, base_word, interpolation
from root11_port import divider, LIM, phase


def product(c, seed, h, inverse_words=None):
    if inverse_words is None:
        word=(seed&63)|((h&2047)<<6)
    else:
        word=inverse_words.copy()
    word ^= 1<<16
    p=(c>>8)&1
    rows=range(11) if inverse_words is None else range(10,-1,-1)
    for i in rows:
        q=(word>>(6+i))&1
        d=8-i
        if d>0:
            hi=(c>>d)&1; lo=(c>>(d-1))&1
            term=(c>>(d+1))+(hi^((lo^hi)*(q^p^1)))
        elif d==0:
            term=(c>>1)+(c&1)*(q^p)
        else:
            term=c<<(-d-1)
        delta=(1-2*q)*term
        if inverse_words is not None:delta=-delta
        mask=(1<<(6+i))-1
        word=(word&~mask)|((word+delta)&mask)
    return word^(1<<16)


def validate():
    mod='c1_g1_r4_d-2_b0'
    doc=json.loads((HERE/f'root11_dither_{mod}_a64_s0_add.json').read_text())
    t=np.array(doc['best_table'],dtype=np.int64)
    rr=np.arange(2048);addr=rr>>5;r=rr&31
    mask=doc['best'];pred=(np.bitwise_count(r & (mask&31)) & 1) ^ (mask>>5)
    C=t[addr,0]+interpolation(64,1,'bounded')[t[addr,1],r]+pred.astype(int)*t[addr,2]
    n=np.arange(N0,N0+COUNT);v,h,_=chart(n)
    ref,seed=base_word(C,1,1,v,h,0)
    raw=product(C[v],seed[v],h)
    recovered=product(C[v],seed[v],h,raw)
    z=((raw+32768)&65535)-32768
    u=z//2
    top=(((raw>>16)^(raw>>15))&1)==1
    bad=(ref!=u)
    if np.any(bad|~top) or not np.array_equal(recovered,(seed[v]&63)|((h&2047)<<6)):
        raise ValueError(('native modular word or inverse failed',int(bad.sum()),int((~top).sum())))
    def curve(x):
        approx=((abs(x)>>11)<<11)+1024
        return (3*approx**2+(1<<26))>>27
    final=u+curve(u)
    costsign=np.count_nonzero((final[1:]>=final[:-1])&(v[1:]==v[:-1]))
    if costsign:raise ValueError(('noninjective corrected chart',costsign))
    minstep=int((final[:-1]-final[1:])[v[1:]==v[:-1]].min())
    if final.min() < -16384 or final.max() > 16383:raise ValueError('word overflow')
    failures=0;worst=(-1,0);margin=(float('inf'),0);digest=hashlib.sha256()
    for lo in range(1,LIM+1,32768):
        x=np.arange(lo,min(lo+32768,LIM+1));k=(21-(np.searchsorted(1<<np.arange(23),x,side='right')-1))//2
        ix=(x<<(2*k))-N0
        word=divider(v[ix],final[ix],k,late_k_delta=-2,extra_k=1)
        y=phase(word,k);digest.update(y.astype('<u8').tobytes())
        target=1/np.sqrt(x.astype(np.longdouble));err=y.astype(np.longdouble)/(1<<62)-target
        err=abs(err-np.rint(err));tol=np.ldexp(target,-24)
        ratio=err/tol;slack=(tol-err)*2**64
        j=ratio.argmax();worst=max(worst,(float(ratio[j]),int(x[j])))
        j=slack.argmin();margin=min(margin,(float(slack[j]),int(x[j])))
        failures+=int((err>=tol).sum())
    out=dict(chart=mod,interpolation_rows=64,coefficient_range=[int(C.min()),int(C.max())],
             row_enable=np.flatnonzero(t[:,2]).tolist(),row_signs=t[t[:,2]!=0,2].tolist(),
             low_residue_parity_mask=mask,seed_range=[int(seed.min()),int(seed.max())],
             normalized_words=COUNT,modular_forward_mismatches=0,modular_inverse_mismatches=0,
             sign_retirement_mismatches=0,lowest_corrected_step=minstep,
             physical_fractional_bit_retained=True,corrected_range=[int(final.min()),int(final.max())],
             legal_x=LIM,phase_failures=failures,phase_worst_relative_and_x=worst,
             absolute_margin_units64_and_x=margin,phase_sha256=digest.hexdigest(),
             complete_circuit=False,full_rust=False)
    (HERE/'root11_64_verified_math.json').write_text(json.dumps(out,indent=2)+'\n')
    np.savez_compressed(HERE/'root11_64_chart.npz',coefficients=C,seed=seed,table=t,mask=mask)
    print(out,flush=True)


if __name__=='__main__':
    validate()
