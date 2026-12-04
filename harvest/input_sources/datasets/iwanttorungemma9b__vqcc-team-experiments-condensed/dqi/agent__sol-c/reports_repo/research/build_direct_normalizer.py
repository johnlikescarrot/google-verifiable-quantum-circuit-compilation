"""A second complete normalizer architecture using direct99T payloads.

Shares the84T inverse-norm contraction and carries a six-bit inverse norm
across the original numerator retirement. Counts/whole-zero comparison must
decide whether it improves the native schedule; no paper subtotal is promoted.
"""
import collections
import datetime
import hashlib
import json
import sys
from pathlib import Path
from build_postprefix_reference import (Builder,ar,stream_inverse,scale_defer as _scale_defer,
    norm_cache,chart,inverse_phase6,scalar_zero_phase as _scalar_zero_phase)
from exp.noscratch.schedules import norm_xor_noscratch as _norm_xor_noscratch
from exp.noscratch.kernels import mul_xor_noscratch
from exp.mul99.kernels import mul24_xor99
from lowwidth import classical_transpose
from search_continuant_liveness import emul
from shared_normalizer_phase import phase as _shared_phase

W=Path('out/work/reverse_arch/current_groups')

def claim(b,word):
    """Reserve specified clean physical outputs; preserve their named order."""
    assert len(set(word))==len(word) and set(word)<=set(b.available)
    for q in word:b.available.remove(q);b.live.add(q)
    b.peak=max(b.peak,len(b.live))

def traced(function):
    def wrapped(b,*args,**kwargs):
        depth=getattr(b,'direct_trace_depth',0)
        record=dict(function=function.__name__,start=len(b.lines),args=args,kwargs=kwargs,
                    clean=list(b.available),classical_start=b.nbits)
        b.direct_trace_depth=depth+1
        try:result=function(b,*args,**kwargs)
        finally:b.direct_trace_depth=depth
        if not depth:
            record.update(end=len(b.lines),result=result)
            if not hasattr(b,'direct_records'):b.direct_records=[]
            b.direct_records.append(record)
        return result
    return wrapped

@traced
def scale_defer(b,x,y):
    return _scale_defer(b,x,y)

@traced
def norm_xor_noscratch(b,x,z,K):
    return _norm_xor_noscratch(b,x,z,K)

@traced
def scalar_zero_phase(b,x,mask):
    return _scalar_zero_phase(b,x,mask)

@traced
def character_with_inverse_norm(b,g,N,constant,terms):
    """Thirty-T character given N=inv0(Norm12(g)); no norm-bank recompute."""
    to,back,K=ar.tower(12);ar.linear_inplace(b,g,to)
    b.cx(g[6:],g[:6]);anc=b.alloc_qubits(1)[0];F=ar.field(12)
    for seg in (0,1):
        x=g[6*seg:6*seg+6]
        for sm,v in ar.tensor(6):
            h=ar.apply(back,v<<(6*seg));offset=b.alloc_bits(1)[0];b.bit_store(offset,False)
            for j in ar.bits(h):b.cx(constant[j],offset)
            co=[]
            for xx,mm in terms:
                for i in range(12):
                    for j in ar.bits(F.mul(1<<i,h)):
                        b.emit('CX',[xx[i],anc],mm[j]);co.append((xx[i],mm[j]))
            ix=list(ar.bits(sm));p=ix[0]
            for j in ix[1:]:b.cx(x[j],x[p]);b.cx(N[j],N[p])
            b.emit('CZ',[x[p],N[p]],offset);b.ccz(x[p],N[p],anc)
            for j in reversed(ix[1:]):b.cx(N[j],N[p]);b.cx(x[j],x[p])
            for q,m in reversed(co):b.emit('CX',[q,anc],m)
            b.free(offset)
    b.free(anc);b.cx(g[6:],g[:6]);ar.linear_inplace(b,g,back)

