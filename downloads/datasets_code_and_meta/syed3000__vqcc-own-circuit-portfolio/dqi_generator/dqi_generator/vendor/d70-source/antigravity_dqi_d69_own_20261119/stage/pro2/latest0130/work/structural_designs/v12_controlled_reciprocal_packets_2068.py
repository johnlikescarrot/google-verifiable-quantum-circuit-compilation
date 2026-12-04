# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""NEW all-fifteen reciprocal packets with the actual V12 late flag rules.

This changes the carry gauge, not the inherited first/second zero predicates,
the rolling flag's physical owner, the endpoint controller, or padding.  All
source and product masks are paid on their actual restored inputs.  The final
packet has no following input and does not claim the old retained-child tariff.
"""
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import io,json,random,time
import v12_reciprocal_early_packets_2067 as Early

Packet,Key,P,Algebra,Controller,SPEC=Early.Packet,Early.Key,Early.P,Early.Algebra,Early.Controller,Early.SPEC
A,B,km,np=Packet.A,Packet.B,Packet.km,Packet.np
HERE,ROOT=Early.HERE,Early.ROOT
NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'
EARLY_SHA='32df528952b89f9ca664b6772ce43b159e027e31d131aaf1e87e3ca4aa5f8d5e'


def late_prefix(b,N,D,Z,previous,following=(),first=False):
    previous_mask=None
    if first:f=previous
    else:
        previous_mask=b.alloc_bits(1);b.hmr(previous,previous_mask);b.free(previous);f=b.alloc_qubits(1)
    Controller.toggle_zero(b,N,f[0]);b.ccx(f[0],D,N)
    source_inverse=A.inverse_deferred(b,N)
    dp=Packet.scaled_product(b,N,D,1);zp=Packet.scaled_product(b,N,Z,2)
    b.cx(D[12:],Z[:12]);b.cx(f[0],D[0])
    second_inverse=Controller.inverse_with_zero(b,Z,f[0])
    input_products=tuple(Packet.scaled_product(b,N,w,j+1) for j,w in enumerate(following))
    return dict(builder_id=id(b),flag=f,first=first,previous_mask=previous_mask,
                source_inverse=source_inverse,head_products=(dp,zp),second_inverse=second_inverse,
                input_products=input_products,following=tuple(tuple(w) for w in following),closed=False)


def late_closing(b,N,D,Z,following,rec):
    assert id(b)==rec['builder_id'] and not rec['closed']
    assert tuple(tuple(w) for w in following)==rec['following']
    f=rec['flag'];Controller.inverse_with_zero(b,Z,f[0],True)
    A.repay_source_masks(b,Z,rec['second_inverse']);b.cx(f[0],D[0]);b.cx(D[12:],Z[:12])
    inverse_return=A.inverse_deferred(b,N);A.repay_source_masks(b,N,rec['source_inverse'])
    words=(D,Z,*following);exponents=(1,2,*range(1,len(following)+1))
    returned=tuple(Packet.scaled_product(b,N,w,e) for w,e in zip(words,exponents))
    for w,r in zip(words,(*rec['head_products'],*rec['input_products'])):A.repay_product_input(b,w,r)
    phases=[];pulled=[]
    for w,e,r in zip(words,exponents,returned):
        if e==2:
            mask=Packet.PairPhase.pull_square_mask(b,r.old_target_mask);pulled.append(mask);B.square(b,w,True)
        else:mask=r.old_target_mask
        phases.append((w,mask))
    A.phase_affine_quotient(b,N,phases,constant_mask=A.source_mask(inverse_return))
    for w,e in zip(words,exponents):
        if e==2:B.square(b,w)
    for mask in pulled:b.free(mask)
    for r in returned:A.free_product_mask(b,r)
    A.free_source_masks(b,inverse_return)
    b.ccx(f[0],D,N);Controller.erase(b,N,f)
    if rec['first']:previous=f
    else:
        b.free(f);previous=b.alloc_qubits(1);Controller.toggle_zero(b,D,previous[0])
        b.cz(rec['previous_mask'],previous);b.free(rec['previous_mask'])
    rec['closed']=True
    return previous


def extraction_prefix(b,words,carry,stage):
    tail=Key.Rolling(b);special=P.first3_prefix(b,words,carry,tail,stage);groups=[]
    for group,node in enumerate(range(3,18)):
        slot=3+2*group;current,Z=words[slot:slot+2];h=P.initial_connection(slot,node)
        if group==0:P.connect_pair(b,current,Z,h)
        query_h=[]
        for old in range(slot):
            query_h.append(h);P.pair_query(b,words[old],current,carry,Z,SPEC['slots'][old],node,h)
            h^=P.F.invert(Algebra.K.q_constant(SPEC['slots'][old])^Algebra.K.q_constant(node))
        assert h==0
        following=words[slot+2:slot+4] if group<14 else []
        if following:P.connect_pair(b,*following,P.initial_connection(slot+2,node+1))
        if group<7:local=Packet.prefix(b,current,carry,Z,following)
        else:
            local=late_prefix(b,current,carry,Z,km.array([tail.current]),following,first=group==7)
            tail.current=local['flag'][0]
        b.swap(current,carry);P.node_view(b,current,node);P.node_view(b,Z,node)
        groups.append(dict(slot=slot,node=node,query_h=query_h,local=local,late=group>=7))
        stage(dict(stage='v12_all_reciprocal_packet_prefix',slot=slot+1,late=group>=7))
    return SimpleNamespace(tail=tail,groups=groups,special=special,closed=False)


def extraction_closing(b,words,carry,record,stage):
    for index in reversed(range(15)):
        g=record.groups[index];slot,node=g['slot'],g['node'];current,Z=words[slot:slot+2]
        following=words[slot+2:slot+4] if index<14 else []
        P.node_view(b,current,node);P.node_view(b,Z,node);b.swap(current,carry)
        if g['late']:
            g['local']['flag']=km.array([record.tail.current])
            previous=late_closing(b,current,carry,Z,following,g['local']);record.tail.current=previous[0]
        else:Packet.closing(b,current,carry,Z,following,g['local'])
        if following:P.connect_pair(b,*following,P.initial_connection(slot+2,node+1))
        for old in reversed(range(slot)):
            P.pair_query(b,words[old],current,carry,Z,SPEC['slots'][old],node,g['query_h'][old],True)
        if index==0:P.connect_pair(b,current,Z,P.initial_connection(slot,node))
        stage(dict(stage='v12_all_reciprocal_packet_return',slot=slot))
    record.tail.close();P.first3_closing(b,words,carry,record.special,stage);record.closed=True


@contextmanager
def binding():
    assert Packet.sha(Early.__file__)==EARLY_SHA
    old=Key.extraction_prefix,Key.extraction_closing
    Key.extraction_prefix,Key.extraction_closing=extraction_prefix,extraction_closing
    try:yield
    finally:Key.extraction_prefix,Key.extraction_closing=old


def finite(raw):
    heads=[];carry=(1,0);offset=0;prev=0;rows=[]
    for kind,node in SPEC['groups']:
        slot=len(heads);u=tuple(raw[offset:offset+2]);offset+=2
        incoming=carry if slot>=3 else(1,0)
        n=Algebra.K.kmul(incoming,u);d=incoming;z=None;h=0
        if kind=='pair':
            v=tuple(raw[offset:offset+2]);offset+=2
            for source in SPEC['slots'][:slot]:h^=P.F.invert(Algebra.K.q_constant(source)^Algebra.K.q_constant(node))
            z=Algebra.K.kmul(Algebra.K.kmul(incoming,incoming),Algebra.K.kadd(v,Algebra.K.kscale(u,h)))
        for j,head in enumerate(heads):n,d,z,h=Algebra.R.prefix_query(n,d,z,h,head,SPEC['slots'][j],node)
        firstzero=int(n==(0,0));zeroD=int(d==(0,0))
        if slot==17:assert prev==0
        if slot>17:assert prev==zeroD
        if firstzero and slot<17:return None,dict(slot=slot,kind='early_first_zero')
        if firstzero:n,d_selected=d,n
        else:d_selected=d
        assert n!=(0,0)
        ni=Algebra.K.kinv(n);H0=Algebra.K.kmul(d_selected,ni)
        if kind=='pair':
            assert h==0
            second=Algebra.K.kadd(Algebra.K.kmul(z,Algebra.K.kmul(ni,ni)),(H0[1],0));secondzero=int(second==(0,0))
            if secondzero and slot<17:return None,dict(slot=slot+1,kind='early_second_zero')
            H1=(0,0) if secondzero else Algebra.K.kinv(second)
            if slot>=17:prev=firstzero^secondzero
            heads.extend(([H0[0]^P.F.mul(2*node,H0[1]),H0[1]],[H1[0]^P.F.mul(2*node,H1[1]),H1[1]]))
            rows.append(dict(slot=slot,first_zero=firstzero,second_zero=secondzero,previous=zeroD,outgoing=prev))
        else:
            heads.append([H0[0]^P.F.mul(2*node,H0[1]),H0[1]])
            if slot>=17:prev=firstzero
        carry=(Algebra.K.kinv(n) if kind=='pair' and slot>=3 else n) if len(heads)>3 else(1,0)
    return dict(heads=heads,carry=carry,tail=prev,rows=rows),None


def algebra():
    old=Early.finite;Early.finite=finite
    try:result=Early.algebra()
    finally:Early.finite=old
    result['all15_reciprocal_carries']=True
    return result


def build(first,next_count,count=False):
    b=Packet.CountingBuilder(890) if count else km.CircuitBuilder()
    if not count:b.set_max_qubits(890)
    words=[b.create_quantum_register(24,'actual_late_word_'+str(j)) for j in range(5)]
    context=b.create_quantum_register(744,'all_other_actual_source_context');previous=b.alloc_qubits(1)
    source=km.array([*(q for w in words for q in w),*context,*previous])
    dirty=b.alloc_bits(180);b.bit_store(dirty,True);b.free(dirty)
    probe=b.create_classical_register(865,'late_reciprocal_cut_probe')
    rec=late_prefix(b,*words[:3],previous,words[3:3+next_count],first)
    cut=km.array([*(q for w in words for q in w),*context,*rec['flag']]);prefix_T=b.T if count else None
    assert b.num_allocated_qubits==865
    b.cz(probe,cut)
    returned=late_closing(b,*words[:3],words[3:3+next_count],rec)
    restore=km.array([*(q for w in words for q in w),*context,*returned])
    assert b.num_allocated_qubits==865
    if count:
        expected=1509+198*next_count+(115 if first else 138)
        assert b.T==expected,(first,next_count,b.T,expected)
        return dict(first=first,next_count=next_count,T=b.T,prefix_T=prefix_T,closing_T=b.T-prefix_T,
                    Q=b.Q,cut_Q=865,return_Q=865)
    return b.finish_circuit(),words,source,cut,restore,probe


def native(first,next_count):
    census=build(first,next_count,True);circuit,words,source,cut,restore,probe=build(first,next_count)
    rng=random.Random(202611152068+int(first)*100+next_count);cases=32
    original=np.asarray([[rng.randrange(2) for _ in range(cases)] for _ in range(865)],dtype=bool)
    expected=original.copy();probes=np.asarray([[rng.randrange(2) for _ in range(cases)] for _ in range(865)],dtype=bool)
    profiles=[]
    for i in range(cases):
        n,d,z=rng.randrange(1,1<<24),rng.randrange(1,1<<24),rng.randrange(1<<24)
        profile=i%4
        if profile==1:n=z=0
        if profile==3:
            d=0
            if not first:z=0
        c=n or d;rho=Packet.inverse(c);h0=Packet.mul(d,rho)
        if profile==2:z=Packet.mul(Packet.mul(c,c),h0>>12)
        h1=Packet.inverse(Packet.mul(z,Packet.mul(rho,rho))^(h0>>12))
        values=[n,d,z,rng.randrange(1<<24),rng.randrange(1<<24)]
        changed=[rho,h0^int(n==0),h1,*values[3:]]
        for j in range(next_count):changed[3+j]=Packet.mul(values[3+j],rho if j==0 else Packet.mul(rho,rho))
        for j,(x,y) in enumerate(zip(values,changed)):
            original[24*j:24*(j+1),i]=Packet.bits([x],24)[:,0]
            expected[24*j:24*(j+1),i]=Packet.bits([y],24)[:,0]
        original[-1,i]=False if first else d==0
        expected[-1,i]=(n==0)^(h1==0);profiles.append(profile)
    phase=((expected&probes).sum(axis=0)&1).astype(bool)
    for seed in (20261115206811,20261115206821):
        sim=km.Simulator(batch_size=cases,seed=seed);sim.use_same_registers_as(circuit)
        sim.write_across_shots(source,original);sim.write_across_shots(probe,probes);sim.do(circuit)
        assert np.array_equal(sim.read_across_shots(restore),original),('values',first,next_count,seed)
        assert np.array_equal(sim.read_across_shots(probe),probes)
        assert np.array_equal(sim.read_phase_flipped_across_shots(),phase),('phase',first,next_count,seed)
        assert not sim.read_across_shots([km.q(j) for j in range(circuit.num_qubits) if km.q(j) not in set(restore)]).any()
    assert circuit.operation_statistics().num_toffoli_like==census['T']
    one,two=io.BytesIO(),io.BytesIO();circuit.to_file(one,format='kmb');build(first,next_count)[0].to_file(two,format='kmb')
    assert one.getvalue()==two.getvalue()
    path=HERE/(Path(__file__).stem+'_f'+str(int(first))+'_k'+str(next_count)+'.kmb')
    with path.open('xb') as f:f.write(one.getvalue())
    return dict(census,cases=cases,HMR_seeds=2,profiles={str(j):profiles.count(j) for j in range(4)},
                all865_values_phase_masks_helpers=True,dirty_classical_reuse=True,byte_reproduced=True,
                native_path=str(path.relative_to(ROOT)),native_sha256=Packet.sha(path))


def main():
    assert Packet.sha(Early.__file__)==EARLY_SHA
    destination=Path(__file__).with_suffix('.json');assert not destination.exists()
    start=time.monotonic();counts=[build(f,k,True) for f in (True,False) for k in(0,2)]
    print(json.dumps(dict(stage='actual_late_packet_census',counts=counts)),flush=True)
    tests=[native(f,k) for f,k in((True,2),(False,2),(False,0))]
    proof=algebra()
    result=dict(notice=NOTICE,status='PASS_ACTUAL_LATE_CONTROLLER_RECIPROCAL_PACKETS_AND_ALL15_SOURCE_ALGEBRA',
                source_sha256=Packet.sha(__file__),counts=counts,natives=tests,algebra=proof,
                inherited_late_flag_creation_and_return=True,first3_endpoints_padding_output_unchanged=True,
                actual_local_complete_packet_delta_T=-724,inferred_raw_whole_static_T=369781-724,
                inferred_finished_whole_static_T=369429-724,full_native=False,full_census=False,
                qualified_mean_saving_claim=False,all_input_failure_probability_qualification_owed=True,
                bindings={str(Path(m.__file__).resolve().relative_to(ROOT)):Packet.sha(m.__file__)
                          for m in(Early,Packet,Controller,Key,Algebra)},seconds=time.monotonic()-start)
    with destination.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='algebra'},indent=2),flush=True)


if __name__=='__main__':main()
