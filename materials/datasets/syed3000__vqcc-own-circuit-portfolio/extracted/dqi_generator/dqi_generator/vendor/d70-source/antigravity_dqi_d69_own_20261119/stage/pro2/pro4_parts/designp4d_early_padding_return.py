# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact zero-helper controlled linear maps for the last padded Key return."""
from functools import cache

def apply(rows,x):
    return sum(((r&x).bit_count()&1)<<j for j,r in enumerate(rows))

def kernel_basis(rows,n):
    work=list(rows);pivots=[];where=0
    for col in range(n):
        pivot=next((j for j in range(where,len(work)) if work[j]>>col&1),None)
        if pivot is None:continue
        work[where],work[pivot]=work[pivot],work[where]
        for j in range(len(work)):
            if j!=where and work[j]>>col&1:work[j]^=work[where]
        pivots.append(col);where+=1
    out=[]
    for col in range(n):
        if col in pivots:continue
        x=1<<col
        for row,pivot in zip(work,pivots):
            if row>>col&1:x^=1<<pivot
        assert apply(rows,x)==0;out.append(x)
    return tuple(out)

@cache
def decompose(columns):
    n=len(columns);identity=tuple(1<<j for j in range(n))
    rows=tuple(sum(((c>>j)&1)<<i for i,c in enumerate(columns)) for j in range(n))
    assert not kernel_basis(rows,n),'map must be invertible'
    original=rows;factors=[]
    initial_fixed=kernel_basis(tuple(r^(1<<j) for j,r in enumerate(rows)),n)
    while rows!=identity:
        fixed=kernel_basis(tuple(r^(1<<j) for j,r in enumerate(rows)),n)
        x=next(1<<j for j in range(n) if apply(rows,1<<j)!=(1<<j))
        y=apply(rows,x);u=x^y
        v=next(v for v in range(1,1<<n)
               if (v&x).bit_count()%2 and (v&y).bit_count()%2
               and all((v&z).bit_count()%2==0 for z in fixed))
        assert (u&v).bit_count()%2==0
        vr=0
        for j,r in enumerate(rows):
            if v>>j&1:vr^=r
        new=tuple(r^(vr if u>>j&1 else 0) for j,r in enumerate(rows))
        next_fixed=kernel_basis(tuple(r^(1<<j) for j,r in enumerate(new)),n)
        assert len(next_fixed)==len(fixed)+1
        factors.append((u,v));rows=new
    assert len(factors)==n-len(initial_fixed)
    # Factors act in reverse order on the input column vector.
    schedule=tuple(reversed(factors))
    for j in range(n):
        x=1<<j
        for u,v in schedule:
            if (v&x).bit_count()%2:x^=u
        assert x==apply(original,1<<j)
    return schedule

def controlled_transvection(builder,flag,word,u,v):
    assert len(set(word))==len(word) and flag not in word
    assert u and v and (u&v).bit_count()%2==0
    p=(v&-v).bit_length()-1
    parity=[j for j in range(len(word)) if j!=p and v>>j&1]
    for j in parity:builder.cx(word[j],word[p])
    transformed_u=u&~(1<<p)
    assert transformed_u
    q=(transformed_u&-transformed_u).bit_length()-1
    fanout=[j for j in range(len(word)) if j!=q and transformed_u>>j&1]
    for j in fanout:builder.cx(word[q],word[j])
    builder.ccx(flag,word[p],word[q])
    for j in reversed(fanout):builder.cx(word[q],word[j])
    for j in reversed(parity):builder.cx(word[j],word[p])

def controlled_linear(builder,flag,word,columns):
    assert len(word)==len(columns)
    for u,v in decompose(tuple(columns)):
        controlled_transvection(builder,flag,word,u,v)


# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Private checked D56A/D62C clone: early r=2 scale with a kept zero AND.

