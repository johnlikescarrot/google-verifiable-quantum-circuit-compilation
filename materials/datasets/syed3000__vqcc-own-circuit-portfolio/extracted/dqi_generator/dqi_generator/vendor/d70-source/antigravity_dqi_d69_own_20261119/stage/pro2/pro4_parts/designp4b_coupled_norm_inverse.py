# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""P4B: coupled GF64 inverse and one-bit norm reconstruction in ordinary returns.

This standalone design owns only the fused_crt_synthesis caller and a scoped
projective_finish_infinity3.Arithmetic provider alias. It never replaces the
shared installed D42 function, D61 outer Finish/seam functions, packet code,
affine quotient, converter core, or padded synthesis calls.

The complete ordinary closing removes two unconditional raw T gates at a
25-helper peak. An unchanged local retain pass gives a one-T net improvement:
paired baseline439 ->438, P4B437 ->437. Whole-decoder receipts remain separate.

An original six-bit norm coordinate is CNOT-copied to one helper. The20-T
inverse borrows that bit with only six further clean helpers and returns it.
The four quarter products then fit within25 helpers. Reconstructing the norm
with that retained coordinate omits one rank term; all new inverse masks are
quadratic functions paid exactly when the original norm is available again.

Every zero value is admitted by the new inverse. Guarded records and optional
zero-phase observers execute the exact original closing. Existing assertions
and phase-repayment code are reused unchanged through private closure clones.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache, update_wrapper
from pathlib import Path
from types import FunctionType
import hashlib
import importlib
import kickmix as km
import cubic_inverse130 as Cubic
from field_tensor import invert_binary_columns
from tower_inverse import apply_inplace_linear, rows_from_columns

LAST_QUADRATIC = 4
RETAINED_SOURCE_FORMS = (28,48,27,32,38)
CACHE_SOURCE_FORMS = (28,48,27,32,29)
PRESERVED_BIT = 4
REPLACED_FUNCTIONS = ('fused_crt_synthesis.emit_closing',)
REPLACED_ALIASES = ('projective_finish_infinity3.Arithmetic',)

SOURCE_PINS = {'subfield64_norm_upgrade': '07b8fb3896912efc8f106b3879ca4163864533a206b2bcb0e29258a92323a124', 'fused_crt_synthesis': '706d3555240ba60c088bbf50ae2ff9ce0f957b474f9175e917fde99a28cae240', 'tower_inverse': '4b3956a1e02a0e61c2daf983c9a556a5997774d012267bd4ca17c94a8463027e', 'field_tensor': '5ff27ee0ee83d5a171430506c2f2abe0956f205ce25e31256cc6f2e04657575f', 'cubic_inverse130': 'b71110b9699fb4beb229fa725fd8a7126ac676e58f328344caffabbc4c96b27a', 'nested_norm_inverse': '20e8c8cd699916e198cb79ce6ddd53ca933a76c5dbcbf2f329ab1001a26f06c9'}

def combine(items,mask):
    answer=0
    for j,item in enumerate(items):
        if mask>>j&1:answer^=item
    return answer

def coordinates(basis,value):
    for mask in range(1<<len(basis)):
        if combine(basis,mask)==value:return mask
    raise ValueError(('outside declared source span',basis,value))

def rank(rows):
    pivots={}
    for value in rows:
        while value:
            j=value.bit_length()-1
            if j not in pivots:pivots[j]=value;break
            value^=pivots[j]
    return len(pivots)

def truth_of_affine_quadratic(form):
    truth=0
    for x in range(64):
        values=1|(x<<1)
        for j,(a,b) in enumerate(Cubic.QUADRATIC_GATES):
            values|=(((a&x).bit_count()&1)*((b&x).bit_count()&1))<<(7+j)
        truth|=((values&form).bit_count()&1)<<x
    return truth

def anf_from_truth(truth):
    bits=[(truth>>x)&1 for x in range(64)]
    for bit in range(6):
        for mask in range(64):
            if mask>>bit&1:bits[mask]^=bits[mask^(1<<bit)]
    answer=sum(value<<mask for mask,value in enumerate(bits))
    assert all(mask.bit_count()<=2 for mask,value in enumerate(bits) if value)
    return answer

