# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Fold a nonnegative three-bit correction into the root11 C14 seed.

The correction starts in the three seed owners. Three signed rows have
widths 3,4,5; sign extension is by CX, not by an assumed constant bit.
This prices and proves the arithmetic only. Computing and erasing the
correction value and retiring root/metadata owners are additional costs.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import precision_sensitivity as ps
from root11_unit import checker


def forward(b,C,p,seed,ar):
    seed=list(seed);assert len(seed)==3;rows=[]
    for j,shift in enumerate((12,13,11)):
        if j==2:b.x(p)
        rows.append(ar.forward_signed_row(b,C,seed,shift=-shift,sign=p if j==2 else True))
        if j==2:b.x(p)
        if j<2:
            q=b.alloc_qubits(1)[0];b.cx(seed[-1],q);seed.append(q)
    return seed,rows


def inverse(b,C,p,seed,rows,ar):
    seed=list(seed)
    for j,shift in reversed(list(enumerate((12,13,11)))):
        if j==2:b.x(p)
        source,target,carry=ar._row_inputs(C,seed,shift=-shift,nearest=True,signed_source=False)
        sign=p if j==2 else True
        for q in target:b.cx(sign,q)
        ar.inverse_add(b,source,target,rows[j],carry_in=carry,dirty_wires=C+[p])
        for q in target:b.cx(sign,q)
        if j==2:b.x(p)
        if j:
            q=seed.pop();b.cx(seed[-1],q);b.free(q)
    return seed


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--inverse-owners',type=int,default=44);ap.add_argument('--prove',action='store_true')
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    variant,_,_=ps.ra.load_everything();mods=variant.install();base=mods['lifecycle'].baseline;ar=base.ar;km=base.km
    from common import with_registers
    from branch_prover import generated_text,Program
    from fourier_resource_expectation import exact_expectation
    b=km.CircuitBuilder();b.set_max_qubits(46);x=list(b.alloc_qubits(22));dummy=list(b.alloc_qubits(17))
    C=x[:14];delta=x[14:17];p=x[17];seed=list(b.alloc_qubits(3))
    for source,target in zip(delta,seed):b.cx(source,target)
    seed,rows=forward(b,C,p,seed,ar);f=with_registers(b.finish_circuit(),{'x':x});ft=generated_text(f)
    assert b.num_allocated_qubits==44
    if a.inverse_owners>44:b.alloc_qubits(a.inverse_owners-44)
    elif a.inverse_owners<44:
        for q in dummy[-(44-a.inverse_owners):]:b.free(q)
    middle=generated_text(with_registers(b.finish_circuit(),{'x':x}))
    oldseed=seed[:];seed=inverse(b,C,p,seed,rows,ar)
    for source,target in zip(delta,seed):b.cx(source,target)
    b.free(km.array(seed));c=with_registers(b.finish_circuit(),{'x':x});ct=generated_text(c)
    assert ct.startswith(middle)
    phases=''.join(f'Z_POW {q} {2.0**(i-4):.14f}\n' for i,q in enumerate(oldseed))
    fp=km.Circuit(middle+phases+ct[len(middle):]);pt=generated_text(fp)
    fc=exact_expectation(ft);cc=exact_expectation(ct)
    report=dict(status='NATIVE_CORRECTED_SEED_ARITHMETIC_LEDGER_NOT_CORRECTION_NETWORK',Q=c.num_qubits,
        forward_entry_owners_before_delta=39,forward_entry_including_delta=42,
        forward_exit_owners=44,inverse_entry_owners=a.inverse_owners,
        forward_Toffolis=fc['mean_numeric']['toffoli_like'],
        inverse_Toffolis=cc['mean_numeric']['toffoli_like']-fc['mean_numeric']['toffoli_like'],
        correction_computation_and_erasure_not_included=True,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),official_salt_panels_run=0)
    for name,circuit in [('forward',f),('roundtrip',c),('fingerprint',fp)]:
        circuit.to_file(str(a.out/(name+'.kmb')),format='kmb');(a.out/(name+'.kmx')).write_text(generated_text(circuit))
    if a.prove:
        proof,path=checker(mods['root']);proof.CANDIDATE_MODULUS=32;program=Program(pt);assert program.modulus==32
        Cvalue=np.tile(np.arange(4096,16384,dtype=np.int64),14)
        delta_value=np.repeat(np.tile(np.arange(7,dtype=np.int64),2),12288)
        parity=np.repeat(np.arange(2,dtype=np.int64),7*12288)
        first=delta_value-((Cvalue+2048)>>12)
        valid=(first>=-4)&(first<=3);Cvalue=Cvalue[valid];delta_value=delta_value[valid];parity=parity[valid]
        second=first[valid]-((Cvalue+4096)>>13);assert np.all((second>=-8)&(second<=7))
        wanted=(delta_value-((Cvalue+2048)>>12)-((Cvalue+4096)>>13)+(2*parity-1)*((Cvalue+1024)>>11))&31
        xs=(Cvalue|(delta_value<<14)|(parity<<17)).astype(np.uint64);receipts=[]
        for start in range(0,len(xs),65536):
            receipts.append(proof.prove_native_chunk(program,xs[start:start+65536],wanted[start:start+65536].astype(np.uint64)))
        report.update(status='PASS_CORRECTED_SEED_ARITHMETIC_ALL_CARE_OPERANDS_ALL_HMR_COMPONENT',
            coefficient_range=[4096,16383],correction_range=[0,6],care_requirement='-4 <= delta-round_half_up(C/4096) <= 3',
            combinations=len(xs),proof=receipts,checker_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
