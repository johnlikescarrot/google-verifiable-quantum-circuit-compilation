# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own paired endpoint extraction from two already queried projective triples.

No finite-query, axis-patch, seed, fold, or whole-oracle acceptance claim.
The old rolling-tail flag is an input and is restored exactly on return.
"""
from pathlib import Path
import hashlib
import io
import json
import random
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research/arithmetic'),str(Path(__file__).parent)]
import reciprocal_carry_normalization as Norm
import two_endpoint_reference as Ref
C=Norm.C;km=C.km
from coherent_border import toggle_zero
from tower_inverse import xor_product
from zero_erasure import erase as erase_zero

def flat(words):return km.array([q for word in words for q in word])
def cross(builder,first,other,reverse=False):
    """Crossendpoint q=1 query with reversed local head,84T per direction."""
    n,d,w=other;_,a,b=first
    if reverse:
        builder.swap(n,d);xor_product(builder,b,n,d)
        Norm.power_map(builder,n,2);xor_product(builder,a,n,w);Norm.power_map(builder,n,2048)
    else:
        Norm.power_map(builder,n,2);xor_product(builder,a,n,w);Norm.power_map(builder,n,2048)
        xor_product(builder,b,n,d);builder.swap(n,d)

def erase_tail(builder,flag):
    mask=builder.alloc_bits(1);builder.hmr(flag,mask);builder.free(flag);return mask
def restore_tail(builder,head,current,mask):
    flag=builder.alloc_qubits(1);builder.cx(current,flag)
    toggle_zero(builder,flat(head),flag[0]);builder.cz(mask,flag);builder.free(mask)
    return flag

def prefix(builder,first,second,old_tail):
    order=builder.alloc_qubits(1);toggle_zero(builder,first[0],order[0])
    builder.cswap(order[0],flat(first),flat(second))
    f0=builder.alloc_qubits(1);toggle_zero(builder,first[0],f0[0])
    builder.cswap(f0[0],first[0],first[1])
    old_tail_mask=erase_tail(builder,old_tail)
    norm0=Norm.prefix(builder,first[1],first[2],first[0])
    cross(builder,first,second)
    f1=builder.alloc_qubits(1);toggle_zero(builder,second[0],f1[0])
    builder.cswap(f1[0],second[0],second[1])
    f0_mask=erase_tail(builder,f0)
    norm1=Norm.prefix(builder,second[1],second[2],second[0])
    return dict(order=order,tail=f1,old_tail_mask=old_tail_mask,f0_mask=f0_mask,
                norm0=norm0,norm1=norm1)

def closing(builder,first,second,record):
    order=record['order'];f1=record['tail']
    Norm.closing(builder,second[1],second[2],second[0],record['norm1'])
    f0=restore_tail(builder,second[1:],f1,record['f0_mask'])
    builder.cswap(f1[0],second[0],second[1])
    erase_zero(builder,second[0],f1);builder.free(f1)
    cross(builder,first,second,True)
    Norm.closing(builder,first[1],first[2],first[0],record['norm0'])
    old_tail=restore_tail(builder,first[1:],f0,record['old_tail_mask'])
    builder.cswap(f0[0],first[0],first[1])
    erase_zero(builder,first[0],f0);builder.free(f0)
    builder.cswap(order[0],flat(first),flat(second))
    erase_zero(builder,first[0],order);builder.free(order)
    return old_tail

def build():
    b=km.CircuitBuilder()
    words=[b.create_quantum_register(12,name) for name in ('N0','D0','W0','Ni','Di','Wi')]
    axis=b.create_quantum_register(1,'axis_flag_untouched');tail=b.alloc_qubits(1)
    probe=b.create_classical_register(74,'heads_carries_tail_order_probe')
    rec=prefix(b,words[:3],words[3:],tail)
    b.cz(probe,km.array([*flat(words),*rec['tail'],*rec['order']]))
    restored=closing(b,words[:3],words[3:],rec)
    # Relocate restored logical tail to its original input wire before return.
    return b.finish_circuit(),words,tail,restored,axis,probe

def fixtures(count=288,targeted=512):
    rng=random.Random(2026111341);data=[];expected=[];branches={};source=[]
    for i in range(count):
        weight=i%36
        errors=[(a,rng.randrange(1,4096)) for a in rng.sample(range(1,4096),weight)]
        raw,_=Ref.geometry(Ref.syndromes(errors));heads,flags=Ref.finite_heads(raw)
        triples=Ref.endpoint_triples(raw,heads,[rng.randrange(1,4096),rng.randrange(1,4096)])
        source.append((triples,int(flags[-1]),f'weight{weight}'))
    def jet(N,D,scale):
        n0=N[0];n1=N[1] if len(N)>1 else 0;d0=D[0];d1=D[1] if len(D)>1 else 0
        assert n0 or d0
        return (Ref.F.mul(scale,n0),Ref.F.mul(scale,d0),
            Ref.F.mul(Ref.F.mul(scale,scale),Ref.F.mul(n1,d0)^Ref.F.mul(n0,d1)))
    for i in range(targeted):
        profile=i%8
        while True:
            if profile==0:N=[0,rng.randrange(1,4096)];D=[rng.randrange(1,4096),rng.randrange(4096),1]
            elif profile==1:N=[rng.randrange(1,4096)];D=[rng.randrange(4096),rng.randrange(4096),1]
            elif profile==2:N=[rng.randrange(1,4096)];D=[rng.randrange(4096),1]
            elif profile==3:N=[rng.randrange(1,4096)];D=[rng.randrange(1,4096)]
            elif profile==4:N=[rng.randrange(4096),rng.randrange(1,4096)];D=[rng.randrange(1,4096)]
            elif profile==5:N=[rng.randrange(4096),rng.randrange(1,4096)];D=[rng.randrange(4096),1]
            elif profile==6:N=[rng.randrange(1,4096),rng.randrange(4096)];D=[0,rng.randrange(1,4096),1]
            else:N=[rng.randrange(1,4096),rng.randrange(1,4096)];D=[rng.randrange(1,4096),rng.randrange(4096),1]
            N=Ref.ALG.trim(N)
            if len(N)==1 or Ref.ALG.evaluate_polynomial(D,Ref.F.mul(N[0],Ref.F.invert(N[1]))):break
        scale0,scalei=rng.randrange(1,4096),rng.randrange(1,4096)
        t0=jet(N,D,scale0);exponent=len(D)-len(N)-1
        ni=list(reversed(N));di=list(reversed(D))
        if exponent>=0:ni=[0]*exponent+ni
        else:di=[0]*(-exponent)+di
        ti=jet(ni,di,scalei)
        source.append(([t0,ti],None,f'target{profile}'))
    for i,(triples,oldtail,label) in enumerate(source):
        p=Ref.endpoint_pair(triples)
        t0,t1=triples;c=p['order']
        if c:t0,t1=t1,t0
        f0=int(t0[0]==0)
        if f0:t0=(t0[1],t0[0],t0[2])
        head0,carry0=Ref.normalize(t0)
        if oldtail is None:oldtail=f0^int(head0==(0,0))
        assert oldtail^f0==int(head0==(0,0))
        t1,_=Ref.query(t1,(head0[1],head0[0]),1,0,0)
        f1=int(t1[0]==0)
        if f1:t1=(t1[1],t1[0],t1[2])
        head1,carry1=Ref.normalize(t1)
        assert f0^f1==int(head1==(0,0))
        data.append([*triples[0],*triples[1],oldtail,i&1])
        expected.append([carry0,*head0,carry1,*head1,f1,c])
        key=f'{label}:{c}{f0}{f1}';branches[key]=branches.get(key,0)+1
    return data,expected,branches

def main():
    circuit,words,tail,restored,axis,probe=build();data,outputs,branches=fixtures()
    rng=random.Random(2026111342);rows=len(data)
    masks=C.np.array([[rng.randrange(4096) for _ in range(6)]+[rng.randrange(2),rng.randrange(2)] for _ in range(rows)],dtype=C.np.int64)
    sim=km.Simulator(batch_size=rows,seed=2026111343);sim.use_same_registers_as(circuit)
    data=C.np.array(data,dtype=C.np.int64)
    for j,w in enumerate(words):sim.write_across_shots(w,C.bit_matrix(data[:,j],12))
    sim.write_across_shots(tail,C.bit_matrix(data[:,6],1));sim.write_across_shots(axis,C.bit_matrix(data[:,7],1))
    for j in range(6):sim.write_across_shots(probe[12*j:12*(j+1)],C.bit_matrix(masks[:,j],12))
    sim.write_across_shots(probe[72:],C.bit_matrix(masks[:,6]+2*masks[:,7],2))
    phase=C.np.array([sum((int(x)&int(m)).bit_count() for x,m in zip(row,mask))&1 for row,mask in zip(outputs,masks)],dtype=bool)
    sim.do(circuit)
    for j,w in enumerate(words):assert C.np.array_equal(sim.read_across_shots(w),C.bit_matrix(data[:,j],12))
    assert C.np.array_equal(sim.read_across_shots(restored),C.bit_matrix(data[:,6],1))
    assert C.np.array_equal(sim.read_across_shots(axis),C.bit_matrix(data[:,7],1))
    active=set([*flat(words),*restored,*axis]);scratch=[km.q(i) for i in range(circuit.num_qubits) if km.q(i) not in active]
    assert not sim.read_across_shots(scratch).any()
    assert C.np.array_equal(sim.read_phase_flipped_across_shots(),phase)
    payload=io.BytesIO();circuit.to_file(payload,format='kmb')
    report=dict(copyright=Path(__file__).read_text().splitlines()[0][2:],
      status='PASS_NATIVE_PAIRED_ENDPOINT_EXTRACTION_ONLY',cases=rows,
      static_T=circuit.operation_statistics().num_toffoli_like,Q=circuit.num_qubits,
      input_Q=74,extra_Q=circuit.num_qubits-74,old_tail_input_wire=str(tail),restored_tail_wire=str(restored),
      uniform_HMR_mean_T=circuit.operation_statistics().num_toffoli_like-2*27.000002086-15,
      sha256=hashlib.sha256(payload.getvalue()).hexdigest(),branches=branches,
      limitations=['Already queried triples only; no finite-query geometry circuit or axis-patch integration.',
      'No scalar seed, rank1/pad fold, order erasure at polynomial seam, or outer pipeline included.',
      '288 actual-error and512 targeted rational-profile fixtures are component checks, not official failure-rate evidence.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='branches'},indent=2))

if __name__=='__main__':main()
