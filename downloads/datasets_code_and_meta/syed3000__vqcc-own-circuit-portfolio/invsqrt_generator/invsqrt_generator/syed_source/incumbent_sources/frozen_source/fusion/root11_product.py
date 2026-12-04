# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Root11 seed5/h11 consuming-product model and actual native resource ledger.

This component study does not claim a whole fusion circuit, accuracy, or
all-HMR correctness.  The physical recurrence explicitly retains every
intermediate modular wrap.  The balanced closed form is checked separately.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import precision_sensitivity as ps


def product_word11(D,seed,h):
    return product_word11_coefficient(np.asarray(D,dtype=np.int64)*2,seed,h)


def product_word11_coefficient(C,seed,h):
    C=np.asarray(C,dtype=np.int64);seed=np.asarray(seed,dtype=np.int64);h=np.asarray(h,dtype=np.int64)
    word=(seed&31)|((h&2047)<<5);word^=1<<15
    parity=(C>>8)&1
    for i in range(11):
        q=(word>>(5+i))&1
        if i<8:
            shift=8-i;source=C>>(9-i)
            upper=(C>>shift)&1;lower=(C>>(shift-1))&1
            carry=((lower^upper)*(q^parity^1))^upper
        elif i==8:source=C>>1;carry=(C&1)*(q^parity)
        elif i==9:source=C;carry=q^parity^1
        else:source=2*C;carry=0
        mask=(1<<(5+i))-1
        word=(word&~mask)|((word+(1-2*q)*(source+carry))&mask)
    return word^(1<<15)


def balanced_u11(C,seed,h):
    C=np.asarray(C,dtype=np.int64);q=np.asarray(h,dtype=np.int64)+1024
    F=np.zeros_like(C)
    for i in range(11):
        shift=8-i
        term=(C+(1<<(shift-1)))>>shift if shift>0 else C if i==8 else 2*C+1 if i==9 else 4*C
        F+=(2*((q>>i)&1)-1)*term
    return np.asarray(seed,dtype=np.int64)-F//2


def signed_u(word):return ((word+16384)&32767)-16384