This research factory changes two exact AST statements in its pinned source.
It leaves the mapped closing, every original assertion, the rank2 branches,
and D62C's disabled-builder fallback intact.
"""
import ast
from collections import Counter
import hashlib
import inspect
from pathlib import Path
import sys

from types import SimpleNamespace
Linear = SimpleNamespace(decompose=decompose, controlled_linear=controlled_linear)

PINS = {
    'closing_56a': (
        '958f7fd9995cdf659fc45b0d69e865b0ab86488a1b4f78b5388694959f64b4c4',
        'make_d56a_padded_closing'),
    'closing_d62c': (
        '0ad01b7d598a589c18a29363a3810eba9b90ebeb809f8a7b106ca2fd2f20d5f2',
        'make_d62c_padded_closing'),
}


def early_scale_kept_and(b, flag, word, fdata, old_product_mask,
                        prefix_mask, n3, xor_linear):
    """Perform the r=2 correction and repay its flag at the same norm value."""
    assert fdata[0] == 'r2_hmr' and len(word) == 12 and len(n3) == 3
    assert len(flag) == 1 and len(prefix_mask) == 1
    _, scale_xor1_cols, _, opm_to_n1new_cols = fdata
    columns = tuple(c ^ (1 << j) for j, c in enumerate(scale_xor1_cols))
    assert len(Linear.decompose(columns)) == 12
    live = b.num_allocated_qubits

    # Keep this exact AND until the flag measurement has been phase-repaired.
    # Its controls are restored before the nested reciprocal resumes.
    b.x(n3)
    and01 = b.alloc_qubits(1)
    b.init_and(n3[0], n3[1], and01[0])
    b.ccx(and01[0], n3[2], flag[0])
    Linear.controlled_linear(b, flag[0], word, columns)
    assert b.num_allocated_qubits == live + 1

    # Pay the original product mask against the new N1 coordinates.
    coeff = b.alloc_bits(12)
    b.bit_store(coeff, False)
    xor_linear(b, old_product_mask, coeff, opm_to_n1new_cols)
    for j in range(12):
        b.ccz(coeff[j], flag[0], word[j])
    b.free(coeff)

    mask = b.alloc_bits(1)
    b.hmr(flag, mask)
    b.free(flag)
    b.cx(prefix_mask, mask)
    b.free(prefix_mask)
    b.ccz(mask[0], and01[0], n3[2])
    b.free(mask)
    b.del_and(n3[0], n3[1], and01[0])
    b.free(and01)
    b.x(n3)
    assert b.num_allocated_qubits == live - 1


def make_closing(original):
    module = sys.modules[original.__module__]
    pin, factory_name = PINS[original.__name__]
    assert hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() == pin
    factory = getattr(module, factory_name)
    original_tree = ast.parse(inspect.getsource(factory))
    old_assertions = Counter(ast.dump(n, include_attributes=False)
                             for n in ast.walk(original_tree)
                             if isinstance(n, ast.Assert))
    toggle = ast.dump(ast.parse('toggle_zero_three(b_, n3, flag[0])').body[0],
                      include_attributes=False)
    append = ast.dump(ast.parse('held_r2_flag.append(flag)').body[0],
                      include_attributes=False)

    class Rewrite(ast.NodeTransformer):
        toggle_hits = 0
        append_hits = 0

        def visit_Expr(self, node):
            dumped = ast.dump(node, include_attributes=False)
            if dumped == toggle:
                self.toggle_hits += 1
                if original.__name__ == 'closing_56a':
                    guarded = ast.parse(
                        "if fdata[0] == 'rank2':\n"
                        "    toggle_zero_three(b_, n3, flag[0])").body[0]
                    return ast.copy_location(guarded, node)
                # D62C has this toggle only in the r=2 else branch.
                return None
            if dumped == append:
                self.append_hits += 1
                replacement = ast.parse(
                    '_p4d_early_scale_kept_and(b_, flag, N[1], fdata, '
                    'old_product_mask, prefix_mask, n3, xor_linear)').body[0]
                return ast.copy_location(replacement, node)
            return self.generic_visit(node)

    rewriter = Rewrite()
    tree = rewriter.visit(original_tree)
    ast.fix_missing_locations(tree)
    assert rewriter.toggle_hits == 1 and rewriter.append_hits == 1
    new_assertions = Counter(ast.dump(n, include_attributes=False)
                             for n in ast.walk(tree) if isinstance(n, ast.Assert))
    assert old_assertions == new_assertions
    namespace = dict(factory.__globals__)
    namespace['_p4d_early_scale_kept_and'] = early_scale_kept_and
    exec(compile(tree, '<P4D private checked kept-AND factory>', 'exec'), namespace)
    captures = inspect.getclosurevars(original).nonlocals
    arguments = [captures['Pad'], captures['PadPhase'], captures['ArMod']]
    if original.__name__ == 'closing_d62c':
        arguments.append(captures['orig_closing_56a'])
    result = namespace[factory.__name__](*arguments)
    assert getattr(module, factory_name) is factory
    assert captures['Pad'].closing is original
    return result, dict(
        factory_sha256=pin, replaced_AST_statements=2,
        original_assertion_occurrences=sum(old_assertions.values()),
        all_original_assertions_unchanged=True,
        original_mapped_closing_unchanged=True,
        original_disabled_builder_fallback_unchanged=True,
        changed_branch='r2 only; all rank2 branches unchanged',
        modelled_raw_T_delta=-4, modelled_mean_T_delta=-2,
        modelled_local_peak_Q=889, whole_width_reduction_claimed=False)


# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Install body appended to the source-pinned, self-contained P4D module."""
from contextlib import contextmanager
from functools import update_wrapper
from types import FunctionType
import importlib

