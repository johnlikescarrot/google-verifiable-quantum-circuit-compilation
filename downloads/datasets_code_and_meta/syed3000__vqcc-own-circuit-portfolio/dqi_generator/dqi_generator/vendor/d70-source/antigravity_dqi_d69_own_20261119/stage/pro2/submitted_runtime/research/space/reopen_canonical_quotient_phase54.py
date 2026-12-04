# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""54T quotient phase for both canonical GF24/GF12 direction charts."""
from pathlib import Path
import sys,json,random,hashlib,io
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'research/algorithm'))
import reopen_repeated_local_native as B
from tower_inverse import kernel
from field_tensor import parity_pivot
km,Ar,Div,K,np=B.km,B.Ar,B.Div,B.K,B.np
NOTICE=Path(__file__).read_text().splitlines()[0][2:]
GAMMA=2

def mul(a,b):return B.pack(K.kmul(B.unpack(a),B.unpack(b)))

def coefficients(b,mask,weight):
    out=Ar._classical_word(b,24)
    for j in range(24):
        col=mul(weight,1<<j)
        for k in range(24):
            if col>>k&1:b.cx(mask[k],out[j])
    return out

def phase(b,t,flag,inverse_norm,target,mask):
    # Constant1 in conjugate(C) contributes only a classically selected CZ.
    for i in range(12):
        coef=coefficients(b,mask,1<<i)
        for j in range(24):b.ccz(inverse_norm[i],target[j],coef[j])
        b.free(coef)
    for l,r,w in kernel(12):
        first=parity_pivot(b,inverse_norm,l);second=parity_pivot(b,t,r)
        coef=coefficients(b,mask,w|(w<<12))
        Div.Narrow._selected_parity_ccz(b,first,second,(target,),coef)
        b.free(coef);parity_pivot(b,t,r);parity_pivot(b,inverse_norm,l)
    difference=(1^GAMMA)|(GAMMA<<12)
    for i in range(12):
        coef=coefficients(b,mask,mul(1<<i,difference))
        Div.Narrow._selected_parity_ccz(b,inverse_norm[i],flag,(target,),coef);b.free(coef)

def main():
    b=km.CircuitBuilder();t=b.create_quantum_register(12,'finite_direction');flag=b.create_quantum_register(1,'infinity_chart');n=b.create_quantum_register(12,'inverse_norm');target=b.create_quantum_register(24,'target');mask=b.create_classical_register(24,'phase_mask')
    phase(b,t,flag[0],n,target,mask);circ=b.finish_circuit()
    rng=random.Random(2026111414);data=[];mm=[];expected=[]
    for i in range(4097):
        tt=i if i<4096 else 0;f=int(i==4096);nn=rng.randrange(4096);y=rng.randrange(1<<24);m=rng.randrange(1<<24)
        cc=(1|(tt<<12)) if not f else GAMMA<<12;conjugate=cc^(cc>>12)
        value=mul(nn,mul(conjugate,y));data.append([tt,f,nn,y]);mm.append(m);expected.append((value&m).bit_count()&1)
    data=np.array(data,dtype=np.int64);mm=np.array(mm,dtype=np.int64);expected=np.array(expected,dtype=bool)
    for seed in (2026111414,2026111415):
        sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(circ)
        for j,(w,width) in enumerate(((t,12),(flag,1),(n,12),(target,24))):sim.write_across_shots(w,B.bit_matrix(data[:,j],width))
        sim.write_across_shots(mask,B.bit_matrix(mm,24));sim.do(circ)
        for j,(w,width) in enumerate(((t,12),(flag,1),(n,12),(target,24))):assert np.array_equal(sim.read_across_shots(w),B.bit_matrix(data[:,j],width))
        assert np.array_equal(sim.read_phase_flipped_across_shots(),expected)
    buf=io.BytesIO();circ.to_file(buf,format='kmb')
    out=dict(notice=NOTICE,status='PASS_NATIVE_BOTH_CHART_CANONICAL_QUOTIENT_PHASE',T=circ.operation_statistics().num_toffoli_like,Q=circ.num_qubits,data_Q=49,helpers=circ.num_qubits-49,direction_cases=4097,seeds=2,value_errors=0,phase_errors=0,sha256=hashlib.sha256(buf.getvalue()).hexdigest(),map='phase dot(mask, inverse_norm*conjugate(C)*target), C=1+t*theta if f=0, C=2*theta if f=1,t=0',saving_vs_generic84=30,limitations=['inverse_norm is a live12-bit input; computing and erasing it are separate obligations.','This replaces only the quotient-phase kernel after the carry has been normalized; no global phase transport is implied.','The original prefix masks on unscaled inputs remain a separate matching-return problem.'])
    assert out['T']==54 and out['helpers']==0,out
    Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))

if __name__=='__main__':main()