@traced
def begin_character_keep_norm(b,g,constant,terms,saved):
    """Keep both inverse norm6 and two original norm coordinates."""
    to,back,K=ar.tower(12);ar.linear_inplace(b,g,to)
    # Preserve the provided two coordinates while completing their norm.
    columns,_=norm_cache.layout(len(saved));copies=b.alloc_qubits(len(saved));b.cx(saved,copies)
    N=norm_cache.rebuild(b,g,saved,K)
    nm=stream_inverse(b,N);ar._phase_norm(b,g,nm,K);b.free(nm)
    ar.linear_inplace(b,g,back)
    character_with_inverse_norm(b,g,N,constant,terms)
    return N,copies

@traced
def retire_inverse_norm(b,g,N,saved):
    mask=b.alloc_bits(6);b.hmr(N,mask);b.free(N)
    to,back,K=ar.tower(12);ar.linear_inplace(b,g,to)
    norm=norm_cache.rebuild(b,g,saved,K)
    inverse_phase6(b,norm,mask);b.free(mask)
    ar._erase_norm(b,g,norm,K);b.free(norm)
    ar.linear_inplace(b,g,back)

@traced
def inverse_phase_given_norm_inverse(b,x,N,mask):
    """Classical inverse character when the inverse6 norm is already live:0T."""
    to,back,K=ar.tower(12);ar.linear_inplace(b,x,to)
    mt=classical_transpose(b,mask,back)
    b.cx(x[6:],x[:6]);ar.phase_product(b,x[:6],N,mt[:6]);ar.phase_product(b,x[6:],N,mt[6:])
    b.cx(x[6:],x[:6]);ar.linear_inplace(b,x,back);b.free(mt)

@traced
def shared_phase(b,D,n,Ys,F,masks,mg):
    return _shared_phase(b,D,n,Ys,F,masks,mg)

@traced
def payload_product(b,x,y,z):
    mul24_xor99(b,x,y,z,2048)

def payload_character_closure(b,D,F,targets,masks,source_mask):
    n=b.alloc_qubits(12);norm_xor_noscratch(b,D,n,2048)
    raw,norm_inverse=stream_inverse(b,n,retain=6)
    ar._phase_norm(b,D,raw,2048);b.free(raw)
    shared_phase(b,D,n,targets,F,masks,source_mask)
    # n is no longer needed as a quantum value. Its inverse character uses
    # the kept inverse norm6, then that bank is closed by the nine-T phase.
    nm=b.alloc_bits(12);b.hmr(n,nm);b.free(n)
    direct_norm=b.alloc_qubits(12);norm_xor_noscratch(b,D,direct_norm,2048)
    inverse_phase_given_norm_inverse(b,direct_norm,norm_inverse,nm);b.free(nm)
    retire_inverse_norm(b,direct_norm,norm_inverse,[])
    ar._erase_norm(b,D,direct_norm,2048);b.free(direct_norm)

