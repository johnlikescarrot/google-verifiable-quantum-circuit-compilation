#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""P4G scalar-seed return: one source-coordinate loan, +10 T per endpoint.

The source is restored before either product-mask repayment, before either
original head-mask repayment, and before the unchanged reciprocal erasure.
The shared scalar provider stays literal. The optional restoring install
changes only the named unowned Key caller.
"""
import hashlib
from pathlib import Path
from types import FunctionType

NOTICE = 'Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'
PUNCTURE_SHA256 = 'd067875d796d94779bd33230e9b788fa64abd6d667da2055537006fdaa8f8a31'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def make_closing(original):
    """Return a private exact replacement for scalar_seed.emit_closing."""
    import reciprocal_coordinate_puncture10 as Puncture
    assert sha(Puncture.__file__) == PUNCTURE_SHA256
    assert original.__name__ == 'emit_closing'
    assert original.__module__ == 'scalar_seed'
    original_globals = original.__globals__
    inverse_twelve = original_globals['compact_inverse_twelve']
    erase_inverse = original_globals['erase_inverse_word']
    phase_product = original_globals['phase_product']
    kernel = original_globals['kernel']
    calls = []

    def closing(builder, scale, head, record):
        # These are the original two checks, unchanged.
        assert not record.closed and record.builder_id == id(builder)
        assert tuple(scale) == record.source and tuple(head) == record.targets
        assert len(scale) == 12 and len(head) == 24
        assert len(set([*scale, *head])) == 36
        assert len(record.old_masks) == 2 and all(len(mask) == 12 for mask in record.old_masks)
        entry = builder.num_allocated_qubits
        inverse = inverse_twelve(builder, scale)
        assert builder.num_allocated_qubits == entry + 12
        loan = Puncture.erase(builder, scale, inverse)
        targets = (head[:12], head[12:])
        product_masks = [Puncture.consume(builder, loan, target) for target in targets]
        Puncture.restore(builder, loan)
        assert loan.restored and not loan.temporary_live
        assert builder.num_allocated_qubits == entry + 12
        for target, product_mask, original_mask in zip(targets, product_masks, record.old_masks):
            # The original product and head-mask repayments use the restored source.
            phase_product(builder, scale, target, product_mask, kernel(12))
            builder.free(product_mask)
            builder.cz(original_mask, target)
            builder.free(original_mask)
        erase_inverse(builder, scale, inverse)
        assert builder.num_allocated_qubits == entry
        record.closed = True
        calls.append(dict(entry_Q=entry, exit_Q=builder.num_allocated_qubits,
                          source=[q.id for q in scale], targets=[q.id for q in head],
                          source_restored=True, temporary_closed=True,
                          product_masks_paid=2, original_masks_paid=2,
                          inverse_erase_original=True))

    closing.calls = calls
    closing.original = original
    closing.original_aliases = dict(compact_inverse_twelve=inverse_twelve,
                                   erase_inverse_word=erase_inverse,
                                   phase_product=phase_product, kernel=kernel)
    return closing


class _Facade:
    """Override named attributes while all other lookups remain dynamic."""
    def __init__(self, original, **overrides):
        self._original = original
        self._overrides = overrides

    def __getattr__(self, name):
        if name in self._overrides:
            return self._overrides[name]
        return getattr(self._original, name)


def clone_key_closing(original, scalar_closing):
    """Prototype integration boundary; return a clone, never install it."""
    assert original.__name__ == 'emit_closing'
    assert original.__module__ == 'reopen_partial_repeated_key'
    base = original.__globals__['Base']
    assert base.Scalar.emit_closing is scalar_closing.original
    globals_copy = dict(original.__globals__)
    scalar_facade = _Facade(base.Scalar, emit_closing=scalar_closing)
    globals_copy['Base'] = _Facade(base, Scalar=scalar_facade)
    clone = FunctionType(original.__code__, globals_copy, original.__name__,
                         original.__defaults__, original.__closure__)
    clone.__kwdefaults__ = None if original.__kwdefaults__ is None else dict(original.__kwdefaults__)
    clone.__annotations__ = dict(original.__annotations__)
    clone.__dict__.update(original.__dict__)
    clone.__doc__ = original.__doc__
    clone.__module__ = original.__module__
    clone.__qualname__ = original.__qualname__
    assert clone.__code__ is original.__code__
    assert clone.__globals__['Base'].Scalar.emit_prefix is base.Scalar.emit_prefix
    assert base.Scalar.emit_closing is scalar_closing.original
    return clone


from contextlib import contextmanager
from functools import update_wrapper
import importlib

REPLACED_FUNCTIONS = (
    'reopen_partial_repeated_key.emit_closing (same-code runtime clone)',
    'scalar_seed.emit_closing (private endpoint caller alias only)',
)
SOURCE_PINS = {
    'reopen_partial_repeated_key': '48b7be0b2f1f88df3231f633bd5576ef06875504cd35bc90504ceec9367773fa',
    'scalar_seed': '1200444cc7aa39a7ee72bf17578b4cba6a199e70a1f99bff87894c43f82cb4e0',
    'reciprocal_coordinate_puncture10': PUNCTURE_SHA256,
}


@contextmanager
def install(pipeline, key, expected_source_sha256, *, expected_key_calls=1,
            expected_scalar_calls=2):
    """Change only the endpoint caller; preserve dynamic Full.binding globals."""
    assert sha(__file__) == expected_source_sha256
    modules = {name: importlib.import_module(name) for name in SOURCE_PINS}
    for name, module in modules.items():
        assert sha(module.__file__) == SOURCE_PINS[name], name
    Partial = modules['reopen_partial_repeated_key']
    assert key.__name__ == 'reopen_full_repeated_key' and key.P is Partial
    original = Partial.emit_closing
    assert original.__module__ == Partial.__name__
    assert original.__name__ == 'emit_closing'
    Scalar = Partial.Base.Scalar
    scalar_original = Scalar.emit_closing
    scalar_prefix = Scalar.emit_prefix
    partial_prefix = Partial.emit_prefix
    full_prefix, full_closing = key.emit_prefix, key.emit_closing
    first3_prefix, first3_closing = Partial.first3_prefix, Partial.first3_closing
    implementation = make_closing(scalar_original)
    invocations = []

    def replacement(builder, record, *, stage=lambda _: None):
        assert Partial.emit_closing is replacement
        assert Scalar.emit_closing is scalar_original and Scalar.emit_prefix is scalar_prefix
        # Full.binding mutates Partial's extraction functions, geometry and
        # slot map. Clone now, inside that binding, never at install time.
        clone = clone_key_closing(original, implementation)
        assert clone.__code__ is original.__code__
        assert all(clone.__globals__[name] is value
                   for name, value in original.__globals__.items() if name != 'Base')
        before = len(implementation.calls)
        result = clone(builder, record, stage=stage)
        assert record['closed']
        assert len(implementation.calls) - before == 2
        invocations.append(dict(scalar_calls=2, original_bytecode_preserved=True,
                                all_other_runtime_globals_identical=True))
        return result

    update_wrapper(replacement, original)
    replacement._p4g_scalar_closing = implementation
    Partial.emit_closing = replacement
    metadata = dict(notice=NOTICE, status='RUNNING_P4G_PRIVATE_SCALAR_RETURN_CONTEXT',
                    source_sha256=expected_source_sha256, source_pins=dict(SOURCE_PINS),
                    replaced_functions=list(REPLACED_FUNCTIONS), calls=implementation.calls,
                    invocations=invocations, maximum_scalar_return_helpers=23,
                    modelled_raw_T_delta=20, modelled_mean_T_delta=20,
                    whole_decoder_width_reduced=False, original_zero_channels_retained=True,
                    global_scalar_provider_unchanged=True, runtime_clone_timing='inside Full.binding')
    completed = False
    try:
        yield metadata
        completed = True
    finally:
        assert Partial.emit_closing is replacement
        assert Scalar.emit_closing is scalar_original and Scalar.emit_prefix is scalar_prefix
        assert Partial.emit_prefix is partial_prefix
        assert key.emit_prefix is full_prefix and key.emit_closing is full_closing
        assert Partial.first3_prefix is first3_prefix and Partial.first3_closing is first3_closing
        Partial.emit_closing = original
        if completed:
            assert len(invocations) == expected_key_calls
            assert len(implementation.calls) == expected_scalar_calls
            assert all(row['entry_Q'] == row['exit_Q'] and row['source_restored']
                       and row['temporary_closed'] and row['product_masks_paid'] == 2
                       and row['original_masks_paid'] == 2 and row['inverse_erase_original']
                       for row in implementation.calls)
            metadata['status'] = 'PASS_P4G_ENDPOINT_SCALAR_SCOPES_AND_ORIGINAL_OWNERS_RESTORED'