@cache
def _base_schedule():
    assert Cubic.QUADRATIC_GATES[LAST_QUADRATIC]==(16,38)
    quadratic_rows=tuple(form>>7 for form in Cubic.ADJUGATE_OUTPUTS)+tuple((form>>7)&255 for form in Cubic.NORM_OUTPUTS)
    linear_rows=tuple((form>>1)&63 for form in Cubic.ADJUGATE_OUTPUTS)+tuple((form>>1)&63 for form in Cubic.NORM_OUTPUTS)
    assert all(not (form&1) for form in (*Cubic.ADJUGATE_OUTPUTS,*Cubic.NORM_OUTPUTS))
    assert rank(quadratic_rows)==8 and rank(RETAINED_SOURCE_FORMS)==5
    early=tuple(j for j in range(8) if j!=LAST_QUADRATIC)
    initial=[]
    for q,l in zip(quadratic_rows,linear_rows):
        row=l
        for position,j in enumerate(early):
            if q>>j&1:row^=1<<(6+position)
        initial.append(row)
    initial.extend(RETAINED_SOURCE_FORMS)
    assert len(initial)==rank(initial)==13
    inverse_rows=invert_binary_columns(rows_from_columns(quadratic_rows))
    norm_terms=[]
    for j,(left,right) in enumerate(Cubic.NORM_GATES):
        beta=combine(inverse_rows,(right>>7)&255)
        assert beta<64
        original_linear=((right>>1)&63)^combine(linear_rows,beta)
        left_mask=coordinates(RETAINED_SOURCE_FORMS,left)
        right_mask=beta|(coordinates(RETAINED_SOURCE_FORMS,original_linear)<<6)
        weight=sum(((form>>(15+j))&1)<<bit for bit,form in enumerate(Cubic.NORM_OUTPUTS))
        norm_terms.append((left_mask<<6,right_mask,weight,bool(right&1)))
    cache_rows=tuple(coordinates(RETAINED_SOURCE_FORMS,r) for r in CACHE_SOURCE_FORMS)
    assert rank(cache_rows)==5
    assert tuple(term[1]&63 for term in norm_terms[:2])==(20,61)
    mask_forms=tuple(form&((1<<15)-1) for form in Cubic.NORM_OUTPUTS)+(
        28<<1,48<<1,Cubic.NORM_GATES[0][1],Cubic.NORM_GATES[1][1],29<<1)
    truths=tuple(truth_of_affine_quadratic(form) for form in mask_forms)
    anfs=tuple(anf_from_truth(truth) for truth in truths)
    return dict(early=early,initial_rows=tuple(initial),quadratic_rows=quadratic_rows,
                final_controls=tuple(coordinates(RETAINED_SOURCE_FORMS,v) for v in Cubic.QUADRATIC_GATES[LAST_QUADRATIC]),
                norm_terms=tuple(norm_terms),cache_rows=cache_rows,
                phase_truth_tables=truths,phase_anfs=anfs)

def xor_parity_product(builder,signals,target,left,right,weight,right_constant=False,measured=False):
    assert left and right and left!=right and weight
    view,undo=Cubic._view_pair(builder,list(signals),left,right)
    if right_constant:builder.x(view[1])
    chosen=[target[j] for j in range(len(target)) if weight>>j&1]
    if measured:
        for bit in chosen:builder.ccz(bit,view[0],view[1])
    else:
        pivot=chosen[0]
        for bit in chosen[1:]:builder.cx(pivot,bit)
        builder.ccx(view[0],view[1],pivot)
        for bit in reversed(chosen[1:]):builder.cx(pivot,bit)
    if right_constant:builder.x(view[1])
    apply_inplace_linear(builder,view,undo)

@dataclass
class QuadraticDebt:
    builder_id:int
    source:tuple
    masks:object
    phase_anfs:tuple
    phase_truth_tables:tuple
    closed:bool=False