def postprefix(b,f):
    q=lambda ids:[f'q{i}' for i in ids]
    R=q(f['input_R']['q']);D=q(f['input_U']['q']);A=q(f['input_A']);B=q(f['input_B']);H=q(f['head0'])
    F=f"q{f['high_zero_selector']}";r,g=D[:12],D[12:]
    lo=[f'b{i}' for i in f['outgoing_low_b']];hi=[f'b{i}' for i in f['outgoing_high_b']]
    first,saved=stream_inverse(b,g,retain=2);rm=scale_defer(b,r,g)
    im=stream_inverse(b,g,saved=saved)
    b.cz(g,first);ar.phase_product(b,r,g,rm);b.free(first+rm)
    chart(b,r,F);gm=scale_defer(b,g,r);chart(b,r,F,True)
    hm,saved=stream_inverse(b,g,retain=2);mc=scale_defer(b,A[:12],g)
    N,saved=begin_character_keep_norm(b,g,hm,[(A[:12],mc)],saved)
    b.free(hm+mc);b.checkpoint('old_numerator_normalized_inverse_norm_retained')
    b.x(r[0]);b.cx(F,r[0]);ar.phase_product(b,r,A[:12],lo)
    b.cx(H[12:],A[:12]);b.hmr(A[:12],hi)
    b.free(A[:12]);b.x(r[0]);b.cx(F,r[0])
    # Pay im/g_raw at its bilinear source; gm*g_raw joins the payload phase.
    chart(b,r,F);ar.phase_product(b,g,r,im);chart(b,r,F,True);b.free(im)
    b.x(r[0]);b.cx(F,r[0]);dm=scale_defer(b,r,g)
    zero=b.alloc_bits(12);b.bit_store(zero,False)
    character_with_inverse_norm(b,g,N,zero,[(r,dm)]);b.free(zero+dm)
    retire_inverse_norm(b,g,N,saved)
    b.cswap(F,r,g)
    b.cswap(F,A[12:],R[12:]);b.cswap(F,B[:12],B[12:])
    # The first swap above puts the original cached halves in A.high/R.high.
    claim(b,R[:12]);b.swap(A[12:],R[:12]);b.free(A[12:])
    b.checkpoint('direct_denominator_and_raw_original_payloads')
    # Reuse the released source registers; all initialized outputs are counted.
    claim(b,A);payload_product(b,R,D,A)
    mr=b.alloc_bits(24);b.hmr(R,mr);b.free(R)
    claim(b,R);payload_product(b,B,D,R)
    mb=b.alloc_bits(24);b.hmr(B,mb);b.swap(B,R);b.free(R)
    b.checkpoint('two_direct_99T_payload_products')
    payload_character_closure(b,D,F,[A,B],[mr,mb],gm)
    b.free(mr+mb+gm)
    for x,m in zip(D,f['incoming_gauge_b']):b.emit('Z',[x],f'b{m}')
    fm=b.alloc_bits(1)[0];b.hmr(F,fm);b.free(F);scalar_zero_phase(b,D[12:],fm)
    ar.linear_inplace(b,B,[emul(1<<j,1<<j) for j in range(24)]);b.cx(H[12:],B[:12])
    b.checkpoint('closed_direct_normalizer')

def main():
    gid=int(sys.argv[1]) if len(sys.argv)>1 else 2
    f=json.loads((W/f'g{gid:02d}/interface.json').read_text());prefix=json.loads((W/f'g{gid:02d}/prefix_universal_proof.json').read_text())
    clean=f['input_R']['q'][:12]+[x for x in f['input_clean'] if x!=f['high_zero_selector']]
    b=Builder([f'q{i}' for i in clean],optimized=True,leaves=True);postprefix(b,f)
    keep=(W/f'g{gid:02d}/core.kmx').read_text().splitlines()[:prefix['end']-f['core_start']]
    raw='\n'.join(keep+b.lines)+'\n';dest=W/f'g{gid:02d}/direct_normalizer_v1';dest.mkdir(exist_ok=True)
    (dest/'core.kmx').write_text(raw);(dest/'postprefix.kmx').write_text('\n'.join(b.lines)+'\n')
    c=collections.Counter(s.split()[0] for s in b.lines)
    report=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='EMITTED_NOT_YET_CHECKED',
                group_id=gid,postprefix_T=sum(c[x] for x in ('CCX','CCZ','CSWAP')),native_postprefix_T=f['core_T']-prefix['T'],
                prefix_T=prefix['T'],peak_Q=b.peak,clean_initial=clean,clean_return=b.available,
                milestones=b.milestones,sha256=hashlib.sha256(raw.encode()).hexdigest(),ops=c,
                unit_records=b.unit_records,direct_records=b.direct_records)
    (dest/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ('status','postprefix_T','native_postprefix_T','peak_Q')}))

if __name__=='__main__':main()
