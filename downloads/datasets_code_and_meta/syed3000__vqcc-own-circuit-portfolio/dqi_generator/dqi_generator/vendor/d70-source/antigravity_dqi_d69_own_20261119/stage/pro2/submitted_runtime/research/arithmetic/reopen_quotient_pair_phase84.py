# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Fuse independent first/squared-denominator masks into one quotient phase."""
from pathlib import Path
import sys,json,random,hashlib,io
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research/algorithm'),str(ROOT/'research/space')]
import reopen_repeated_local_shared_norm as S
import reopen_canonical_quotient_phase54 as Canon
from tower_inverse import kernel
from field_tensor import parity_pivot
B=S.B;km,Ar,Div,K,np=B.km,B.Ar,B.Div,B.K,B.np

def pull_square_mask(builder,mask):
    out=Ar._classical_word(builder,24)
    for j in range(24):
        square=Ar.mul24(1<<j,1<<j)
        for k in range(24):
            if square>>k&1:builder.cx(mask[k],out[j])
    return out

def generic_many(builder,source,inverse_norm,targets):
    for component,half in ((0,source[12:]),(1,source[:12])):
        for first_form,second_form,weight in kernel(12):
            first=parity_pivot(builder,inverse_norm,first_form)
            second=parity_pivot(builder,half,second_form)
            coefficients=Ar._classical_word(builder,24*len(targets))
            rows=Ar._component_mask_rows(2048,component,weight)
            for index,(_,mask) in enumerate(targets):
                for bit,row in enumerate(rows):
                    for k in range(24):
                        if row>>k&1:builder.cx(mask[k],coefficients[24*index+bit])
            Div.Narrow._selected_parity_ccz(builder,first,second,tuple(word for word,_ in targets),coefficients)
            builder.free(coefficients);parity_pivot(builder,half,second_form);parity_pivot(builder,inverse_norm,first_form)

def canonical_many(builder,t,flag,inverse_norm,targets):
    def coefficients(weight):
        parts=[Canon.coefficients(builder,mask,weight) for _,mask in targets]
        return parts,km.array([bit for part in parts for bit in part])
    for i in range(12):
        parts,_=coefficients(1<<i)
        for (target,_),coef in zip(targets,parts):
            for j in range(24):builder.ccz(inverse_norm[i],target[j],coef[j])
        for part in parts:builder.free(part)
    for left,right,weight in kernel(12):
        first=parity_pivot(builder,inverse_norm,left);second=parity_pivot(builder,t,right)
        parts,coef=coefficients(weight|(weight<<12))
        Div.Narrow._selected_parity_ccz(builder,first,second,tuple(word for word,_ in targets),coef)
        for part in parts:builder.free(part)
        parity_pivot(builder,t,right);parity_pivot(builder,inverse_norm,left)
    difference=(1^Canon.GAMMA)|(Canon.GAMMA<<12)
    for i in range(12):
        parts,coef=coefficients(Ar.mul24(1<<i,difference))
        Div.Narrow._selected_parity_ccz(builder,inverse_norm[i],flag,tuple(word for word,_ in targets),coef)
        for part in parts:builder.free(part)

def phase_pair(builder,source,inverse_norm,D,Z,maskD,maskZ,canonical_flag=None):
    pulled=pull_square_mask(builder,maskZ)
    B.square(builder,Z,True)
    targets=((D,maskD),(Z,pulled))
    if canonical_flag is None:generic_many(builder,source,inverse_norm,targets)
    else:canonical_many(builder,source,canonical_flag,inverse_norm,targets)
    B.square(builder,Z);builder.free(pulled)

def build(canonical=False):
    b=km.CircuitBuilder();source=b.create_quantum_register(12 if canonical else 24,'source')
    flag=b.create_quantum_register(1,'infinity') if canonical else None
    n=b.create_quantum_register(12,'inverse_norm');D=b.create_quantum_register(24,'D');Z=b.create_quantum_register(24,'Z')
    masks=[b.create_classical_register(24,name) for name in ('maskD','maskZ')]
    phase_pair(b,source,n,D,Z,*masks,flag[0] if canonical else None)
    return b.finish_circuit(),source,flag,n,D,Z,masks

def main():
    rng=random.Random(20261114184);rows=[]
    for canonical in (False,True):
        circ,source,flag,n,D,Z,masks=build(canonical);count=4097 if canonical else 1024
        data=[];mm=[];phases=[]
        for i in range(count):
            f=int(canonical and i==4096);s=(0 if f else i) if canonical else rng.randrange(1<<24)
            invnorm=rng.randrange(4096);d,z=rng.randrange(1<<24),rng.randrange(1<<24)
            md=0 if i%4 in (0,1) else rng.randrange(1<<24);mz=0 if i%4 in (0,2) else rng.randrange(1<<24)
            c=((Canon.GAMMA<<12) if f else 1|(s<<12)) if canonical else s
            a=Ar.mul24(invnorm,c^(c>>12));vd=Ar.mul24(a,d);vz=Ar.mul24(Ar.mul24(a,a),z)
            data.append((s,f,invnorm,d,z));mm.append((md,mz));phases.append(((vd&md).bit_count()^(vz&mz).bit_count())&1)
        data=np.array(data,dtype=np.int64);mm=np.array(mm,dtype=np.int64);phases=np.array(phases,dtype=bool)
        for seed in (20261114184,20261114185):
            sim=km.Simulator(batch_size=count,seed=seed);sim.use_same_registers_as(circ)
            for w,j,width in ((source,0,12 if canonical else 24),(n,2,12),(D,3,24),(Z,4,24)):
                sim.write_across_shots(w,B.bit_matrix(data[:,j],width))
            if canonical:sim.write_across_shots(flag,B.bit_matrix(data[:,1],1))
            for j,w in enumerate(masks):sim.write_across_shots(w,B.bit_matrix(mm[:,j],24))
            sim.do(circ)
            for w,j,width in ((source,0,12 if canonical else 24),(n,2,12),(D,3,24),(Z,4,24)):
                assert np.array_equal(sim.read_across_shots(w),B.bit_matrix(data[:,j],width))
            if canonical:assert np.array_equal(sim.read_across_shots(flag),B.bit_matrix(data[:,1],1))
            for j,w in enumerate(masks):assert np.array_equal(sim.read_across_shots(w),B.bit_matrix(mm[:,j],24))
            assert np.array_equal(sim.read_phase_flipped_across_shots(),phases)
        assert circ.num_qubits==(73 if canonical else 84)
        assert circ.operation_statistics().num_toffoli_like==(54 if canonical else 84)
        stream=io.BytesIO();circ.to_file(stream,format='kmb')
        rows.append(dict(canonical=canonical,T=circ.operation_statistics().num_toffoli_like,Q=circ.num_qubits,helpers=0,cases=count,seeds=2,all_four_mask_zero_patterns=True,infinity_included=canonical,value_errors=0,phase_errors=0,sha256=hashlib.sha256(stream.getvalue()).hexdigest()))
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],classification='PASS_NATIVE_FUSED_FIRST_AND_SQUARED_QUOTIENT_PHASES',rows=rows,identity='dot(mZ,Z/N^2)=dot(Square^T*mZ,sqrt(Z)/N)',generic_saving_per_pair=84,canonical_saving_per_pair=54,whole_decoder_generic_model_15_groups=1260,limitations=['The live inverse norm is an input; preparation and erasure are unchanged.','Only the two newly created quotient debts are merged; original prefix debts still require their exact restored witnesses.','No global width or full decoder claim.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