def repay_quadratic_debt(builder,original_source,record):
    """Pay the exact debt with the original source value in polynomial basis.

This is a value contract: the caller can reconstruct the original source on
different physical qubits. The masks are owned by this builder and consumed
exactly once. No quantum workspace or T gate is allocated.
"""
    if not isinstance(record,QuadraticDebt) or record.closed or record.builder_id!=id(builder):
        raise ValueError('this builder must own one open quadratic debt')
    if len(original_source)!=6 or len(record.masks)!=7:
        raise ValueError('six original-source qubits and seven actual HMR masks are required')
    for bit,polynomial in zip(record.masks,record.phase_anfs):
        for monomial in range(64):
            if not (polynomial>>monomial)&1:continue
            variables=[original_source[j] for j in range(6) if monomial>>j&1]
            if not variables:builder.cz(bit,True)
            elif len(variables)==1:builder.cz(bit,variables[0])
            elif len(variables)==2:builder.ccz(bit,*variables)
            else:raise AssertionError('debt exceeded declared quadratic degree')
    builder.free(record.masks)
    record.closed=True

@cache
def _loaned_schedule():
    original = _base_schedule()
    rows = list(original['initial_rows'])
    # The seventh product is XORed into x4 rather than initialized into zero.
    # Compensate that input shear in the otherwise identical invertible map.
    rows = tuple(row ^ ((1 << PRESERVED_BIT) if row >> 12 & 1 else 0) for row in rows)
    assert rank(rows) == 13
    phase_truths = list(original['phase_truth_tables'])
    # The last right operand equals P0+P1+D. Its omitted cleanup term L2*D
    # is quadratic in the original source and belongs to the deferred debt.
    correction_truth = sum((bool((44 & x).bit_count() & 1) and bool((29 & x).bit_count() & 1)) << x for x in range(64))
    third_weight = sum(((form >> 17) & 1) << bit for bit, form in enumerate(Cubic.NORM_OUTPUTS))
    for bit in range(2):
        if third_weight >> bit & 1:
            phase_truths[bit] ^= correction_truth
    phase_anfs = tuple(anf_from_truth(truth) for truth in phase_truths)
    # Original source x4 = L1 + P1 + (adjugate parity 61).
    assert 48 ^ 32 == 1 << PRESERVED_BIT
    assert CACHE_SOURCE_FORMS == (28, 48, 27, 32, 29)
    return dict(original, initial_rows=rows, phase_truth_tables=tuple(phase_truths), phase_anfs=phase_anfs)

def inverse_six_deferred_loaned_bit4(builder, source, held_bit):
    if len(source) != 6 or not all(isinstance(q, km.q) for q in source):
        raise ValueError('six GF64 source qubits in polynomial basis are required')
    if not isinstance(held_bit, km.q) or held_bit in tuple(source):
        raise ValueError('one distinct qubit holding the original source bit4 is required')
    before = builder.num_allocated_qubits
    spec = _loaned_schedule()
    clean = builder.alloc_qubits(6)
    temporary = km.array([*clean, held_bit])
    for position, gate in enumerate(spec['early']):
        left, right = Cubic.QUADRATIC_GATES[gate]
        view, undo = Cubic._view_pair(builder, list(source), left, right)
        if position == 6:
            builder.ccx(view[0], view[1], held_bit)
        else:
            builder.init_and(view[0], view[1], temporary[position])
        apply_inplace_linear(builder, view, undo)
    wires = km.array([*source, *temporary])
    apply_inplace_linear(builder, wires, spec['initial_rows'])
    norm, retained = temporary[:2], temporary[2:]
    weight = sum(((row >> LAST_QUADRATIC) & 1) << j for j, row in enumerate(spec['quadratic_rows']))
    xor_parity_product(builder, retained, km.array([*source, *norm]), *spec['final_controls'], weight)
    signals = km.array([*source, *retained])
    for left, right, weight, constant in spec['norm_terms']:
        xor_parity_product(builder, signals, norm, left, right, weight, constant)
    apply_inplace_linear(builder, retained, spec['cache_rows'])
    for target, beta, constant in ((retained[2], 20, True), (retained[3], 61, False)):
        for j, q in enumerate(source):
            if beta >> j & 1:
                builder.cx(q, target)
        if constant:
            builder.x(target)
    assert retained[4] == held_bit

    masks = builder.alloc_bits(7)
    builder.hmr(held_bit, masks[6])
    builder.cx(retained[1], held_bit)
    builder.cx(retained[3], held_bit)
    for j, q in enumerate(source):
        if 61 >> j & 1:
            builder.cx(q, held_bit)

    info = Cubic.cubic_data()
    apply_inplace_linear(builder, source, info['to_cubic'])
    for j in range(3):
        first, second = source[2*j], source[2*j+1]
        builder.cx(norm[0], norm[1])
        builder.ccx(norm[1], second, first)
        builder.cx(norm[0], norm[1])
        builder.ccx(norm[1], first, second)
        builder.ccx(norm[0], second, first)
    apply_inplace_linear(builder, source, rows_from_columns(info['columns']))

    builder.hmr(norm, masks[:2])
    caches = retained[:4]
    for j, (left, right) in enumerate(((1, 4), (2, 8), (3, 12))):
        weight = sum(((form >> (15+j)) & 1) << bit for bit, form in enumerate(Cubic.NORM_OUTPUTS))
        xor_parity_product(builder, caches, masks[:2], left, right, weight, measured=True)
    builder.hmr(caches, masks[2:6])
    builder.free(clean)
    assert builder.num_allocated_qubits == before
    return QuadraticDebt(id(builder), tuple(source), masks, spec['phase_anfs'], spec['phase_truth_tables'])

