# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Version2 hybrid key with fused final seed, aligned padding and18-helper local fold.

The full decoder, mask preparation, converter, finish, and scan are external.
Run allocation/static census: /usr/bin/python3.13 -B research/algorithm/hybrid_key.py
"""
from functools import cache
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'research/common/dqi_source/src/controller_work'
sys.path.insert(0,str(SOURCE/'after_v3/integration_v7'))
import v7_pipeline as Binding
Binding.configure()
sys.path[:0]=[str(ROOT/'research/space'),str(ROOT/'research/lead'),str(Path(__file__).parent)]
import two_unit_axis_patch_hmr as Axis
import covariant_jet_query as Query
import two_endpoint_local_fused_aligned18 as Local
import two_endpoint_reference as Ref
import scalar_seed as Scalar
import fused_crt_synthesis as Synthesis
from tower_inverse import apply_inplace_linear,rows_from_columns
from quantum_reciprocal import xor_linear
from field_tensor import invert_binary_columns,invert_field_matrix
km=Local.km;F=Ref.F

def flatten(words):return km.array([q for word in words for q in word])

@cache
def geometry():
    field_rows=Ref.geometry_matrix();inverse_field_rows=invert_field_matrix(field_rows,F)
    columns=[]
    for j in range(70):
        for bit in range(12):
            columns.append(sum(F.mul(field_rows[i][j],1<<bit)<<(12*i) for i in range(70)))
    return dict(U=tuple(Ref.U),field_rows=tuple(tuple(row) for row in field_rows),
       inverse_field_rows=tuple(tuple(row) for row in inverse_field_rows),
       binary_rows=tuple(rows_from_columns(columns)),inverse_rows=tuple(invert_binary_columns(columns)),
       finite_irreducible_indices=tuple(range(33)),finite_zero_node=0,infinity_node=True,
       fresh_padding_q=(Ref.q_constant(33),1,1))

def emit_geometry(builder,syndromes,reverse=False):
    spec=geometry();apply_inplace_linear(builder,flatten(syndromes),spec['inverse_rows' if reverse else 'binary_rows'])

def raw_connection(builder,words,endpoint):
    h=Ref.connection_start(endpoint)
    Query.add_fixed(builder,words[0],words[1],h)

def endpoint_queries(builder,heads,triple,endpoint,reverse=False):
    h=Ref.connection_start(endpoint);schedule=[]
    for j in range(33):
        q=Ref.q_constant(j) if endpoint==0 else 1
        schedule.append((j,q,h));h^=F.invert(q)
    assert h==0
    for j,q,h in reversed(schedule) if reverse else schedule:
        a,b=heads[j][:12],heads[j][12:]
        if endpoint:a,b=b,a
        Query.emit(builder,*triple,a,b,0,q,h,reverse)

def emit_prefix(builder,syndromes,*,stage=lambda _:None):
    assert len(syndromes)==70 and all(len(word)==12 for word in syndromes)
    emit_geometry(builder,syndromes)
    heads=[km.array([*syndromes[2*i],*syndromes[2*i+1]]) for i in range(35)]
    carry=builder.alloc_qubits(24);builder.x(carry[0])
    extraction=Binding.First3.emit_prefix(builder,heads,carry,j_min=17,stop_index=33,stage=stage)
    extraction.tail.release_spare()
    axis=Axis.prefix(builder,carry[:12],carry[12:]);stage('hybrid_axis_prefix')
    rawpairs=[list(syndromes[66:68]),list(syndromes[68:70])]
    carriers=[carry[:12],carry[12:]];inputs=[];triples=[]
    for endpoint,(raw,scale) in enumerate(zip(rawpairs,carriers)):
        raw_connection(builder,raw,endpoint);Query.square(builder,raw[1],True)
        inputs.append(Scalar.emit_prefix(builder,scale,flatten(raw)))
        triple=(raw[0],scale,raw[1]);endpoint_queries(builder,heads,triple,endpoint)
        Query.square(builder,raw[1]);triples.append(triple)
        stage(f'hybrid_endpoint_query_prefix_{endpoint}')
    old_tail=km.array([extraction.tail.current]);extraction.tail.current=None
    local=Local.prefix(builder,triples[0],triples[1],old_tail);stage('hybrid_local_prefix')
    N,D=local['numerator'],local['denominator'];synthesis=[]
    for i in reversed(range(33)):
        P=[heads[i][:12],heads[i][12:]]
        rec=Synthesis.emit_prefix(builder,N,D,P,i,guarded=False)
        synthesis.append((N,D,P,rec));N,D=D,N+P
        stage(dict(stage='hybrid_outer_synthesis_prefix',node=i,degree=len(D)-1))
    assert len(N)==35 and len(D)==36
    return dict(builder_id=id(builder),syndromes=syndromes,heads=heads,carry=carry,
       extraction=extraction,axis=axis,parked_carry=local['parked_carry'],rawpairs=rawpairs,
       carriers=carriers,input_scales=inputs,triples=triples,local=local,synthesis=synthesis,
       N=N,D=D,closed=False)

def emit_closing(builder,record,*,stage=lambda _:None):
    assert record['builder_id']==id(builder) and not record['closed']
    for N,D,P,rec in reversed(record['synthesis']):
        Synthesis.emit_closing(builder,N,D,P,rec)
        stage(dict(stage='hybrid_outer_synthesis_return',node=rec.node_index))
    old_tail=Local.closing(builder,record['local']);stage('hybrid_local_return')
    for endpoint in reversed(range(2)):
        raw=record['rawpairs'][endpoint];scale=record['carriers'][endpoint]
        Query.square(builder,raw[1],True)
        endpoint_queries(builder,record['heads'],record['triples'][endpoint],endpoint,True)
        Scalar.emit_closing(builder,scale,flatten(raw),record['input_scales'][endpoint])
        Query.square(builder,raw[1]);raw_connection(builder,raw,endpoint)
        stage(f'hybrid_endpoint_query_return_{endpoint}')
    carry=record['carry'];Axis.closing(builder,carry[:12],carry[12:],record['axis'])
    extraction=record['extraction'];extraction.tail.current=old_tail[0]
    extraction.tail.resume_return()
    Binding.First3.emit_closing(builder,record['heads'],carry,extraction,stage=stage)
    builder.x(carry[0]);builder.free(carry)
    emit_geometry(builder,record['syndromes'],True);record['closed']=True

def main():
    from endpoint_allocation_counter import CountingBuilder
    b=CountingBuilder(1024)
    words=[b.create_quantum_register(12,f'S{i}') for i in range(70)]
    record=emit_prefix(b,words,stage=b.stage);b.stage('hybrid_polynomial_middle')
    emit_closing(b,record,stage=b.stage)
    assert b.num_allocated_qubits==840
    report=b.report();report.update(copyright=Path(__file__).read_text().splitlines()[0][2:],
       status='ALLOCATION_STATIC_CENSUS_ONLY_NOT_NATIVE_WHOLE_KEY',
       native_component_receipts=['two_endpoint_local.json','../lead/covariant_jet_query.json',
       '../space/two_unit_axis_patch_hmr.json'],
       limitations=['No native full-key value/phase test or whole decoder claim.',
       'Static count is not official mean Toffolis.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('status','T','Q','live_Q')},indent=2))

if __name__=='__main__':main()
