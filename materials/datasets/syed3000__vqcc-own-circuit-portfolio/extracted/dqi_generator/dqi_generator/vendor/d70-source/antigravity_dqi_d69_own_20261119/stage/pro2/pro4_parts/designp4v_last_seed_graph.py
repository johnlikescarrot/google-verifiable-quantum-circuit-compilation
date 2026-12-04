# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Repay the endpoint last-seed reciprocal on its surviving coordinate graph in the original native caller."""
from contextlib import contextmanager
from pathlib import Path
import hashlib,sys

GRAPH_PIN='3ed2722e3193a7bb7a3a4785179ad18e6d32afdf23d8fd9e7053ee8bf8258b70'
LOCAL_PIN='44452fdfedfb16cd360ecdf11b7ab5a7dcef7d65964feb36043ce73119a6d40b'
LAST_PIN='1e8fb0c9002d9a8dba959da83915dbb14807ab5f583327f823943d21829d687a'
CARRY_PIN='6e4f714443c18133d82e06b5a33161caa46c9303f5a665b0ad815f306a3ada7a'
REPLACED_FUNCTIONS=('two_endpoint_local_fused_aligned18.extract_closing (scoped endpoint last seed eraser)',)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def graph_call(b,x,y,m,graph):
    assert graph.certificate() and len(set(x)|set(y))==24 and len(set(m))==12
    for measured,kept,terms in graph.STEPS:
        b.hmr(y[measured],m[measured])
        features=[*x,*(y[j] for j in kept)]
        b.push_condition(m[measured])
        for i,j in terms:
            if i==j:b.z(features[i])
            else:b.cz(features[i],features[j])
        b.pop_condition()
        b.bit_store(m[measured],False)
    for j in graph.SURVIVORS:b.hmr(y[j],m[j])

@contextmanager
def install(key,graph,expected_source_sha256):
    import last_seed_closing as last
    import projective_carry as carry
    wrapper=key.P.Base.Local
    assert sha(wrapper.__file__)=='382c8cb276334ada6f98d24588dfd1d4c19e570caa38b9728dc93e97c396d86f'
    local=wrapper.Base
    assert wrapper.closing.__globals__['Base'] is local
    assert sha(__file__)==expected_source_sha256 and sha(graph.__file__)==GRAPH_PIN
    assert sha(local.__file__)==LOCAL_PIN and sha(last.__file__)==LAST_PIN and sha(carry.__file__)==CARRY_PIN
    extract=local.extract_closing;original=last.erase_inverse_word
    assert extract.__module__==local.__name__ and extract.__name__=='extract_closing'
    assert original is carry.erase_inverse_word and last.closing.__globals__['erase_inverse_word'] is original
    assert graph.certificate()
    events=dict(calls=0,extractions=0,entry_live=[],status='RUNNING_P4V_LAST_SEED')
    def erase(b,source,inverse,defer=False):
        assert not defer and sys._getframe(1).f_code is last.closing.__code__
        n=b.num_allocated_qubits
        assert len(set(source)|set(inverse))==24
        carry.apply_inplace_linear(b,inverse,carry.quadratic_basis(12)['to_tower'])
        mask=b.alloc_bits(12)
        graph_call(b,source,inverse,mask,graph)
        b.free(inverse)
        carry.phase_inverse_twelve(b,source,mask)
        b.free(mask)
        assert b.num_allocated_qubits==n-12
        events['entry_live'].append(n);events['calls']+=1
    def scoped(b,first,second,record):
        assert last.erase_inverse_word is original and local.extract_closing is scoped
        before=events['calls'];last.erase_inverse_word=erase
        try:
            out=extract(b,first,second,record)
            assert events['calls']==before+1
            events['extractions']+=1
            return out
        finally:
            assert last.erase_inverse_word is erase
            last.erase_inverse_word=original
    local.extract_closing=scoped
    try:
        yield events
        assert events['calls']==events['extractions']==1
        events['status']='PASS_P4V_LAST_SEED_GRAPH'
    finally:
        assert local.extract_closing is scoped and last.erase_inverse_word is original
        local.extract_closing=extract