NOTICE = Path(__file__).read_text().splitlines()[0][2:]
REPLACED_FUNCTIONS = ('reopen_full_repeated_key.synthesis_closing',)
SOURCE_PINS = {
    'reopen_full_repeated_key': '5f766599bd1f666c54e65339a17d592b905634ae88fea999eafa9c6cd312c2a8',
    'reopen_late_pair_padding': '9063890670dd9a3f11d9a7a6b6cb783c4fdd8a186fc0ab8aa83e5161f9bfd669',
    'reopen_padding_norm_phase': '5afefa01d984e739defe6ab30e82807d75dbe18b09460e784c0c4a36a8f74787',
    'subfield64_norm_upgrade': '07b8fb3896912efc8f106b3879ca4163864533a206b2bcb0e29258a92323a124',
    'fused_crt_synthesis': '706d3555240ba60c088bbf50ae2ff9ce0f957b474f9175e917fde99a28cae240',
    'tower_inverse': '4b3956a1e02a0e61c2daf983c9a556a5997774d012267bd4ca17c94a8463027e',
    'nested_norm_inverse': '20e8c8cd699916e198cb79ce6ddd53ca933a76c5dbcbf2f329ab1001a26f06c9',
}

def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

@contextmanager
def install(pipeline, key, expected_source_sha256, *, expected_calls=8, expected_early_calls=1):
    """Clone the unowned Key caller; preserve every mapped Carbon function."""
    assert _sha(__file__) == expected_source_sha256
    for name,pin in SOURCE_PINS.items():
        assert _sha(importlib.import_module(name).__file__) == pin,name
    assert key.__name__ == 'reopen_full_repeated_key'
    Pad=key.Padding
    Phase=importlib.import_module('reopen_padding_norm_phase')
    original=key.synthesis_closing
    assert original.__module__ == key.__name__ and original.__name__ == 'synthesis_closing'
    assert original.__globals__['Padding'] is Pad
    assert original.__globals__['Synthesis'] is key.Synthesis
    protected=dict(padding_prefix=Pad.prefix,padding_closing=Pad.closing,
        synthesis_prefix=key.synthesis_prefix,
        arithmetic_closing=key.Synthesis.Arithmetic.emit_closing,
        synthesis_emit_closing=key.Synthesis.emit_closing,
        controller_inverse=key.Controller.inverse_with_zero,
        extraction_prefix=key.extraction_prefix,extraction_closing=key.extraction_closing)
    private_closing,factory_metadata=make_closing(protected['padding_closing'])
    assert private_closing is not protected['padding_closing']
    events=[];early_events=[]
    def recorded_early(*args,**kwargs):
        b=args[0];before=b.num_allocated_qubits;before_T=getattr(b,'T',None)
        result=early_scale_kept_and(*args,**kwargs)
        row=dict(entry_live_Q=before,returned_live_Q=b.num_allocated_qubits,
                 original_flag_repaid_on_same_three_bit_norm=True)
        if before_T is not None:
            row['raw_T']=b.T-before_T
            assert row['raw_T']==14
        assert row['returned_live_Q']==before-1
        early_events.append(row)
        return result
    assert private_closing.__globals__['_p4d_early_scale_kept_and'] is early_scale_kept_and
    private_closing.__globals__['_p4d_early_scale_kept_and']=recorded_early
    class PaddingFacade:
        def __getattr__(self,name):return getattr(Pad,name)
        def closing(self,b,N,D,P,slot,spec,record):
            assert spec is key.SPEC and slot in range(18,33,2)
            assert Pad.prefix is protected['padding_prefix'] and Pad.closing is protected['padding_closing']
            before=b.num_allocated_qubits;before_T=getattr(b,'T',None)
            assert record.builder_id==id(b) and not record.pair_record.closed
            assert getattr(record,Phase.DEBT) is not None
            result=private_closing(b,N,D,P,slot,spec,record)
            assert record.pair_record.closed and getattr(record,Phase.DEBT) is None
            assert b.num_allocated_qubits==before
            row=dict(slot=slot,r=len(N),entry_live_Q=before,returned_live_Q=b.num_allocated_qubits)
            if before_T is not None:
                row['raw_T']=b.T-before_T
                if slot==32:assert row['raw_T']==438
            events.append(row)
            return result
    namespace=dict(original.__globals__);namespace['Padding']=PaddingFacade()
    replacement=FunctionType(original.__code__,namespace,original.__name__,original.__defaults__,original.__closure__)
    replacement.__kwdefaults__=original.__kwdefaults__;update_wrapper(replacement,original)
    assert replacement.__code__ is original.__code__
    assert replacement.__globals__['Synthesis'] is key.Synthesis
    metadata=dict(notice=NOTICE,status='RUNNING_P4D_PRIVATE_RETURN_CONTEXT',
        replaced_functions=list(REPLACED_FUNCTIONS),source_pins=SOURCE_PINS,
        private_factory=factory_metadata,calls=events,early_calls=early_events,
        modelled_raw_T_delta=-4,modelled_emitted_mean_T_delta=-2,
        helper_Q=24,component_resident_Q=865,component_peak_Q=889,
        whole_decoder_width_reduction_claimed=False,unchanged_domain=True,
        all_original_checks_preserved=True)
    complete=False;key.synthesis_closing=replacement
    try:
        yield metadata
        complete=True
    finally:
        assert key.synthesis_closing is replacement
        assert key.synthesis_prefix is protected['synthesis_prefix']
        assert Pad.prefix is protected['padding_prefix'] and Pad.closing is protected['padding_closing']
        assert key.Synthesis.Arithmetic.emit_closing is protected['arithmetic_closing']
        assert key.Synthesis.emit_closing is protected['synthesis_emit_closing']
        assert key.Controller.inverse_with_zero is protected['controller_inverse']
        assert key.extraction_prefix is protected['extraction_prefix']
        assert key.extraction_closing is protected['extraction_closing']
        key.synthesis_closing=original
        if complete:
            assert len(events)==expected_calls
            assert len(early_events)==expected_early_calls
            if expected_calls==8:assert sorted(row['slot'] for row in events)==list(range(18,33,2))
            metadata['status']='PASS_P4D_EXACT_RETURN_LIFETIMES_AND_ORIGINAL_OWNERS_RESTORED'
