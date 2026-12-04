# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact all-HMR proof of the widened coefficient's shortened inverse row.

All 32768 combinations of an eight-bit target, six-bit source and incoming
carry are checked. This is an arithmetic component proof, not a fusion proof.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import precision_sensitivity as ps
from root11_coefficient import inverse_low_window
from root11_unit import checker


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--owners',type=int,default=43);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    variant,_,_=ps.ra.load_everything();mods=variant.install();base=mods['lifecycle'].baseline;ar=base.ar;km=base.km
    from common import with_registers
    from branch_prover import generated_text,Program
    from fourier_resource_expectation import exact_expectation
    b=km.CircuitBuilder();b.set_max_qubits(46);x=list(b.alloc_qubits(22));b.alloc_qubits(a.owners-22)
    target=x[:8];source=x[8:14];carry=x[14];saved=b.alloc_qubits(1)[0];b.cx(target[7],saved)
    debt=ar.forward_add(b,source,target,carry_in=carry)
    f=with_registers(b.finish_circuit(),{'x':x});ft=generated_text(f)
    phase=b.alloc_bits(1)[0];b.hmr(target[7],phase);b.cx(saved,target[7]);b.cx(target[7],saved);b.free(saved)
    inverse_low_window(b,source,target[:7],debt,carry_in=carry,top_outcome=phase,ar=ar)
    ar.repay_saved_bit(b,target[7],phase)
    c=with_registers(b.finish_circuit(),{'x':x});ct=generated_text(c);assert ct.startswith(ft)
    phases=''.join(f'Z_POW {q} {2.0**(i-7):.14f}\n' for i,q in enumerate(target))
    fp=km.Circuit(ft+phases+ct[len(ft):]);pt=generated_text(fp);program=Program(pt);assert program.modulus==256
    proof,path=checker(mods['root']);proof.CANDIDATE_MODULUS=256
    xs=np.arange(1<<15,dtype=np.uint64)
    expected=((xs&255)+((xs>>8)&63)+((xs>>14)&1))&255
    receipt=proof.prove_native_chunk(program,xs,expected)
    for name,circuit in [('forward',f),('roundtrip',c),('fingerprint',fp)]:
        circuit.to_file(str(a.out/(name+'.kmb')),format='kmb');(a.out/(name+'.kmx')).write_text(generated_text(circuit))
    report=dict(status='PASS_LOW7_COEFFICIENT_TRANSFER_ALL_OPERANDS_ALL_HMR_COMPONENT',
        combinations=1<<15,owner_count=a.owners,Q=c.num_qubits,proof=receipt,
        forward=exact_expectation(ft),roundtrip=exact_expectation(ct),
        checker_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        implementation_sha256=hashlib.sha256((Path(__file__).parent/'root11_coefficient.py').read_bytes()).hexdigest(),
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        fusion_candidate=False,official_salt_panels_run=0)
    (a.out/'proof.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
