# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Paired scalar inversions sharing their six-bit norm-difference cache.

The source is read-only between calls. Only the invariant cache survives;
current norms are erased/recreated, so a 12-bit consuming target still fits
inside the incumbent 18-helper envelope. No conditional-zero workspace.
"""
from pathlib import Path
import sys,io,json,hashlib,random,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research/arithmetic'),str(Path(__file__).parent)]
import two_endpoint_fold_aligned18 as Old
import norm_cached_field as NC
import sized_field130 as SF
R,C,L,A=Old.R,Old.C,Old.L,Old.A
km=C.km

def invert_with_cache(builder,source,cached=None,*,keep=False):
    assert len(source)==12
    info=NC.quadratic_basis(12)
    NC.apply_inplace_linear(builder,source,info['to_tower'])
    left,right=source[:6],source[6:]
    norm=NC.init_norm(builder,left,right,info['delta'])
    if cached is None:cached=SF.difference_cache(builder,norm)
    assert len(cached)==6
    builder.cx(cached,norm)
    temporary=builder.alloc_qubits(6);masks=[]
    for word in (left,right):
        NC.xor_product(builder,word,norm,temporary)
        builder.swap(word,temporary)
        mask=builder.alloc_bits(6);builder.hmr(temporary,mask);masks.append(mask)
    builder.free(temporary)
    builder.cx(right,left)
    builder.cx(cached,norm)
    builder.cx(right,left)
    NC.phase_product(builder,left,norm,masks[0],NC.kernel(6))
    builder.cx(right,left)
    NC.phase_product(builder,right,norm,masks[1],NC.kernel(6))
    for mask in masks:builder.free(mask)
    builder.cx(cached,norm)
    if not keep:NC.erase_difference_cache(builder,norm,cached)
    NC.erase_norm(builder,left,right,norm,info['delta']);builder.free(norm)
    NC.apply_inplace_linear(builder,source,info['from_tower'])
    return cached if keep else None

def core_closing(builder,P,N,D,masks):
    a,b=P;c,d=D
    cache=invert_with_cache(builder,c,keep=True)
    mac=R.product_replace(builder,a,c)
    R.xor_product(builder,a,d,b)
    mbc=R.product_replace(builder,b,c)
    invert_with_cache(builder,c,cache)
    NC.phase_product(builder,a,c,mac,NC.kernel(12));builder.free(mac)
    NC.phase_product(builder,b,c,mbc,NC.kernel(12));builder.free(mbc)
    R.xor_product(builder,b,d,N)
    for word,mask in zip((a,b),masks):builder.cz(mask,word);builder.free(mask)

def forward(builder,P,N,D,*,rank1_flag=None,orderflag=None):
    return Old.forward(builder,P,N,D,rank1_flag=rank1_flag,orderflag=orderflag)

def closing(builder,P,N,D,record,*,orderflag=None):
    old=L.core_closing;L.core_closing=core_closing
    try:return A.closing(builder,P,N,D,record,orderflag=orderflag)
    finally:L.core_closing=old

def build_inverse():
    b=km.CircuitBuilder();source=b.create_quantum_register(12,'source')
    target=b.create_quantum_register(12,'dirty_target');factor=b.create_quantum_register(12,'factor')
    probe=b.create_classical_register(36,'all_state_probe')
    cache=invert_with_cache(b,source,keep=True)
    # Independent nonlinear intervening action and phase, not just inverse^2.
    NC.xor_product(b,source,factor,target)
    b.cz(probe,km.array([*source,*target,*factor]))
    b.ccz(target[0],source[1],factor[2])
    NC.xor_product(b,source,factor,target)
    invert_with_cache(b,source,cache)
    return b.finish_circuit(),[source,target,factor],probe

def build():
    b=km.CircuitBuilder();words=[b.create_quantum_register(12,n) for n in ('p0','p1','n','d0','d1')]
    order=b.create_quantum_register(1,'order');rank=b.create_quantum_register(1,'caller_rank1')
    probe=b.create_classical_register(60,'parent_probe');P,N,D=words[:2],words[2],words[3:]
    rec=forward(b,P,N,D,rank1_flag=rank[0],orderflag=order[0])
    b.cz(probe,km.array([q for w in words for q in w]));b.ccz(words[0][0],words[2][1],words[4][2])
    closing(b,P,N,D,rec,orderflag=order[0])
    return b.finish_circuit(),words,probe,order,rank

def main():
    started=time.monotonic();rng=random.Random(20261114831);F=C.B.FIELD
    circuit,words,probe=build_inverse();rows=[];masks=[];phases=[]
    for source in range(4096):
        target,factor=rng.randrange(4096),rng.randrange(4096)
        iv=F.invert(source) if source else 0;t=target^F.mul(iv,factor)
        mask=[rng.randrange(4096) for _ in range(3)];out=[iv,t,factor]
        phases.append((sum((x&m).bit_count() for x,m in zip(out,mask))^((t&1)*((iv>>1)&1)*((factor>>2)&1)))&1)
        rows.append([source,target,factor]);masks.append(mask)
    R.check_native(circuit,words,[probe[:12],probe[12:24],probe[24:]],C.np.array(rows,dtype=C.np.int64),C.np.array(masks,dtype=C.np.int64),phases,20261114831)
    R.check_native(circuit,words,[probe[:12],probe[12:24],probe[24:]],C.np.array(rows,dtype=C.np.int64),C.np.array(masks,dtype=C.np.int64),phases,20261114832)
    inverse_pair_T=circuit.operation_statistics().num_toffoli_like-85
    data=[];orders=[]
    for kind in ('rank2','rank1','rank0','infinity_tail'):
        for _ in range(512):
            lam=rng.randrange(1,4096)
            if kind=='rank2':row=[rng.randrange(4096),rng.randrange(4096),lam,rng.randrange(1,4096),rng.randrange(4096)]
            elif kind=='rank1':row=[rng.randrange(4096),rng.randrange(4096),0,0,lam]
            elif kind=='rank0':row=[0,0,lam,0,0]
            else:row=[0,0,0,0,lam]
            data.append(row);orders.append(1 if kind=='rank0' else rng.randrange(2))
    ranks=[int(row[2]==0) for row in data]
    masks=C.np.array([[rng.randrange(4096) for _ in range(5)] for _ in data],dtype=C.np.int64)
    outputs=[A.reference(row,o) for row,o in zip(data,orders)]
    phases=C.np.array([(sum((int(x)&int(m)).bit_count() for x,m in zip(out,mask))^((out[0]&1)*((out[2]>>1)&1)*((out[4]>>2)&1)))&1 for out,mask in zip(outputs,masks)],dtype=bool)
    data=C.np.array(data,dtype=C.np.int64);orders=C.np.array(orders,dtype=C.np.int64);ranks=C.np.array(ranks,dtype=C.np.int64)
    fold,words,probe,order,rank=build();means=[]
    for seed in (20261114833,20261114834):
        sim=km.Simulator(batch_size=len(data),seed=seed);sim.use_same_registers_as(fold)
        for j,w in enumerate(words):sim.write_across_shots(w,C.bit_matrix(data[:,j],12))
        for j in range(5):sim.write_across_shots(probe[12*j:12*(j+1)],C.bit_matrix(masks[:,j],12))
        sim.write_across_shots(order,C.bit_matrix(orders,1));sim.write_across_shots(rank,C.bit_matrix(ranks,1));sim.do(fold)
        for j,w in enumerate(words):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(data[:,j],12))
        assert C.np.array_equal(sim.read_across_shots(order),C.bit_matrix(orders,1))
        assert C.np.array_equal(sim.read_across_shots(rank),C.bit_matrix(ranks,1))
        for j in range(5):assert C.np.array_equal(sim.read_across_shots(probe[12*j:12*(j+1)]),C.bit_matrix(masks[:,j],12))
        assert not sim.read_across_shots([km.q(i) for i in range(62,fold.num_qubits)]).any()
        assert C.np.array_equal(sim.read_phase_flipped_across_shots(),phases)
    stream=io.BytesIO();fold.to_file(stream,format='kmb')
    report=dict(notice=Path(__file__).read_text().splitlines()[0][2:],status='PASS_NATIVE_SHARED_NORM_DIFFERENCE_CACHE',
        inverse_pair_T=inverse_pair_T,old_inverse_pair_T=140,inverse_pair_helpers=circuit.num_qubits-36,
        endpoint_fold_T=fold.operation_statistics().num_toffoli_like-1,old_endpoint_fold_T=662,endpoint_fold_helpers=fold.num_qubits-62,
        saving_static_T=140-inverse_pair_T,inverse_inputs=4096,inverse_seeds=2,endpoint_cases=len(data),endpoint_seeds=2,
        value_errors=0,phase_errors=0,scratch_zero=True,classical_masks_preserved=True,
        source_contract='Source unchanged between its two inversions; invariant 6-bit cache retained, current norm erased/recreated. Zero source is supported.',
        sha256=hashlib.sha256(stream.getvalue()).hexdigest(),seconds=time.monotonic()-started,
        limitations=['Complete-key wrapper and other caller eligibility require independent census.','The tape includes one nonlinear midpoint probe, excluded from quoted endpoint-fold cost.'])
    assert report['saving_static_T']==26,report
    assert report['endpoint_fold_helpers']==18,report
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