class _Primitive:
    inverse_six_deferred_loaned_bit4 = staticmethod(inverse_six_deferred_loaned_bit4)
    repay_quadratic_debt = staticmethod(repay_quadratic_debt)

def _cell(value):
    return (lambda: value).__closure__[0]

def _clone_closure(function, replacements):
    names = function.__code__.co_freevars
    assert set(replacements) <= set(names)
    cells = tuple(_cell(replacements[name]) if name in replacements else cell
                  for name, cell in zip(names, function.__closure__))
    clone = FunctionType(function.__code__, function.__globals__, function.__name__,
                         function.__defaults__, cells)
    clone.__kwdefaults__ = function.__kwdefaults__
    update_wrapper(clone, function)
    return clone

class _CallState:
    def __init__(self, original_norm, loaned):
        self.original_norm = original_norm
        self.loaned = loaned
        self.norm_calls = 0
        self.held = None
        self.debt = None
        self.parent = None
        self.original_nu_wires = None
        self.entry_deferred = False

    def norm(self, builder, left, right, delta):
        assert len(left) == len(right) == 6
        identity = (id(builder), tuple(left), tuple(right), delta)
        if self.norm_calls == 0:
            self.parent = identity
            result = self.original_norm(builder, left, right, delta)
            self.original_nu_wires = tuple(result)
            self.norm_calls = 1
            return result

        assert self.norm_calls == 1 and identity == self.parent
        assert self.held is not None and self.debt is not None and self.entry_deferred
        assert not self.debt.closed
        from field_tensor import accumulate_product
        from quantum_reciprocal import xor_linear
        from tower_inverse import kernel, norm_columns
        terms = kernel(6)
        omitted = tuple(term for term in terms if term[2] == 1 << PRESERVED_BIT)
        assert omitted == ((30, 30, 16),)
        target = builder.alloc_qubits(6)
        # Supply this output coordinate from the exact original-source copy.
        builder.cx(self.held[0], target[PRESERVED_BIT])
        projected = tuple((a,b,output & ~(1 << PRESERVED_BIT))
                          for a,b,output in terms if output & ~(1 << PRESERVED_BIT))
        assert len(projected) == 14
        accumulate_product(builder, left, right, target, projected)
        a_columns, b_columns = norm_columns(6, delta)
        xor_linear(builder, left, target,
                   tuple(column & ~(1 << PRESERVED_BIT) for column in a_columns))
        xor_linear(builder, right, target,
                   tuple(column & ~(1 << PRESERVED_BIT) for column in b_columns))
        # The caller has now reconstructed the original nu. Every delayed
        # inverse mask is a quadratic function of precisely this value.
        self.loaned.repay_quadratic_debt(builder, target, self.debt)
        builder.cx(target[PRESERVED_BIT], self.held[0])
        builder.free(self.held)
        self.held = None
        self.norm_calls = 2
        return target

    def inverse(self, builder, source):
        assert self.norm_calls == 1 and self.held is None and self.debt is None
        assert tuple(source) == self.original_nu_wires
        self.held = builder.alloc_qubits(1)
        builder.cx(source[PRESERVED_BIT], self.held[0])
        self.debt = self.loaned.inverse_six_deferred_loaned_bit4(
            builder, source, self.held[0])
        return self.debt

    def defer_entry(self, builder, left, right, delta, record):
        assert (id(builder), tuple(left), tuple(right), delta) == self.parent
        assert record is self.debt and self.held is not None
        assert not self.entry_deferred and not record.closed
        # No gate is omitted without a replacement debt: this is the loaned
        # inverse's explicit quadratic record, paid at the second norm call.
        self.entry_deferred = True

