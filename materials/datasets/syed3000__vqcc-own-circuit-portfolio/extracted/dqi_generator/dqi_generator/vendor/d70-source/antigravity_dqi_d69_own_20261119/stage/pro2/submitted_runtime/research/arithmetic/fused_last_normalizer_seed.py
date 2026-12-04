# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own fused last-head normalization and common scalar seed multiplication.

/usr/bin/python3.13 -B research/arithmetic/fused_last_normalizer_seed.py
For N!=0, prefix maps(u,v,N) to(u/N²,v/N³,1/N), with deferred HMR masks.
The two head fields share seed scale1/N; the represented rational pair is
unchanged by that common projective scale. Closing restores all inputs.
"""
from pathlib import Path
import hashlib,io,json,random,time
import reciprocal_carry_normalization as R
C=R.C

def pay_debt(builder,N,u,v,mI,mu,mv,*,second_power):
    """Pay mI·invN +mu·u/N +mv·v/N**second_power; mI may be None."""
    assert second_power in (1,2)
    alpha,beta,gamma=(R.init_classical(builder) for _ in range(3))
    dual=C.B.trace_dual_columns()
    if mI is not None:C.xor_linear(builder,mI,alpha,dual)
    C.xor_linear(builder,mu,beta,dual)
    gamma_columns=dual if second_power==1 else tuple(C.B.FIELD.pow(a,2048) for a in dual)
    C.xor_linear(builder,mv,gamma,gamma_columns)
    nz_beta=R.any_flag(builder,beta);nz_any=R.any_flag(builder,C.km.array([*beta,*gamma]))
    swap=R.init_classical(builder,1);builder.bit_store(swap[0],True);builder.cx(nz_beta,swap)
    first,second=R.init_classical(builder),R.init_classical(builder)
    builder.push_condition(nz_beta[0]);builder.cx(beta,first);builder.cx(gamma,second);builder.pop_condition()
    builder.push_condition(swap[0]);builder.cx(gamma,first);builder.cx(beta,second);builder.pop_condition()
    reciprocal,owned=C.B._classical_inverse(builder,first)
    builder.push_condition(nz_any[0])
    if second_power==2:R.power_map(builder,v,2048)
    builder.push_condition(swap[0]);builder.swap(u,v);builder.pop_condition()
    C.B._classical_scale(builder,u,first,reciprocal)
    R.xor_product(builder,second,v,u);builder.cx(alpha,u)
    R.phase_inverse_trace_twelve(builder,N,u)
    builder.cx(alpha,u);R.xor_product(builder,second,v,u)
    C.B._classical_scale(builder,u,reciprocal,first)
    builder.push_condition(swap[0]);builder.swap(u,v);builder.pop_condition()
    if second_power==2:R.power_map(builder,v,2)
    builder.pop_condition()
    extra=[]
    if mI is not None:
        absent=R.init_classical(builder,1);builder.bit_store(absent[0],True);builder.cx(nz_any,absent)
        builder.push_condition(absent[0]);C.B.phase_inverse_twelve_polynomial(builder,N,mI);builder.pop_condition()
        extra.append(absent)
    for word in [alpha,beta,gamma,nz_beta,nz_any,swap,first,second,*owned,*extra]:builder.free(word)

def prefix(builder,u,v,N):
    mN=R.inverse_replace(builder,N)
    mu=R.product_replace(builder,u,N)
    R.power_map(builder,N,2);mv=R.product_replace(builder,v,N);R.power_map(builder,N,2048)
    msu=R.product_replace(builder,u,N);msv=R.product_replace(builder,v,N)
    return mN,mu,mv,msu,msv

def closing(builder,u,v,N,record):
    mN,mu,mv,msu,msv=record
    mI=R.inverse_replace(builder,N)
    mt0=R.product_replace(builder,u,N);mt1=R.product_replace(builder,v,N)
    pay_debt(builder,N,u,v,mI,mt0,mt1,second_power=1)
    for mask in (mI,mt0,mt1):builder.free(mask)
    for word,mask in ((u,msu),(v,msv),(N,mN)):builder.cz(mask,word);builder.free(mask)
    mr0=R.product_replace(builder,u,N)
    R.power_map(builder,N,2);mr1=R.product_replace(builder,v,N);R.power_map(builder,N,2048)
    pay_debt(builder,N,u,v,None,mr0,mr1,second_power=2)
    for mask in (mr0,mr1):builder.free(mask)
    for word,mask in ((u,mu),(v,mv)):builder.cz(mask,word);builder.free(mask)

def build():
    b=C.km.CircuitBuilder();words=[b.create_quantum_register(12,name) for name in ('u','v','N')]
    probe=b.create_classical_register(36,'seed_probe');record=prefix(b,*words)
    b.cz(probe,C.km.array([q for w in words for q in w]));closing(b,*words,record)
    return b.finish_circuit(),words,probe

def debt_build(second_power):
    b=C.km.CircuitBuilder();words=[b.create_quantum_register(12,name) for name in ('N','u','v')]
    masks=[b.create_classical_register(12,name) for name in ('mI','mu','mv')]
    pay_debt(b,*words,masks[0] if second_power==1 else None,*masks[1:],second_power=second_power)
    return b.finish_circuit(),words,masks

def main():
    started=time.monotonic();rng=random.Random(2026111339);F=C.B.FIELD
    circuit,words,probe=build();assert circuit.num_qubits==58,circuit.num_qubits
    assert circuit.operation_statistics().num_toffoli_like==617,circuit.operation_statistics()
    n=2048
    data=C.np.array([[0 if i%17==0 else rng.randrange(4096),0 if i%19==0 else rng.randrange(4096),rng.randrange(1,4096)] for i in range(n)],dtype=C.np.int64)
    masks=C.np.array([[rng.randrange(4096) for _ in range(3)] for _ in range(n)],dtype=C.np.int64)
    expected=[]
    for (u,v,N),(a,b,c) in zip(data,masks):
        I=F.invert(int(N));I2=F.mul(I,I);I3=F.mul(I2,I)
        out=(F.mul(int(u),I2),F.mul(int(v),I3),I)
        expected.append(C.parity(out[0]&int(a))^C.parity(out[1]&int(b))^C.parity(out[2]&int(c)))
    R.check_native(circuit,words,[probe[:12],probe[12:24],probe[24:]],data,masks,expected,2026111339)
    debt_cases=[]
    for p in (1,2):
        debt,dwords,dmasks=debt_build(p);assert debt.num_qubits==58
        dd=C.np.array([[rng.randrange(1,4096),rng.randrange(4096),rng.randrange(4096)] for _ in range(512)],dtype=C.np.int64)
        mm=C.np.array([[rng.randrange(4096),0 if i%3 else rng.randrange(4096),0 if i%3==2 else rng.randrange(4096)] for i in range(512)],dtype=C.np.int64)
        ee=[]
        for (N,u,v),(a,b,c) in zip(dd,mm):
            I=F.invert(int(N));Ip=I if p==1 else F.mul(I,I)
            value=(C.parity(int(a)&I) if p==1 else 0)^C.parity(int(b)&F.mul(int(u),I))^C.parity(int(c)&F.mul(int(v),Ip))
            ee.append(value)
        R.check_native(debt,dwords,dmasks,dd,mm,ee,2026111339+p)
        debt_cases.append(dict(second_power=p,shots=512,zero_variable_coefficients=int(C.np.count_nonzero((mm[:,1]==0)&(mm[:,2]==0))),
            phase_failures=0,value_failures=0,static_T=debt.operation_statistics().num_toffoli_like))
    stream=io.BytesIO();circuit.to_file(stream,format='kmb')
    mean=466+124*(1-2**-24)+27*(2**-24)*(1-2**-12)
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
      classification='MEASURED_NATIVE_FUSED_LAST_NORMALIZER_AND_SEED_COMPONENT',
      static_T=617,uniform_HMR_mean_T=mean,dominant_pair_T=590,prefix_T=233,
      return_static_T=384,return_dominant_T=357,total_Q=58,input_Q=36,helpers=22,
      domain='N nonzero; u and v arbitrary, including zero',
      middle_map='(u,v,N) -> (u/N^2,v/N^3,1/N)',
      middle_seed_common_scale='1/N instead of N; caller must use the projective pair consistently',
      native_pair_shots=n,debt_cases=debt_cases,all_inputs_and_masks_preserved=True,all_scratch_zero=True,
      native_value_failures=0,native_phase_failures=0,
      separate_normalizer_and_seed_dominant_T=658,dominant_saving_T=68,
      sha256=hashlib.sha256(stream.getvalue()).hexdigest(),circuit_bytes=len(stream.getvalue()),
      seconds=time.monotonic()-started,
      limitations=['Tail swaps, endpoint fold, seed admission, and full decoder are separate.',
       'The extractor return must skip its already fused last normalization; no double closing.',
       'Projective rescaling is valid only if all downstream numerator/locator conventions are consistent.',
       'Expected T assumes independent uniform HMR masks; static count includes the rare constant-numerator branch.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
