# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Fifteen repeated pairs with one rolling flag and fresh terminal factors."""
from pathlib import Path
from functools import cache
from contextlib import contextmanager
from types import SimpleNamespace
import json,sys,time
import reopen_partial_repeated_key as P
import reopen_late_pair_reference as Algebra
import reopen_late_pair_controller_batched as Controller
import reopen_late_pair_padding as Padding
from field_tensor import invert_field_matrix,invert_binary_columns
from tower_inverse import rows_from_columns

SPEC=Algebra.specification(15)
km,F=P.km,P.F
flatten=P.flatten
Ref=SimpleNamespace(U=SPEC['U'],F=F,ALG=Algebra.A,A=Algebra.A,K=Algebra.K,syndromes=Algebra.K.syndromes)
Synthesis=P.Base.Synthesis

@cache
def geometry():
    with Algebra.setup(SPEC):matrix=Algebra.R.geometry_matrix()
    inverse=invert_field_matrix(matrix,F)
    columns=[sum(F.mul(matrix[i][j],1<<bit)<<(12*i) for i in range(70)) for j in range(70) for bit in range(12)]
    return dict(U=tuple(SPEC['U']),field_rows=tuple(map(tuple,matrix)),inverse_field_rows=tuple(map(tuple,inverse)),
        binary_rows=tuple(rows_from_columns(columns)),inverse_rows=tuple(invert_binary_columns(columns)),
        finite_irreducible_indices=tuple(SPEC['slots']),finite_zero_node=0,infinity_node=True,
        fresh_padding_q=(Algebra.K.q_constant(SPEC['pad_node']),1,1))

class Rolling:
    def __init__(self,b):self.b=b;self.current=b.alloc_qubits(1)[0];self.released=False;self.returning=False
    def release_spare(self):assert not self.released;self.released=True
    def resume_return(self):assert self.released and self.current is not None;self.returning=True
    def close(self):assert self.returning;self.b.free(km.array([self.current]));self.current=None

def extraction_prefix(b,words,carry,stage):
    tail=Rolling(b);special=P.first3_prefix(b,words,carry,tail,stage);groups=[]
    for group,node in enumerate(range(3,18)):
        slot=3+2*group;current,Z=words[slot:slot+2]
        h=P.initial_connection(slot,node);P.connect_pair(b,current,Z,h)
        inputs=P.Seam.input_prefix(b,carry,[current,Z]) if slot>3 else []
        query_h=[]
        for old in range(slot):
            query_h.append(h);P.pair_query(b,words[old],current,carry,Z,SPEC['slots'][old],node,h)
            h^=F.invert(Algebra.K.q_constant(SPEC['slots'][old])^Algebra.K.q_constant(node))
        assert h==0
        if slot>=17:
            local=Controller.prefix(b,current,carry,Z,km.array([tail.current]),first=slot==17)
            tail.current=local['flag'][0]
        else:
            division=P.Seam.S.divide_pair_prefix(b,current,carry,Z);b.cx(carry[12:],Z[:12])
            inverse=P.Seam.Div.A.inverse_deferred(b,Z)
            local=dict(division=division,inverse=inverse)
        b.swap(current,carry);P.node_view(b,current,node);P.node_view(b,Z,node)
        groups.append(dict(slot=slot,node=node,inputs=inputs,local=local,query_h=query_h))
        stage(dict(stage='full_repeated_extraction_prefix',slot=slot+1,late=slot>=17))
    return SimpleNamespace(tail=tail,groups=groups,special=special,closed=False)

def extraction_closing(b,words,carry,record,stage):
    for index in reversed(range(15)):
        g=record.groups[index];slot,node=g['slot'],g['node'];current,Z=words[slot:slot+2]
        nxt=record.groups[index+1] if index<14 else None
        next_words=words[nxt['slot']:nxt['slot']+2] if nxt else [];next_inputs=nxt['inputs'] if nxt else []
        P.node_view(b,current,node);P.node_view(b,Z,node);b.swap(current,carry)
        if slot>=17:
            g['local']['flag']=km.array([record.tail.current])
            previous=Controller.closing(b,current,carry,Z,g['local'],next_words,next_inputs,retain_child=slot==31)
            record.tail.current=previous[0]
        else:
            P.Seam.Div.A.inverse_closed(b,Z);P.Seam.Div.A.repay_source_masks(b,Z,g['local']['inverse'])
            b.cx(carry[12:],Z[:12]);P.Seam.closing(b,current,carry,Z,g['local']['division'],next_words,next_inputs)
        if nxt:P.connect_pair(b,*next_words,P.initial_connection(nxt['slot'],nxt['node']))
        for old in reversed(range(slot)):
            P.pair_query(b,words[old],current,carry,Z,SPEC['slots'][old],node,g['query_h'][old],True)
        if slot==3:P.connect_pair(b,current,Z,P.initial_connection(slot,node))
        stage(dict(stage='full_repeated_extraction_return',slot=slot))
    record.tail.close();P.first3_closing(b,words,carry,record.special,stage);record.closed=True

def synthesis_prefix(b,N,D,H,node,guarded=False):
    slot=34-len(N)
    assert node==SPEC['slots'][slot]
    if slot>=18 and slot%2==0:return Padding.prefix(b,N,D,H,slot,SPEC)
    return Synthesis.emit_prefix(b,N,D,H,node,guarded=guarded)

def synthesis_closing(b,N,D,H,record):
    slot=34-len(N)
    if slot>=18 and slot%2==0:return Padding.closing(b,N,D,H,slot,SPEC,record)
    return Synthesis.emit_closing(b,N,D,H,record)

@contextmanager
def binding():
    old=(P.SLOTS,P.geometry,P.extraction_prefix,P.extraction_closing,P.Base.Synthesis)
    with Algebra.setup(SPEC):
        P.SLOTS=SPEC['slots'];P.geometry=geometry
        P.extraction_prefix=extraction_prefix;P.extraction_closing=extraction_closing
        P.Base.Synthesis=SimpleNamespace(emit_prefix=synthesis_prefix,emit_closing=synthesis_closing)
        try:yield
        finally:P.SLOTS,P.geometry,P.extraction_prefix,P.extraction_closing,P.Base.Synthesis=old

def emit_prefix(b,syndromes,*,stage=lambda _:None):
    with binding():return P.emit_prefix(b,syndromes,stage=stage)

def emit_closing(b,record,*,stage=lambda _:None):
    with binding():return P.emit_closing(b,record,stage=stage)

def main():
    from endpoint_allocation_counter import CountingBuilder
    started=time.monotonic();b=CountingBuilder(890)
    words=[b.create_quantum_register(12,'S'+str(j)) for j in range(70)]
    rec=emit_prefix(b,words,stage=b.stage);b.stage('full_repeated_polynomial_middle');emit_closing(b,rec,stage=b.stage)
    assert b.num_allocated_qubits==840
    report=b.report();report.update(notice=Path(__file__).read_text().splitlines()[0][2:],
        status='ACTUAL_FIFTEEN_PAIR_KEY_CENSUS_ONLY',old_key_T=214271,static_saving_T=214271-b.T,
        modeled_key_T=203814,seconds=time.monotonic()-started,
        limitations=['Native fullkey and complete oracle remain separate.','No D/H inverse-scan reduction is taken.'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('stages','peak_events','gate_counts')},indent=2))

if __name__=='__main__':main()
