# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact own covariant-jet query; no complete hybrid decoder is claimed.

Run: /usr/bin/python3.13 -B research/lead/covariant_jet_query.py
Public q != 0, qprime, h and point. Quantum N,D,V,a,b with
V^2=W+h*N*D, P=a+point*b. Update h <- h+qprime/q and
(N,D,W) <- (D+P*N,q*N,q*W+qprime*N*D+(q*b+qprime*P)*N^2).
The covariant coordinates need only two GF4096 products, exactly84T.
"""
from pathlib import Path
import hashlib
import io
import json
import random
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'pkg/competition/kickmix'))
sys.path.insert(0,str(ROOT/'research/common/dqi_source/src/controller_work/work/round2/milestone152/source'))
import kickmix as km
import numpy as np
from projective_carry import linear_scale,square
from tower_inverse import xor_product
from quantum_reciprocal import xor_linear,bit_matrix

F=km.GF2Field(12)

def add_fixed(builder,source,target,c):
    if c:
        xor_linear(builder,source,target,tuple(F.mul(c,1<<j) for j in range(12)))

def emit(builder,N,D,V,a,b,point,q,h,reverse=False):
    assert q
    rootq=F.pow(q,2048)
    def slope_product():
        add_fixed(builder,b,a,point)
        add_fixed(builder,a,b,h)
        square(builder,b,True)
        linear_scale(builder,b,rootq)
        xor_product(builder,N,b,V)
        linear_scale(builder,b,F.invert(rootq))
        square(builder,b)
        add_fixed(builder,a,b,h)
        add_fixed(builder,b,a,point)
    def value_product():
        add_fixed(builder,b,a,point)
        xor_product(builder,a,N,D)
        add_fixed(builder,b,a,point)
    if reverse:
        linear_scale(builder,D,F.invert(q))
        builder.swap(N,D)
        value_product()
        slope_product()
        linear_scale(builder,V,F.invert(rootq))
    else:
        linear_scale(builder,V,rootq)
        slope_product()
        value_product()
        builder.swap(N,D)
        linear_scale(builder,D,q)

def reference(values,point,q,qprime,h):
    N,D,V,a,b=map(int,values)
    P=a^F.mul(point,b)
    W=F.mul(V,V)^F.mul(h,F.mul(N,D))
    N2=F.mul(N,N)
    newN=D^F.mul(P,N)
    newD=F.mul(q,N)
    newW=F.mul(q,W)^F.mul(qprime,F.mul(N,D))^F.mul(F.mul(q,b)^F.mul(qprime,P),N2)
    newh=h^F.mul(qprime,F.invert(q))
    newV=F.pow(newW^F.mul(newh,F.mul(newN,newD)),2048)
    # Independently compare the two-product covariant formula.
    assert F.mul(newV,newV)==F.mul(q,F.mul(V,V)^F.mul(b^F.mul(h,P),N2))
    return [newN,newD,newV,a,b]

def main():
    start=time.monotonic();rng=random.Random(2026111342);records=[]
    for case in range(8):
        point=rng.randrange(4096);q=rng.randrange(1,4096)
        qprime=0 if case==0 else rng.randrange(4096)
        h=0 if case<2 else rng.randrange(4096)
        builder=km.CircuitBuilder()
        words=[builder.create_quantum_register(12,name) for name in ('N','D','V','a','b')]
        probe=builder.create_classical_register(60,'output_probe')
        emit(builder,*words,point,q,h)
        builder.cz(probe,km.array([wire for word in words for wire in word]))
        emit(builder,*words,point,q,h,True)
        circuit=builder.finish_circuit()
        assert circuit.operation_statistics().num_toffoli_like==168
        assert circuit.num_qubits==60
        values=np.array([[rng.randrange(4096) for _ in words] for _ in range(512)],dtype=np.int64)
        values[:5]=0
        for j in range(5):values[j,j]=1
        expected=np.array([reference(row,point,q,qprime,h) for row in values],dtype=np.int64)
        masks=np.array([[rng.randrange(4096) for _ in words] for _ in values],dtype=np.int64)
        phases=np.array([sum((int(v)&int(m)).bit_count() for v,m in zip(row,mask))&1 for row,mask in zip(expected,masks)],dtype=bool)
        sim=km.Simulator(batch_size=512,seed=2026111342+case);sim.use_same_registers_as(circuit)
        for j,word in enumerate(words):
            sim.write_across_shots(word,bit_matrix(values[:,j],12))
            sim.write_across_shots(probe[12*j:12*j+12],bit_matrix(masks[:,j],12))
        sim.do(circuit)
        for j,word in enumerate(words):assert np.array_equal(sim.read_across_shots(word),bit_matrix(values[:,j],12))
        assert np.array_equal(sim.read_phase_flipped_across_shots(),phases)
        payload=io.BytesIO();circuit.to_file(payload,format='kmb')
        records.append(dict(point=point,q=q,qprime=qprime,h=h,shots=512,phase_failures=0,value_failures=0,roundtrip_T=168,Q=60,sha256=hashlib.sha256(payload.getvalue()).hexdigest()))
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='MEASURED_NATIVE_COMPONENT_AND_EXACT_ALGEBRAIC_IDENTITY',forward_T=84,roundtrip_T=168,quantum_data_bits=60,helpers=0,total_native_cases=4096,records=records,seconds=time.monotonic()-start,limitations=['Public nonzero q at evaluation point is required.','A full mixed-field carry, synthesis, exceptional controller and decoder have not been emitted.','This count does not include normalized head extraction or any complete decoder saving.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({key:value for key,value in report.items() if key!='records'},indent=2))

if __name__=='__main__':main()