class _NestedAlias:
    def __init__(self, original, state):
        self._original = original
        self.inverse_six_deferred = state.inverse
        self.repay_norm_entry = state.defer_entry

    def __getattr__(self, name):
        return getattr(self._original, name)

def make_coupled_closing(original, events=None, scope='component'):
    loaned = _Primitive
    from tower_inverse import init_norm
    assert original.__module__ == 'subfield64_norm_upgrade'
    assert original.__name__ == 'emit_closing_subfield64'
    closed = dict(zip(original.__code__.co_freevars,
                      (cell.cell_contents for cell in original.__closure__)))
    assert closed['init_norm'] is init_norm
    nested = closed['Nested']
    assert nested.__name__ == 'nested_norm_inverse'

    def closing(builder, source, value, record, *, zero_phase_bit=None):
        before = builder.num_allocated_qubits
        before_T = getattr(builder, 'T', None)
        if getattr(record, 'guarded', False) or zero_phase_bit is not None:
            result = original(builder, source, value, record, zero_phase_bit=zero_phase_bit)
            if events is not None:
                events.append(dict(scope=scope, fallback=True, entry_Q=before,
                                   exit_Q=builder.num_allocated_qubits, norm_calls=0,
                                   debt_closed=True, held_clean=True))
            return result
        state = _CallState(init_norm, loaned)
        private = _clone_closure(original,
            {'init_norm':state.norm, 'Nested':_NestedAlias(nested,state)})
        result = private(builder, source, value, record, zero_phase_bit=zero_phase_bit)
        assert state.norm_calls == 2 and state.held is None and state.debt.closed
        assert state.entry_deferred and record.closed
        assert builder.num_allocated_qubits == before
        if events is not None:
            events.append(dict(scope=scope, fallback=False, entry_Q=before,
                               exit_Q=builder.num_allocated_qubits, norm_calls=2,
                               debt_closed=True, held_clean=True,
                               raw_T=None if before_T is None else builder.T-before_T))
        return result
    update_wrapper(closing, original)
    closing._p4_coupled_original = original
    return closing

class _ArithmeticAlias:
    def __init__(self, original, closing):
        self._original = original
        self.emit_closing = closing

    def __getattr__(self, name):
        return getattr(self._original, name)

def _verify_source_pins(expected_source_sha256):
    assert isinstance(expected_source_sha256,str) and len(expected_source_sha256)==64
    actual=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    assert actual==expected_source_sha256,('P4B source hash',actual,expected_source_sha256)
    verified={}
    for name,wanted in SOURCE_PINS.items():
        module=importlib.import_module(name)
        path=Path(module.__file__)
        got=hashlib.sha256(path.read_bytes()).hexdigest()
        assert got==wanted,(name,got,wanted)
        verified[name]=got
    return actual,verified


