# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Erase three endpoint reciprocal coordinates with exact Clifford phases on the surviving graph."""
from contextlib import contextmanager
from functools import cache,wraps
import hashlib
from pathlib import Path
from types import FunctionType

PINS={'reopen_partial_repeated_key':'48b7be0b2f1f88df3231f633bd5576ef06875504cd35bc90504ceec9367773fa',
      'scalar_seed':'1200444cc7aa39a7ee72bf17578b4cba6a199e70a1f99bff87894c43f82cb4e0',
      'projective_carry':'6e4f714443c18133d82e06b5a33161caa46c9303f5a665b0ad815f306a3ada7a',
      'designp4g_scalar_return_width':'81e72581679d1ba81a7f928e275e6ccc2f18df8ec636046833c9581d2ea0f4dd'}
REPLACED_FUNCTIONS=('reopen_partial_repeated_key.emit_closing (private endpoint scalar alias)',
                    'scalar_seed.emit_closing (private reciprocal eraser)')
STEPS=((1, (0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), ((2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (9, 9), (13, 13), (14, 14), (16, 16), (17, 17), (19, 19), (20, 20), (22, 22), (0, 3), (0, 7), (0, 8), (0, 10), (0, 14), (0, 17), (0, 18), (0, 19), (0, 22), (1, 3), (1, 7), (1, 11), (1, 15), (1, 16), (1, 17), (1, 19), (1, 20), (1, 21), (1, 22), (2, 3), (2, 9), (2, 10), (2, 11), (2, 12), (2, 18), (2, 19), (2, 20), (2, 21), (3, 4), (3, 5), (3, 6), (3, 8), (3, 9), (3, 14), (3, 16), (3, 18), (4, 6), (4, 7), (4, 9), (4, 12), (4, 13), (4, 15), (4, 20), (5, 6), (5, 7), (5, 10), (5, 13), (5, 14), (5, 15), (5, 17), (5, 20), (6, 11), (6, 14), (6, 15), (6, 18), (6, 21), (6, 22), (7, 9), (7, 15), (7, 16), (7, 17), (7, 22), (8, 9), (8, 10), (8, 11), (8, 12), (8, 15), (8, 17), (8, 18), (8, 19), (8, 20), (8, 21), (8, 22), (10, 11))), (5, (0, 2, 3, 4, 6, 7, 8, 9, 10, 11), ((1, 1), (2, 2), (3, 3), (6, 6), (8, 8), (9, 9), (12, 12), (16, 16), (18, 18), (19, 19), (21, 21), (0, 6), (0, 8), (0, 9), (0, 10), (0, 11), (0, 12), (0, 14), (0, 15), (0, 17), (1, 3), (1, 5), (1, 8), (1, 11), (1, 15), (1, 17), (2, 3), (2, 5), (2, 6), (2, 7), (2, 9), (2, 17), (2, 18), (2, 19), (3, 6), (3, 7), (3, 8), (3, 9), (3, 13), (3, 17), (3, 18), (3, 19), (3, 21), (4, 5), (4, 7), (4, 10), (4, 16), (4, 18), (5, 7), (5, 9), (5, 19), (6, 7), (6, 9), (6, 10), (6, 14), (7, 10), (7, 12), (7, 14), (8, 9), (8, 10), (8, 13), (8, 14), (8, 15), (8, 16), (8, 19), (8, 20), (8, 21), (9, 11), (9, 12), (9, 15), (9, 16), (9, 18), (10, 11), (10, 14))), (3, (0, 2, 4, 6, 7, 8, 9, 10, 11), ((0, 0), (1, 1), (3, 3), (5, 5), (6, 6), (7, 7), (10, 10), (16, 16), (0, 1), (0, 3), (0, 8), (0, 9), (0, 12), (0, 15), (0, 19), (0, 20), (1, 4), (1, 7), (1, 9), (1, 10), (1, 11), (1, 13), (1, 14), (1, 16), (1, 17), (1, 19), (1, 20), (2, 5), (2, 7), (2, 11), (2, 12), (2, 13), (2, 14), (2, 15), (2, 16), (2, 18), (2, 19), (3, 8), (3, 9), (3, 13), (3, 17), (3, 18), (3, 20), (4, 6), (4, 8), (4, 10), (4, 13), (4, 16), (4, 20), (5, 6), (5, 7), (5, 8), (5, 13), (5, 15), (5, 16), (5, 18), (6, 7), (6, 10), (6, 11), (6, 12), (6, 14), (6, 15), (6, 16), (6, 17), (7, 8), (7, 9), (7, 11), (7, 15), (7, 16), (7, 17), (7, 19), (8, 9), (8, 10), (8, 11), (8, 13), (8, 17), (8, 19), (9, 10), (9, 14), (9, 16), (9, 18), (10, 11), (10, 12), (10, 14), (10, 15), (10, 17))))
SURVIVORS=(0, 2, 4, 6, 7, 8, 9, 10, 11)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

@cache
def certificate():
    import kickmix as km
    from tower_inverse import quadratic_basis
    f=km.GF2Field(12);rows=quadratic_basis(12)['to_tower']
    assert f.modulus==4179 and tuple(rows)==(339,3100,1234,1142,2678,3776,2974,746,2404,3336,1584,2048)
    for x in range(4096):
        y=f.invert(x) if x else 0
        v=sum(((r&y).bit_count()%2)<<j for j,r in enumerate(rows))
        remaining=set(range(12))
        for erased,live,terms in STEPS:
            assert erased in remaining and set(live)==remaining-{erased}
            features=[(x>>j)&1 for j in range(12)]+[(v>>j)&1 for j in live]
            value=0
            for a,b in terms:
                assert 0<=a<=b<len(features)
                value^=features[a]&features[b]
            assert value==(v>>erased)&1
            remaining.remove(erased)
        assert tuple(sorted(remaining))==SURVIVORS
    assert len(SURVIVORS)==9
    return True

def graph_call(builder,scale,inverse,mask):
    assert certificate() and len(set(scale)|set(inverse))==24 and len(set(mask))==12
    for erased,live,terms in STEPS:
        builder.hmr(inverse[erased],mask[erased])
        features=[*scale,*(inverse[j] for j in live)]
        builder.push_condition(mask[erased])
        for a,b in terms:
            if a==b:builder.z(features[a])
            else:builder.cz(features[a],features[b])
        builder.pop_condition()
        builder.bit_store(mask[erased],False)
    for j in SURVIVORS:builder.hmr(inverse[j],mask[j])

def make_scalar(original,events):
    import projective_carry as src
    import scalar_seed as seed
    assert sha(src.__file__)==PINS[src.__name__] and sha(seed.__file__)==PINS[seed.__name__]
    assert original is seed.emit_closing and original.__globals__['erase_inverse_word'] is src.erase_inverse_word
    assert original.__closure__ is None
    def erase(builder,scale,inverse,defer=False):
        assert not defer and len(scale)==len(inverse)==12
        before=builder.num_allocated_qubits
        src.apply_inplace_linear(builder,inverse,src.quadratic_basis(12)['to_tower'])
        mask=builder.alloc_bits(12)
        graph_call(builder,scale,inverse,mask)
        builder.free(inverse)
        src.phase_inverse_twelve(builder,scale,mask)
        builder.free(mask)
        assert builder.num_allocated_qubits==before-12
        events['entry_live'].append(before);events['calls']+=1
    clone=FunctionType(original.__code__,dict(original.__globals__,erase_inverse_word=erase),original.__name__,original.__defaults__,original.__closure__)
    clone.original=original
    assert clone.__code__ is original.__code__ and all(clone.__globals__[k] is v for k,v in original.__globals__.items() if k!='erase_inverse_word')
    return clone

@contextmanager
def install(key,adapter,expected_source_sha256):
    partial=key.P;scalar=partial.Base.Scalar
    assert sha(__file__)==expected_source_sha256 and sha(partial.__file__)==PINS[partial.__name__]
    assert sha(adapter.__file__)==PINS['designp4g_scalar_return_width']
    saved=partial.emit_closing;before=scalar.emit_closing;prefix=scalar.emit_prefix
    assert saved.__module__==partial.__name__ and saved.__name__=='emit_closing'
    record=dict(calls=0,key_returns=0,entry_live=[],status='RUNNING_P4S_ENDPOINT_GRAPH')
    implementation=make_scalar(before,record)
    @wraps(saved)
    def closing(builder,keyrecord,*,stage=lambda _:None):
        # The runtime Full.binding installs current geometry and extraction owners before invoking this caller.
        assert partial.emit_closing is closing and scalar.emit_closing is before and scalar.emit_prefix is prefix
        clone=adapter.clone_key_closing(saved,implementation)
        assert all(clone.__globals__[k] is v for k,v in saved.__globals__.items() if k!='Base')
        count=record['calls'];result=clone(builder,keyrecord,stage=stage)
        assert keyrecord['closed'] and record['calls']-count==2
        record['key_returns']+=1
        return result
    partial.emit_closing=closing
    try:
        yield record
        assert record['key_returns']==1 and record['calls']==2
        record['status']='PASS_P4S_ENDPOINT_SCALAR_PHASE_GRAPH'
    finally:
        assert partial.emit_closing is closing and scalar.emit_closing is before and scalar.emit_prefix is prefix
        partial.emit_closing=saved

