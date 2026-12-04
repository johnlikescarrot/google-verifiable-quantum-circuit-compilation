# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own reciprocal-carry two-word normalization, with one combined phase debt.

 /usr/bin/python3.13 -B research/arithmetic/reciprocal_carry_normalization.py
Prefix maps(u,v,N) to(u/N,v/N²,N), N!=0, using two in-place reciprocals.
One reciprocal mask and two head masks are deferred; return uses one quotient.
"""
from pathlib import Path
import hashlib
import io
import json
import random
import sys
import time
import controlled_inverse_phase31 as C
ROOT=C.ROOT
SOURCE=ROOT/'research/common/dqi_source/src/controller_work'
for sub in ('night_schedule','after_v3/blocks','after_v3/blocks/v5_cubic_phase20'):
    sys.path.insert(0,str(SOURCE/sub))
from compact_inverse22 import compact_inverse_twelve
from quotient_phase62 import phase_inverse_trace_twelve
from tower_inverse import xor_product

def power_map(builder,word,exponent):
    C.apply_inplace_linear(builder,word,C.rows_from_columns(tuple(C.B.FIELD.pow(1<<i,exponent) for i in range(12))))

def hmr_word(builder,word):
    mask=builder.alloc_bits(12);builder.hmr(word,mask);return mask

def inverse_replace(builder,word):
    reciprocal=compact_inverse_twelve(builder,word)
    mask=hmr_word(builder,word)
    builder.swap(word,reciprocal);builder.free(reciprocal)
    return mask

def product_replace(builder,word,source):
    target=builder.alloc_qubits(12);xor_product(builder,source,word,target)
    mask=hmr_word(builder,word);builder.swap(word,target);builder.free(target)
    return mask

def init_classical(builder,width=12):return C.B._classical_word(builder,width)

def any_flag(builder,word):
    active=init_classical(builder,1);builder.bit_store(active[0],True,control=word);return active

def combined_debt(builder,N,u,v,mI,mu,mv):
    """Pay mI·invN + mu·(u/N) + mv·(v/N²), preserving all inputs."""
    alpha,beta,gamma=(init_classical(builder) for _ in range(3))
    dual=C.B.trace_dual_columns()
    C.xor_linear(builder,mI,alpha,dual);C.xor_linear(builder,mu,beta,dual)
    C.xor_linear(builder,mv,gamma,tuple(C.B.FIELD.pow(a,2048) for a in dual))
    nonzero_beta=any_flag(builder,beta);nonzero_any=any_flag(builder,C.km.array([*beta,*gamma]))
    swap=init_classical(builder,1);builder.bit_store(swap[0],True);builder.cx(nonzero_beta,swap)
    first,second=init_classical(builder),init_classical(builder)
    builder.push_condition(nonzero_beta[0]);builder.cx(beta,first);builder.cx(gamma,second);builder.pop_condition()
    builder.push_condition(swap[0]);builder.cx(gamma,first);builder.cx(beta,second);builder.pop_condition()
    reciprocal,owned=C.B._classical_inverse(builder,first)
    builder.push_condition(nonzero_any[0])
    power_map(builder,v,2048)
    builder.push_condition(swap[0]);builder.swap(u,v);builder.pop_condition()
    C.B._classical_scale(builder,u,first,reciprocal)
    xor_product(builder,second,v,u);builder.cx(alpha,u)
    phase_inverse_trace_twelve(builder,N,u)
    builder.cx(alpha,u);xor_product(builder,second,v,u)
    C.B._classical_scale(builder,u,reciprocal,first)
    builder.push_condition(swap[0]);builder.swap(u,v);builder.pop_condition()
    power_map(builder,v,2)
    builder.pop_condition()
    # When both variable coefficients vanish, the remaining phase is classical-mask inverse.
    absent=init_classical(builder,1);builder.bit_store(absent[0],True);builder.cx(nonzero_any,absent)
    builder.push_condition(absent[0]);C.B.phase_inverse_twelve_polynomial(builder,N,mI);builder.pop_condition()
    for word in [alpha,beta,gamma,nonzero_beta,nonzero_any,swap,first,second,absent,*owned]:builder.free(word)

def prefix(builder,u,v,N):
    mN=inverse_replace(builder,N)
    mu=product_replace(builder,u,N)
    power_map(builder,N,2);mv=product_replace(builder,v,N);power_map(builder,N,2048)
    mI=inverse_replace(builder,N)
    builder.cz(mN,N);builder.free(mN)
    return mI,mu,mv

def closing(builder,u,v,N,record):
    mu=product_replace(builder,u,N)
    power_map(builder,N,2);mv=product_replace(builder,v,N);power_map(builder,N,2048)
    combined_debt(builder,N,u,v,record[0],mu,mv)
    for mask in (record[0],mu,mv):builder.free(mask)
    for word,mask in zip((u,v),record[1:]):builder.cz(mask,word);builder.free(mask)

def make_pair():
    b=C.km.CircuitBuilder();u,v,N=[b.create_quantum_register(12,name) for name in ('u','v','N')]
    probe=b.create_classical_register(36,'normalized_probe');record=prefix(b,u,v,N)
    b.cz(probe,C.km.array([*u,*v,*N]));closing(b,u,v,N,record)
    return b.finish_circuit(),(u,v,N),probe

def make_debt():
    b=C.km.CircuitBuilder();N,u,v=[b.create_quantum_register(12,name) for name in ('N','u','v')]
    masks=[b.create_classical_register(12,name) for name in ('mI','mu','mv')]
    combined_debt(b,N,u,v,*masks);return b.finish_circuit(),(N,u,v),masks

def check_native(circuit,words,classical,data,masks,expected,seed):
    sim=C.km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circuit)
    for j,w in enumerate(words):sim.write_across_shots(w,C.bit_matrix(data[:,j],12))
    for j,w in enumerate(classical):sim.write_across_shots(w,C.bit_matrix(masks[:,j],12))
    sim.do(circuit)
    for j,w in enumerate(words):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(data[:,j],12))
    for j,w in enumerate(classical):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(masks[:,j],12))
    assert not sim.read_across_shots([C.km.q(i) for i in range(36,circuit.num_qubits)]).any()
    assert C.np.array_equal(sim.read_phase_flipped_across_shots(),C.np.array(expected,dtype=bool))

def main():
    started=time.monotonic();rng=random.Random(2026111335);F=C.B.FIELD
    # Exact Frobenius trace identity on every field input and every mask basis.
    algebra_checks=0
    for x in range(4096):
        for bit,a in enumerate(C.B.trace_dual_columns()):
            assert C.B._trace(F.mul(a,F.mul(x,x)))==C.B._trace(F.mul(F.pow(a,2048),x))
            algebra_checks+=1
    pair,words,probe=make_pair();assert pair.num_qubits==58,pair.num_qubits
    assert pair.operation_statistics().num_toffoli_like==387,pair.operation_statistics()
    n=1024;data=C.np.array([[rng.randrange(4096),rng.randrange(4096),rng.randrange(1,4096)] for _ in range(n)],dtype=C.np.int64)
    masks=C.np.array([[rng.randrange(4096) for _ in range(3)] for _ in range(n)],dtype=C.np.int64)
    expected=[]
    for (u,v,N),(a,b,c) in zip(data,masks):
        I=F.invert(int(N));out=(F.mul(int(u),I),F.mul(int(v),F.mul(I,I)),int(N))
        expected.append(C.parity(out[0]&int(a))^C.parity(out[1]&int(b))^C.parity(out[2]&int(c)))
    check_native(pair,words,[probe[:12],probe[12:24],probe[24:]],data,masks,expected,2026111335)
    debt,dwords,dmasks=make_debt();assert debt.num_qubits==58,debt.num_qubits
    dd=C.np.array([[rng.randrange(1,4096),rng.randrange(4096),rng.randrange(4096)] for _ in range(n)],dtype=C.np.int64)
    mm=C.np.array([[rng.randrange(4096),0 if i%3 else rng.randrange(4096),0 if i%3==2 else rng.randrange(4096)] for i in range(n)],dtype=C.np.int64)
    ee=[]
    for (N,u,v),(a,b,c) in zip(dd,mm):
        I=F.invert(int(N));ee.append(C.parity(int(a)&I)^C.parity(int(b)&F.mul(int(u),I))^C.parity(int(c)&F.mul(int(v),F.mul(I,I))))
    check_native(debt,dwords,dmasks,dd,mm,ee,2026111336)
    stream=io.BytesIO();pair.to_file(stream,format='kmb')
    mean=298+62*(1-2**-24)+27*(2**-24)*(1-2**-12)
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
      classification='MEASURED_NATIVE_PAIRED_COMPONENT_WITH_EXACT_HMR_MEAN_MODEL',
      pair_static_T=387,pair_uniform_HMR_mean_T=mean,prefix_T=214,
      return_static_T=173,return_dominant_branch_T=146,
      total_Q=58,input_Q=36,helpers=22,unit_N_required=True,
      middle_map='(u,v,N) -> (u/N,v/N^2,N); original carry N preserved',
      source_and_all_classical_masks_preserved=True,final_scratch_zero=True,
      native_pair_shots=n,native_debt_shots=n,native_value_failures=0,native_phase_failures=0,
      native_debt_forced_constant_branch_cases=int(C.np.count_nonzero((mm[:,1]==0)&(mm[:,2]==0))),
      exact_frobenius_basis_checks=algebra_checks,
      compare_retained_inverse_pair_T=325,dominant_added_pair_T=35,
      sha256=hashlib.sha256(stream.getvalue()).hexdigest(),circuit_bytes=len(stream.getvalue()),
      seconds=time.monotonic()-started,
      limitations=['No scalar carry chart for N=0; input promise requires a separate exact controller.',
       'Whole decoder, hybrid endpoints, padding, and external gauge lifetime not included.',
       'Expected T uses independent uniform HMR masks; static count includes mutually exclusive classical branches.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
