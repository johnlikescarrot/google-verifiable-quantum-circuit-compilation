# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own mixed Hermite extractor and complete polynomial-key integration.

Three incumbent special singletons, seven early repeated-place pairs,
sixteen ordinary singletons, then the two endpoint heads. Early zero
pivots are deliberate domain failures under the inherited cutoff policy.
"""
from functools import cache
from pathlib import Path
from types import SimpleNamespace
import json,sys,time
import hybrid_key_fused_aligned18 as Base
import reopen_partial_repeated_reference as Ref
sys.path.insert(0,str(Base.ROOT/'research/arithmetic'))
import reopen_repeated_seam_shared as Seam
import reopen_orbit186 as Orbit
from field_tensor import accumulate_product,invert_field_matrix,invert_binary_columns
from tower_inverse import apply_inplace_linear,rows_from_columns

km,F=Base.km,Ref.F
First=Base.Binding.First3
A,Div=First.A,First.Arithmetic
flatten=Base.flatten
SLOTS=Ref.SLOTS

@cache
def geometry():
    matrix=Ref.geometry_matrix();inverse=invert_field_matrix(matrix,F)
    columns=[sum(F.mul(matrix[i][j],1<<bit)<<(12*i) for i in range(70))
             for j in range(70) for bit in range(12)]
    return dict(U=tuple(Ref.U),field_rows=tuple(map(tuple,matrix)),
        inverse_field_rows=tuple(map(tuple,inverse)),binary_rows=tuple(rows_from_columns(columns)),
        inverse_rows=tuple(invert_binary_columns(columns)),finite_irreducible_indices=tuple(SLOTS),
        finite_zero_node=0,infinity_node=True,fresh_padding_q=tuple(Ref.QPAD))

def emit_geometry(b,words,reverse=False):
    apply_inplace_linear(b,flatten(words),geometry()['inverse_rows' if reverse else 'binary_rows'])

def node_view(b,word,node):First.node_view(b,word,node)
def scale(b,word,q):First.public_scale(b,word,q)

@cache
def tensor(h):
    if h==0:
        return tuple(map(tuple,json.loads((Base.ROOT/'research/arithmetic/reopen_elliptic173.json').read_text())['terms']))
    q=F.invert(h);choices={}
    for filename in ('reopen_orbit186.json','reopen_orbit186_singles.json'):
        choices.update(json.loads((Base.ROOT/'research/arithmetic'/filename).read_text())['choices'])
    return tuple(map(tuple,Orbit.build(q,choices[str(q)])[0]))

def single_query(b,head,N,D,source,target,reverse=False):
    q=Ref.K.q_constant(source)^Ref.K.q_constant(target);assert q
    node_view(b,head,target)
    if reverse:
        scale(b,D,F.invert(q));b.swap(N,D);A.product(b,head,N,D)
    else:
        A.product(b,head,N,D);b.swap(N,D);scale(b,D,q)
    node_view(b,head,target)

def pair_query(b,head,N,D,Z,source,target,h,reverse=False):
    q=Ref.K.q_constant(source)^Ref.K.q_constant(target);assert q
    node_view(b,head,target)
    if reverse:
        scale(b,D,F.invert(q));b.swap(N,D);scale(b,Z,F.invert(q))
        accumulate_product(b,head,N,flatten([D,Z]),tensor(h))
    else:
        accumulate_product(b,head,N,flatten([D,Z]),tensor(h))
        scale(b,Z,q);b.swap(N,D);scale(b,D,q)
    node_view(b,head,target)

def initial_connection(slot,node):
    h=0
    for source in SLOTS[:slot]:h^=F.invert(Ref.K.q_constant(source)^Ref.K.q_constant(node))
    return h

def connect_pair(b,U,V,h):
    for source,target in zip((U[:12],U[12:]),(V[:12],V[12:])):
        Base.Query.add_fixed(b,source,target,h)

def first3_prefix(b,words,carry,tail,stage):
    b.x(carry[0])
    first=First.Phase.inverse_prefix_with_bank(b,words[0],carry);node_view(b,words[0],0)
    second_inner=First.Phase.inverse_prefix_with_bank(b,words[1],carry)
    First.Base._add_first_head_at_second_node(b,words)
    scale(b,words[1],F.invert(6))
    second_outer=First.Phase.inverse_prefix_with_bank(b,words[1],carry);node_view(b,words[1],1)
    third=First.Third.emit_prefix(b,words[:2],words[2],carry,tail.current)
    node_view(b,words[2],2);b.x(carry[0]);stage('repeated_first3_prefix')
    return first,second_inner,second_outer,third

def first3_closing(b,words,carry,record,stage):
    first,si,so,third=record;b.x(carry[0]);node_view(b,words[2],2)
    First.Third.emit_closing(b,words[:2],words[2],carry,third)
    node_view(b,words[1],1);First.Phase.inverse_return_with_bank(b,words[1],carry,so)
    scale(b,words[1],6);First.Base._add_first_head_at_second_node(b,words)
    First.Phase.inverse_return_with_bank(b,words[1],carry,si)
    node_view(b,words[0],0);First.Phase.inverse_return_with_bank(b,words[0],carry,first)
    b.x(carry[0]);stage('repeated_first3_return')

def extraction_prefix(b,words,carry,stage):
    tail=First.Tail.RollingTail(b,17,33)
    special=first3_prefix(b,words,carry,tail,stage)
    groups=[];slot=3
    for kind,node in Ref.GROUPS[3:]:
        count=2 if kind=='pair' else 1;current=words[slot];inputs=[]
        h=initial_connection(slot,node) if count==2 else None
        if count==2:connect_pair(b,current,words[slot+1],h)
        if slot>3:inputs=Seam.input_prefix(b,carry,words[slot:slot+count])
        query_h=[]
        for old in range(slot):
            if count==2:
                query_h.append(h);pair_query(b,words[old],current,carry,words[slot+1],SLOTS[old],node,h)
                h^=F.invert(Ref.K.q_constant(SLOTS[old])^Ref.K.q_constant(node))
            else:single_query(b,words[old],current,carry,SLOTS[old],node)
        if count==2:
            assert h==0
            division=Seam.S.divide_pair_prefix(b,current,carry,words[slot+1])
            b.cx(carry[12:],words[slot+1][:12])
            inverse=Seam.Div.A.inverse_deferred(b,words[slot+1])
            b.swap(current,carry)
            node_view(b,current,node);node_view(b,words[slot+1],node)
        else:
            token=tail.begin_slot(current,carry,slot)
            division=Div.divide_deferred(b,current,carry);inverse=None
            b.swap(current,carry);tail.finish_slot(current,token);node_view(b,current,node)
        groups.append(dict(slot=slot,node=node,count=count,inputs=inputs,division=division,
                           inverse=inverse,query_h=query_h))
        slot+=count;stage(dict(stage='repeated_extraction_prefix',slot=slot-1,kind=kind))
    assert slot==33
    return SimpleNamespace(tail=tail,groups=groups,special=special,closed=False)

def extraction_closing(b,words,carry,record,stage):
    for index in reversed(range(len(record.groups))):
        g=record.groups[index];slot,node,count=g['slot'],g['node'],g['count'];current=words[slot]
        nxt=record.groups[index+1] if index+1<len(record.groups) else None
        next_words=words[nxt['slot']:nxt['slot']+nxt['count']] if nxt else []
        next_inputs=nxt['inputs'] if nxt else []
        node_view(b,current,node)
        if count==2:
            node_view(b,words[slot+1],node);b.swap(current,carry)
            Seam.Div.A.inverse_closed(b,words[slot+1])
            Seam.Div.A.repay_source_masks(b,words[slot+1],g['inverse'])
            b.cx(carry[12:],words[slot+1][:12])
            Seam.closing(b,current,carry,words[slot+1],g['division'],next_words,next_inputs)
        else:
            token=record.tail.begin_return(current,slot);b.swap(current,carry)
            assert len(next_words)<=1
            Div.restore_with_shared_norm(b,current,carry,g['division'],
                next_word=next_words[0] if nxt else None,next_input_record=next_inputs[0] if nxt else None)
            record.tail.finish_return(current,carry,token)
        # The previous group's return owns undoing each next input scale.
        # Only now is that next pair back in its raw common connection chart.
        if nxt and nxt['count']==2:
            connect_pair(b,next_words[0],next_words[1],initial_connection(nxt['slot'],nxt['node']))
        for old in reversed(range(slot)):
            if count==2:pair_query(b,words[old],current,carry,words[slot+1],SLOTS[old],node,g['query_h'][old],True)
            else:single_query(b,words[old],current,carry,SLOTS[old],node,True)
        if count==2 and slot==3:connect_pair(b,current,words[slot+1],initial_connection(slot,node))
        stage(dict(stage='repeated_extraction_return',slot=slot))
    record.tail.close();first3_closing(b,words,carry,record.special,stage);record.closed=True

def connection_start(endpoint):
    h=0
    for node in SLOTS:h^=F.invert(Ref.K.q_constant(node)) if endpoint==0 else 1
    return h

def endpoint_queries(b,heads,triple,endpoint,reverse=False):
    h=connection_start(endpoint);schedule=[]
    for i,node in enumerate(SLOTS):
        q=Ref.K.q_constant(node) if endpoint==0 else 1
        schedule.append((i,q,h));h^=F.invert(q)
    assert h==0
    for i,q,h in reversed(schedule) if reverse else schedule:
        a,c=heads[i][:12],heads[i][12:]
        if endpoint:a,c=c,a
        Base.Query.emit(b,*triple,a,c,0,q,h,reverse)

def local_call(function,*args):
    pad=Base.Local.Fold.A;old=pad.PAD_CONSTANT,pad.PAD_LINEAR
    pad.PAD_CONSTANT=pad.PAD_LINEAR=F.invert(Ref.QPAD[0])
    try:return function(*args)
    finally:pad.PAD_CONSTANT,pad.PAD_LINEAR=old

def emit_prefix(b,syndromes,*,stage=lambda _:None):
    emit_geometry(b,syndromes)
    heads=[flatten(syndromes[2*i:2*i+2]) for i in range(35)]
    carry=b.alloc_qubits(24);b.x(carry[0])
    extraction=extraction_prefix(b,heads,carry,stage);extraction.tail.release_spare()
    axis=Base.Axis.prefix(b,carry[:12],carry[12:]);stage('repeated_axis_prefix')
    rawpairs=[list(syndromes[66:68]),list(syndromes[68:70])]
    carriers=[carry[:12],carry[12:]];inputs=[];triples=[]
    for endpoint,(raw,scale_word) in enumerate(zip(rawpairs,carriers)):
        Base.Query.add_fixed(b,raw[0],raw[1],connection_start(endpoint));Base.Query.square(b,raw[1],True)
        inputs.append(Base.Scalar.emit_prefix(b,scale_word,flatten(raw)))
        triple=(raw[0],scale_word,raw[1]);endpoint_queries(b,heads,triple,endpoint)
        Base.Query.square(b,raw[1]);triples.append(triple)
    old_tail=km.array([extraction.tail.current]);extraction.tail.current=None
    local=local_call(Base.Local.prefix,b,triples[0],triples[1],old_tail);stage('repeated_local_prefix')
    N,D=local['numerator'],local['denominator'];synthesis=[]
    for i in reversed(range(33)):
        P=[heads[i][:12],heads[i][12:]]
        rec=Base.Synthesis.emit_prefix(b,N,D,P,SLOTS[i],guarded=False)
        synthesis.append((N,D,P,rec));N,D=D,N+P
        stage(dict(stage='repeated_outer_synthesis_prefix',node=i,degree=len(D)-1))
    assert len(N)==35 and len(D)==36
    return dict(builder_id=id(b),syndromes=syndromes,heads=heads,carry=carry,extraction=extraction,
        axis=axis,parked_carry=local['parked_carry'],rawpairs=rawpairs,carriers=carriers,
        input_scales=inputs,triples=triples,local=local,synthesis=synthesis,N=N,D=D,closed=False)

def emit_closing(b,record,*,stage=lambda _:None):
    assert record['builder_id']==id(b) and not record['closed']
    for N,D,P,rec in reversed(record['synthesis']):Base.Synthesis.emit_closing(b,N,D,P,rec)
    old_tail=local_call(Base.Local.closing,b,record['local']);stage('repeated_local_return')
    for endpoint in reversed(range(2)):
        raw=record['rawpairs'][endpoint];scale_word=record['carriers'][endpoint]
        Base.Query.square(b,raw[1],True)
        endpoint_queries(b,record['heads'],record['triples'][endpoint],endpoint,True)
        Base.Scalar.emit_closing(b,scale_word,flatten(raw),record['input_scales'][endpoint])
        Base.Query.square(b,raw[1]);Base.Query.add_fixed(b,raw[0],raw[1],connection_start(endpoint))
    carry=record['carry'];Base.Axis.closing(b,carry[:12],carry[12:],record['axis'])
    ex=record['extraction'];ex.tail.current=old_tail[0];ex.tail.resume_return()
    extraction_closing(b,record['heads'],carry,ex,stage)
    b.x(carry[0]);b.free(carry);emit_geometry(b,record['syndromes'],True);record['closed']=True

def main():
    from endpoint_allocation_counter import CountingBuilder
    out=[]
    for module in (Base,sys.modules[__name__]):
        b=CountingBuilder(900);words=[b.create_quantum_register(12,'S'+str(i)) for i in range(70)]
        rec=module.emit_prefix(b,words,stage=b.stage);b.stage('key_polynomial_middle')
        module.emit_closing(b,rec,stage=b.stage);assert b.num_allocated_qubits==840
        receipt=b.report();receipt['module']=module.__name__;out.append(receipt)
        print(json.dumps(dict(module=module.__name__,T=b.T,Q=b.Q)),flush=True)
    report=dict(notice=Path(__file__).read_text().splitlines()[0][2:],status='ACTUAL_EMITTER_CENSUS_ONLY',
        baseline=out[0],candidate=out[1],saving_T=out[0]['T']-out[1]['T'],
        limitations=['Native whole-key value/phase validation remains separate.','Rare finite zero pivots remain deliberate failures.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