def native_build(cap=46,owners=43,odd=False,extra_coefficient_bits=0,inverse_owners=None,residual_bits=11,
                 seed_bits=5,product_shift=0):
    variant,_,_=ps.ra.load_everything();base=variant.install()['lifecycle'].baseline;ar=base.product_ar;km=base.km
    from branch_prover import generated_text
    from fourier_resource_expectation import exact_expectation
    b=km.CircuitBuilder();b.set_max_qubits(cap)
    assert extra_coefficient_bits in (0,1)
    assert residual_bits in (10,11)
    assert seed_bits in (4,5) and product_shift in (0,1)
    stored=(13 if odd else 12)+extra_coefficient_bits
    word_width=seed_bits+residual_bits
    data=list(b.alloc_qubits(owners));D=data[:stored];word=data[stored:stored+word_width];dirty=data[stored+word_width:]
    C=D if odd else [False]+D;rows=[];b.x(word[-1])

    def source_carry(i,q):
        shift=8+extra_coefficient_bits+product_shift-i;parity=C[8+extra_coefficient_bits+product_shift]
        source=C[shift+1:] if shift>=0 else [False]*(-shift-1)+C
        if shift<=-2:return source,False
        if shift==-1:
            b.cx(parity,q);b.x(q);return source,q
        if shift==0:
            if C[0] is False:return source,False
            carry=b.alloc_qubits(1)[0];b.cx(parity,q);b.ccx(C[0],q,carry);b.cx(parity,q)
            return source,carry
        carry=b.alloc_qubits(1)[0];upper=C[shift];lower=C[shift-1]
        if lower is False:
            b.cx(parity,q);b.ccx(upper,q,carry);b.cx(parity,q)
        else:
            b.cx(upper,lower);b.cx(parity,q);b.x(q);b.ccx(lower,q,carry)
            b.x(q);b.cx(parity,q);b.cx(upper,lower);b.cx(upper,carry)
        return source,carry

    def clear(i,q,value):
        shift=8+extra_coefficient_bits+product_shift-i;parity=C[8+extra_coefficient_bits+product_shift]
        if shift<=-2:assert value is False;return
        if shift==-1:b.x(q);b.cx(parity,q);return
        if shift==0:
            if C[0] is False:assert value is False;return
            b.cx(parity,q);b.del_and(C[0],q,value);b.cx(parity,q);b.free(value);return
        upper=C[shift];lower=C[shift-1]
        if lower is False:
            b.cx(parity,q);b.del_and(upper,q,value);b.cx(parity,q)
        else:
            b.cx(upper,value);b.cx(upper,lower);b.cx(parity,q);b.x(q);b.del_and(lower,q,value)
            b.x(q);b.cx(parity,q);b.cx(upper,lower)
        b.free(value)

    def owned_carry(i):
        shift=8+extra_coefficient_bits+product_shift-i
        return shift>0 or (shift==0 and odd)

    def disposable(source,target,carry,erase):
        aa,bb,preserve=ar._inputs(source,target,carry,False);incoming=carry;debts={}
        for pos,(x,y) in enumerate(zip(aa[:-2],bb[:-2])):
            frame=ar._compute_carry(b,x,y,incoming,preserve=preserve);ar._sum_keep_carry(b,frame)
            if pos==0:erase(incoming)
            else:
                m=b.alloc_bits(1)[0];b.hmr(incoming,m);b.free(incoming);debts[pos]=m
            incoming=frame.outgoing
        ar._finish_top(b,aa,bb,incoming,preserve)
        m=b.alloc_bits(1)[0];b.hmr(incoming,m);b.free(incoming);debts[len(bb)-2]=m
        return ar.CarryDebt(debts,len(bb))

    for i in range(residual_bits):
        q=word[seed_bits+i];target=word[:seed_bits+i]
        for t in target:b.cx(q,t)
        source,carry=source_carry(i,q)
        if owned_carry(i):debt=disposable(source,target,carry,lambda value,i=i,q=q:clear(i,q,value))
        else:
            debt=ar.forward_add(b,source,target,carry_in=carry);clear(i,q,carry)
        rows.append(debt)
        for t in target:b.cx(q,t)
    b.x(word[-1]);f=b.finish_circuit();ft=generated_text(f)
    if inverse_owners is None:inverse_owners=owners
    dropped=owners-inverse_owners;assert 0<=dropped<=len(dirty)
    if dropped:
        for q in dirty[-dropped:]:b.free(q)
        dirty=dirty[:-dropped]
    b.x(word[-1])
    for i in reversed(range(residual_bits)):
        q=word[seed_bits+i];target=word[:seed_bits+i]
        for t in target:b.cx(q,t)
        source,carry=source_carry(i,q)
        def erase(value,i=i,q=q):clear(i,q,value)
        def regenerate(i=i,q=q):return source_carry(i,q)[1]
        released=ar.inverse_add(b,source,target,rows[i],carry_in=carry,
                               dirty_wires=dirty+word[seed_bits:],
                               carry_lifecycle=(erase,regenerate) if owned_carry(i) else None)
        if not released:clear(i,q,carry)
        for t in target:b.cx(q,t)
        assert rows[i].consumed and not rows[i].measurements
    b.x(word[-1]);p=b.finish_circuit();pt=generated_text(p)
    assert b.num_allocated_qubits==inverse_owners
    return f,p,ft,pt,exact_expectation(ft),exact_expectation(pt)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--cap',type=int,default=46);ap.add_argument('--owners',type=int)
    ap.add_argument('--odd',action='store_true')
    ap.add_argument('--extra-coefficient-bits',type=int,choices=(0,1),default=0)
    ap.add_argument('--inverse-owners',type=int)
    ap.add_argument('--coefficient-contract',type=Path)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    if a.owners is None:a.owners=(44 if a.odd else 43)+a.extra_coefficient_bits
    f,p,ft,pt,fc,pc=native_build(a.cap,a.owners,a.odd,a.extra_coefficient_bits,a.inverse_owners)
    f.to_file(str(a.out/'forward.kmb'),format='kmb');p.to_file(str(a.out/'roundtrip.kmb'),format='kmb')
    (a.out/'forward.kmx').write_text(ft);(a.out/'roundtrip.kmx').write_text(pt)
    report=dict(status='ROOT11_PRODUCT_NATIVE_RESOURCE_LEDGER_NOT_CANDIDATE',Q=p.num_qubits,
                data_owners=a.owners,inverse_data_owners=a.inverse_owners if a.inverse_owners is not None else a.owners,
                coefficient_storage_bits=(13 if a.odd else 12)+a.extra_coefficient_bits,
                coefficient_extra_bits=a.extra_coefficient_bits,
                coefficient_can_be_odd=a.odd,forward=fc,roundtrip=pc,
                forward_Toffolis=fc['mean_numeric']['toffoli_like'],
                inverse_Toffolis=pc['mean_numeric']['toffoli_like']-fc['mean_numeric']['toffoli_like'],
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                official_salt_panels_run=0)
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n')
    chart=dict(inputs=0,C_range=[1<<30,-(1<<30)],seed_range=[1<<30,-(1<<30)],
               closed_U_range=[1<<30,-(1<<30)],physical_closed_form_mismatches=0,
               first_mismatch_n=None,top_retirement_failures=0,first_top_failure_n=None,
               numerical_C_seed_choices_are_only_a_model=True)
    digest=hashlib.sha256();contract=json.loads(a.coefficient_contract.read_text()) if a.coefficient_contract else None
    if a.extra_coefficient_bits:
        from root11_fine_coefficient import product as finer_product,balanced as finer_balanced
    for first in range(1<<20,1<<22,65536):
        n=np.arange(first,min(first+65536,1<<22),dtype=np.int64);q=np.sqrt(4*n).astype(np.int64)
        assert np.all(q*q<=4*n) and np.all((q+1)*(q+1)>4*n)
        v=q-2048;d=2*q+1;h=(16*n-d*d)//16
        bits=a.extra_coefficient_bits
        C=np.rint((1<<(37+bits))/d.astype(float)**2).astype(np.int64) if a.odd else 2*np.rint((1<<(36+bits))/d.astype(float)**2).astype(np.int64)
        parity=(v*(v+1)//2)&1;seed=np.rint((8*parity-7)*C/(4096<<bits)).astype(np.int64)
        if contract:
            C=np.asarray(contract['C'],np.int64)[v];seed=np.asarray(contract['base_seed'],np.int64)[v]
        word=finer_product(C,seed,h,bits) if bits else product_word11_coefficient(C,seed,h)
        closed=finer_balanced(C,seed,h,bits) if bits else balanced_u11(C,seed,h)
        physical=signed_u(word)
        bad=np.flatnonzero(physical!=closed);high_bad=np.flatnonzero((((word>>15)^(word>>14))&1)!=1)
        chart['inputs']+=len(n);chart['physical_closed_form_mismatches']+=len(bad)
        chart['top_retirement_failures']+=len(high_bad)
        if len(bad) and chart['first_mismatch_n'] is None:chart['first_mismatch_n']=int(n[bad[0]])
        if len(high_bad) and chart['first_top_failure_n'] is None:chart['first_top_failure_n']=int(n[high_bad[0]])
        for key,values in [('C',C),('seed',seed),('closed_U',closed)]:
            chart[key+'_range'][0]=min(chart[key+'_range'][0],int(values.min()))
            chart[key+'_range'][1]=max(chart[key+'_range'][1],int(values.max()))
        digest.update(physical.astype('<i8').tobytes())
    chart['physical_U_sha256']=digest.hexdigest();report['all_normalized_integer_model']=chart
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
