# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""P4P shares the surviving inverse coordinates when repaying the ordinary Key and inner-Finish HMR phase."""
import ast
from collections import Counter
from contextlib import contextmanager
from functools import cache
import hashlib
import inspect
from pathlib import Path
from textwrap import dedent,indent
from types import FunctionType

import kickmix as km

P4B_SHA='caf437822aeeedd32674048bb52ffae05139eba581bed057942c71bf49b14c4a'
D42_SHA='07b8fb3896912efc8f106b3879ca4163864533a206b2bcb0e29258a92323a124'
REPLACED_FUNCTIONS=('designp4b_coupled_norm_inverse.make_coupled_closing',)
NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'
_PHASE_STEPS=((0, (1, 2, 3, 4, 5), ((0, 0), (3, 3), (6, 6), (7, 7), (9, 9), (10, 10), (0, 3), (0, 4), (0, 6), (0, 7), (1, 2), (1, 3), (1, 4), (1, 5), (1, 9), (1, 10), (2, 3), (2, 5), (2, 6), (2, 8), (3, 6), (4, 5))), (1, (2, 3, 4, 5), ((1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (8, 8), (0, 1), (0, 2), (0, 6), (1, 2), (1, 5), (1, 8), (1, 9), (2, 3), (2, 4), (2, 5), (2, 8), (2, 9), (3, 4), (3, 5), (3, 7), (3, 9))), (2, (3, 4, 5), ((1, 1), (5, 5), (6, 6), (0, 2), (0, 3), (0, 5), (0, 7), (0, 8), (1, 2), (1, 6), (2, 3), (2, 6), (2, 7), (3, 4), (3, 5), (3, 7), (3, 8), (4, 6), (4, 7))))
_SURVIVORS=(3, 4, 5)
def _sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

@cache
def certificate():
    from tower_inverse import quadratic_basis
    f=km.GF2Field(6)
    assert f.modulus==67
    basis=quadratic_basis(6)['to_tower']
    assert tuple(basis)==(17,8,54,32,58,28)
    for x in range(64):
        y=f.invert(x) if x else 0
        u=sum(((m&y).bit_count()&1)<<i for i,m in enumerate(basis))
        remaining=set(range(6))
        for target,live,terms in _PHASE_STEPS:
            assert target in remaining and set(live)==remaining-{target}
            values=[(x>>i)&1 for i in range(6)]+[(u>>i)&1 for i in live]
            q=0
            for i,j in terms:
                assert 0<=i<=j<len(values)
                q^=values[i]&values[j]
            assert q==((u>>target)&1)
            remaining.remove(target)
        assert tuple(sorted(remaining))==_SURVIVORS
    assert len(_PHASE_STEPS)==len(_SURVIVORS)==3
    return True

def repay_graph(builder,source,inverse,masks):
    assert certificate() and len(source)==len(inverse)==len(masks)==6
    assert not set(source)&set(inverse)
    for target,live,terms in _PHASE_STEPS:
        builder.hmr(inverse[target],masks[target])
        features=[*source,*(inverse[j] for j in live)]
        builder.push_condition(masks[target])
        for i,j in terms:
            if i==j:builder.z(features[i])
            else:builder.cz(features[i],features[j])
        builder.pop_condition()
        builder.bit_store(masks[target],False)
    for j in _SURVIVORS:
        builder.hmr(inverse[j],masks[j])
    builder.free(inverse)

def private_closing(original,callback):
    assert original.__module__=='subfield64_norm_upgrade' and original.__name__=='emit_closing_subfield64'
    assert _sha(inspect.getsourcefile(original))==D42_SHA
    source=dedent(inspect.getsource(original))
    old="""    builder.hmr(nu, mask_mu)
    builder.free(nu)

    nu = init_norm(builder, norm[:6], norm[6:], info12['delta'])
    phase_inverse_six(builder, nu, mask_mu)"""
    replacement="""    inverse_for_erasure = nu
    nu = init_norm(builder, norm[:6], norm[6:], info12['delta'])
    p4p_repay_graph(builder, nu, inverse_for_erasure, mask_mu)
    phase_inverse_six(builder, nu, mask_mu)"""
    assert source.count(old)==1
    changed=source.replace(old,replacement)
    assertions=lambda s:Counter(ast.dump(x) for x in ast.walk(ast.parse(s)) if isinstance(x,ast.Assert))
    assert assertions(source)==assertions(changed)
    names=original.__code__.co_freevars
    namespace=dict(original.__globals__,p4p_repay_graph=callback)
    scaffold='def p4p_factory('+','.join(names)+'):\n'+indent(changed,'    ')+'\n    return emit_closing_subfield64\n'
    exec(compile(scaffold,__file__,'exec'),namespace)
    result=namespace['p4p_factory'](*(c.cell_contents for c in original.__closure__))
    assert result.__code__.co_freevars==names and inspect.signature(result)==inspect.signature(original)
    return result

def make_factory(p4b,record):
    original_factory=p4b.make_coupled_closing
    assert original_factory.__globals__['_clone_closure'] is p4b._clone_closure
    def factory(original,events=None,scope='component'):
        original_clone=p4b._clone_closure
        def callback(builder,source,inverse,masks):
            n=builder.num_allocated_qubits
            assert n<=890
            repay_graph(builder,source,inverse,masks)
            assert builder.num_allocated_qubits==n-6
            record['counts'][scope]=record['counts'].get(scope,0)+1
            record['peak_at_graph']=max(record['peak_at_graph'],n)
        changed=private_closing(original,callback)
        def clone(source,replacements):
            assert source is original and set(replacements)=={'init_norm','Nested'}
            return original_clone(changed,replacements)
        namespace=dict(original_factory.__globals__,_clone_closure=clone)
        scoped=FunctionType(original_factory.__code__,namespace,original_factory.__name__,original_factory.__defaults__,original_factory.__closure__)
        scoped.__kwdefaults__=original_factory.__kwdefaults__
        return scoped(original,events,scope)
    return factory

@contextmanager
def install(p4b,expected_source_sha256,*,expected_key=25,expected_finish=16):
    assert _sha(__file__)==expected_source_sha256 and _sha(p4b.__file__)==P4B_SHA and certificate()
    original=p4b.make_coupled_closing
    assert inspect.getsourcefile(original)==p4b.__file__
    record=dict(counts={},peak_at_graph=0,status='RUNNING_P4P_INVERSE_GRAPH_ERASURE')
    active=make_factory(p4b,record)
    p4b.make_coupled_closing=active
    try:
        yield record
        assert record['counts'].get('key',0)==expected_key and record['counts'].get('finish',0)==expected_finish
        assert set(record['counts'])<=set(('key','finish'))
        record['status']='PASS_P4P_GRAPH_ERASURE_AT_ACTUAL_KEY_AND_INNER_FINISH_CLOSINGS'
    finally:
        assert p4b.make_coupled_closing is active
        p4b.make_coupled_closing=original