@contextmanager
def install(pipeline,key,expected_source_sha256,*,expected_key_calls=25,
            expected_finish_calls=16,include_key=True,include_finish=True):
    """Install scoped caller providers, validate their full lifetime, restore.

    The caller supplies this exact file's pinned SHA-256. A Key-only component
    passes expected_finish_calls=0; a Finish-only component passes
    expected_key_calls=0 and include_key=False. None permits an explicitly
    exploratory call count while every per-call lifetime check remains active.
    """
    own_sha,verified=_verify_source_pins(expected_source_sha256)
    synthesis=key.P.Base.Synthesis
    finish=pipeline.P.Finish
    arithmetic=synthesis.Arithmetic
    assert finish.Arithmetic is arithmetic
    shared=arithmetic.emit_closing
    old_synthesis=synthesis.emit_closing
    owner_functions=(finish.emit_prefix,finish.emit_closing,finish.emit_closing_keep_inverse)
    # The seam is protected even though this module never references its ABI.
    seam=pipeline.P.Seam
    old_seam=seam.outer_closing_with_inverse
    events=[]
    replacement=None
    finish_alias=None
    if include_key:
        assert old_synthesis.__module__=='fused_crt_synthesis'
        assert old_synthesis.__globals__['Arithmetic'] is arithmetic
        namespace=dict(old_synthesis.__globals__)
        namespace['Arithmetic']=_ArithmeticAlias(arithmetic,
            make_coupled_closing(shared,events,'key'))
        replacement=FunctionType(old_synthesis.__code__,namespace,old_synthesis.__name__,
                                 old_synthesis.__defaults__,old_synthesis.__closure__)
        replacement.__kwdefaults__=old_synthesis.__kwdefaults__
        update_wrapper(replacement,old_synthesis)
        synthesis.emit_closing=replacement
    if include_finish:
        finish_alias=_ArithmeticAlias(arithmetic,make_coupled_closing(shared,events,'finish'))
        finish.Arithmetic=finish_alias
    metadata=dict(design='P4B',source_sha256=own_sha,source_pins=verified,
                  replaced_functions=list(REPLACED_FUNCTIONS) if include_key else [],
                  replaced_aliases=list(REPLACED_ALIASES) if include_finish else [],
                  shared_D42_unchanged=True,D61_owner_functions_unchanged=True,
                  outer_seam_unchanged=True,expected_key_calls=expected_key_calls,
                  expected_finish_calls=expected_finish_calls,events=events,
                  raw_T_saving_per_ordinary_call=2,
                  local_postretain_mean_T_saving_per_call=1.0,
                  helper_peak=25,restored=False)
    completed=False
    try:
        yield metadata
        completed=True
    finally:
        caller_intact=not include_key or synthesis.emit_closing is replacement
        alias_intact=not include_finish or finish.Arithmetic is finish_alias
        if include_key:synthesis.emit_closing=old_synthesis
        if include_finish:finish.Arithmetic=arithmetic
        metadata['restored']=True
        assert caller_intact and alias_intact
        assert arithmetic.emit_closing is shared
        assert owner_functions==(finish.emit_prefix,finish.emit_closing,finish.emit_closing_keep_inverse)
        assert seam.outer_closing_with_inverse is old_seam
        if completed:
            key_events=[row for row in events if row['scope']=='key']
            finish_events=[row for row in events if row['scope']=='finish']
            if expected_key_calls is not None:assert len(key_events)==expected_key_calls
            if expected_finish_calls is not None:assert len(finish_events)==expected_finish_calls
            assert all(row['debt_closed'] and row['held_clean'] for row in events)
            assert all(row['entry_Q']==row['exit_Q'] for row in events)
            metadata.update(key_calls=len(key_events),finish_calls=len(finish_events),
                            ordinary_calls=sum(not row['fallback'] for row in events),
                            fallback_calls=sum(row['fallback'] for row in events),
                            norm_calls=sum(row['norm_calls'] for row in events),
                            held_bits_created=sum(not row['fallback'] for row in events),
                            held_bits_cleaned=sum(not row['fallback'] for row in events),
                            status='PASS_P4B_CALL_LIFETIMES_AND_RESTORED_CONTEXT')
