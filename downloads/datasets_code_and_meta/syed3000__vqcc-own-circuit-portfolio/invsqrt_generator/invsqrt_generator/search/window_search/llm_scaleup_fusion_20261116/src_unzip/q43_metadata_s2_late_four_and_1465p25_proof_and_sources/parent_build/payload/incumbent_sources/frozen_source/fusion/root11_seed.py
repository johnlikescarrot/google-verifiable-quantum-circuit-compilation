# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Three short rows for a five-bit root11 seed, with exact component proof."""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import precision_sensitivity as ps
import root11_product as product


def seed_value11(C,parity):
    C=np.asarray(C,dtype=np.int64);parity=np.asarray(parity,dtype=np.int64)
    return -((C+2048)>>12)-((C+1024)>>11)+(2*parity-1)*((C+512)>>10)


def forward(b,C,p,ar,km):
    seed=list(b.alloc_qubits(2));rows=[]
    for j in range(3):
        sign=True if j<2 else p
        if j==2:b.x(p)
        debt=ar.forward_signed_row(b,C,seed,shift=-(12-j),sign=sign)
        if j==2:b.x(p)
        rows.append(debt);q=b.alloc_qubits(1)[0];b.x(q)
        if j==2:b.cx(p,q)
        seed.append(q)
    return seed,rows


def inverse(b,C,p,seed,rows,ar,km):
    for j in reversed(range(3)):
        ar.inverse_signed_row(b,C,seed[:2+j],rows[j],shift=-(12-j),sign=seed[2+j])
    b.free(km.array(seed[:2]));b.x(km.array(seed[2:]));b.cx(p,seed[4]);b.free(km.array(seed[2:]))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    variant,_,_=ps.ra.load_everything();mods=variant.install();base=mods['lifecycle'].baseline;ar=base.ar;km=base.km
    from common import with_registers
    from branch_prover import generated_text,Program
    from fourier_resource_expectation import exact_expectation
    from root11_unit import checker
    b=km.CircuitBuilder();b.set_max_qubits(46);x=list(b.alloc_qubits(22));flags=list(b.alloc_qubits(4));C=x[:13];p=x[13]
    seed,rows=forward(b,C,p,ar,km);f=with_registers(b.finish_circuit(),{'x':x});ft=generated_text(f)
    inverse(b,C,p,seed,rows,ar,km);c=with_registers(b.finish_circuit(),{'x':x});ct=generated_text(c);assert ct.startswith(ft)
    fingerprint=''.join(f'Z_POW {q} {2.0**(i-4):.10f}\n' for i,q in enumerate(seed))
    fp=km.Circuit(ft+fingerprint+ct[len(ft):]);text=generated_text(fp);program=Program(text);assert program.modulus==32
    for name,circuit in [('forward',f),('roundtrip',c),('fingerprint',fp)]:
        circuit.to_file(str(a.out/(name+'.kmb')),format='kmb');(a.out/(name+'.kmx')).write_text(generated_text(circuit))
    check,checkpath=checker(mods['root']);check.CANDIDATE_MODULUS=32
    coefficients=np.tile(np.arange(2048,8192,dtype=np.uint64),2);parity=np.repeat(np.arange(2,dtype=np.uint64),6144)
    xs=coefficients|(parity<<np.uint64(13));wanted=(seed_value11(coefficients,parity)&31).astype(np.uint64)
    proof=check.prove_native_chunk(program,xs,wanted)
    fc=exact_expectation(ft);cc=exact_expectation(ct)
    report=dict(status='PASS_SEED5_ALL_COEFFICIENT_VALUES_AND_PARITY_ALL_HMR_COMPONENT',Q=c.num_qubits,
        forward_Toffolis=fc['mean_numeric']['toffoli_like'],inverse_Toffolis=cc['mean_numeric']['toffoli_like']-fc['mean_numeric']['toffoli_like'],
        seed_expression='-round_half_up(C/4096)-round_half_up(C/2048)+(2*p-1)*round_half_up(C/1024)',
        coefficient_range=[2048,8191],inputs=12288,proof=proof,
        checker_sha256=hashlib.sha256(checkpath.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        complete_fusion_candidate=False,official_salt_panels_run=0)
    chart=dict(inputs=0,product_formula_mismatches=0,product_top_retirement_failures=0,seed_range=[32,-32],first_mismatch_n=None,first_top_failure_n=None)
    for first in range(1<<20,1<<22,65536):
        n=np.arange(first,min(first+65536,1<<22),dtype=np.int64);q=np.sqrt(4*n).astype(np.int64);v=q-2048;d=2*q+1;h=(16*n-d*d)//16
        C=np.rint((1<<37)/d.astype(float)**2).astype(np.int64);p=(v^(v>>1))&1;s=seed_value11(C,p)
        word=product.product_word11_coefficient(C,s,h);u=product.signed_u(word);closed=product.balanced_u11(C,s,h)
        bad=np.flatnonzero(u!=closed);high_bad=np.flatnonzero((((word>>15)^(word>>14))&1)!=1)
        chart['inputs']+=len(n);chart['product_formula_mismatches']+=len(bad);chart['product_top_retirement_failures']+=len(high_bad)
        chart['seed_range'][0]=min(chart['seed_range'][0],int(s.min()));chart['seed_range'][1]=max(chart['seed_range'][1],int(s.max()))
        if len(bad) and chart['first_mismatch_n'] is None:chart['first_mismatch_n']=int(n[bad[0]])
        if len(high_bad) and chart['first_top_failure_n'] is None:chart['first_top_failure_n']=int(n[high_bad[0]])
    report['full_normalized_physical_product_model']=chart
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
