# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Uninstalled endpoint normalizer candidate with earlier unused-flag retirement.

The first normalizer retains its midpoint map (u/N, v/N^2, N). A binary
Frobenius change of coordinates turns both target divisions into division
by N, so the existing paired divide/return interface can share one inverse
query. Both old-target masks stay deferred until their original closing
payment point, including when the returned heads differ from their prefix
values. The source value must return before closing. The separate component
and all-zero channel receipts determine acceptance; this module changes no
delivered or frozen candidate by import alone.

The old f0 HMR is moved past operations that do not use f0 or its measurement
record. The original extract_closing function and its debt-payment point are
unchanged. This frees one quantum helper before the 24-helper pair prefix.
"""
from contextlib import contextmanager
from dataclasses import dataclass

import reopen_endpoint_cache_square_local as Current
import paired_phase62 as Pair
from compact_inverse22 import compact_inverse_twelve
from projective_carry import erase_inverse_word

Base = Current.Base
E = Base.E
Arithmetic = Current.Norm.R

ORIGINAL_NORMALIZER_PREFIX = Current.Norm.prefix
ORIGINAL_NORMALIZER_CLOSING = Current.Norm.closing
ORIGINAL_EXTRACT_PREFIX = Base.extract_prefix
ORIGINAL_EXTRACT_CLOSING = Base.extract_closing


@dataclass
class Record:
    builder_id: int
    source: tuple
    targets: tuple
    inverse_mask: object
    target_masks: tuple
    consumed: bool = False


def _shape(u, v, source):
    assert len(u) == len(v) == len(source) == 12
    assert len(set(u) | set(v) | set(source)) == 36


def prefix(builder, u, v, source):
    """Expose (u/N, v/N^2, N), retaining inverse and old-target masks."""
    _shape(u, v, source)
    before = builder.num_allocated_qubits
    Arithmetic.power_map(builder, v, 2048)
    reciprocal = compact_inverse_twelve(builder, source)
    target_masks = tuple(Pair.scale_words(builder, [u, v], reciprocal, defer=True))
    inverse_mask = erase_inverse_word(builder, source, reciprocal, True)
    Arithmetic.power_map(builder, v, 2)
    assert builder.num_allocated_qubits == before
    return Record(id(builder), tuple(source), (tuple(u), tuple(v)),
                  inverse_mask, target_masks)


def closing(builder, u, v, source, record):
    """Consume the record with the source restored and arbitrary head values."""
    _shape(u, v, source)
    assert isinstance(record, Record) and not record.consumed
    assert record.builder_id == id(builder)
    assert record.source == tuple(source)
    assert record.targets == (tuple(u), tuple(v))
    before = builder.num_allocated_qubits
    Arithmetic.power_map(builder, v, 2048)
    Pair.multiply_closing(builder, [u, v], source, record.inverse_mask)
    for word, mask in zip((u, v), record.target_masks):
        builder.cz(mask, word)
        builder.free(mask)
    Arithmetic.power_map(builder, v, 2)
    record.consumed = True
    assert builder.num_allocated_qubits == before


def extract_prefix_early_retirement(builder, first, second, old_tail):
    """The inherited extraction prefix with only f0 retirement moved earlier."""
    R, Fused = Base.R, Base.Fused
    order = builder.alloc_qubits(1)
    E.toggle_zero(builder, first[0], order[0])
    builder.cswap(order[0], E.flat(first), E.flat(second))
    f0 = builder.alloc_qubits(1)
    E.toggle_zero(builder, first[0], f0[0])
    builder.cswap(f0[0], first[0], first[1])
    old_tail_mask = E.erase_tail(builder, old_tail)
    f0_mask = E.erase_tail(builder, f0)
    norm0 = R.prefix(builder, first[1], first[2], first[0])
    E.cross(builder, first, second)
    f1 = builder.alloc_qubits(1)
    E.toggle_zero(builder, second[0], f1[0])
    builder.cswap(f1[0], second[0], second[1])
    fused = Fused.prefix(builder, second[1], second[2], second[0])
    return dict(order=order, tail=f1, old_tail_mask=old_tail_mask,
                f0_mask=f0_mask, norm0=norm0, fused=fused)


def _current_functions():
    return Current.Norm.prefix, Current.Norm.closing, Base.extract_prefix


def _assign(functions):
    Current.Norm.prefix, Current.Norm.closing, Base.extract_prefix = functions


def _validate_installation_point():
    assert Base.extract_closing is ORIGINAL_EXTRACT_CLOSING
    allowed = (
        (ORIGINAL_NORMALIZER_PREFIX, ORIGINAL_NORMALIZER_CLOSING, ORIGINAL_EXTRACT_PREFIX),
        (prefix, closing, extract_prefix_early_retirement),
    )
    assert _current_functions() in allowed, 'Unexpected endpoint provider mutation'


@contextmanager
def binding():
    """Apply both changes temporarily for isolated component construction."""
    _validate_installation_point()
    previous = _current_functions()
    _assign((prefix, closing, extract_prefix_early_retirement))
    try:
        yield
    finally:
        _assign(previous)


def install():
    """Install both candidate changes after the normal complete configuration."""
    _validate_installation_point()
    _assign((prefix, closing, extract_prefix_early_retirement))
