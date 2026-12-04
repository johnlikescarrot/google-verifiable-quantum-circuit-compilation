# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Uninstalled zero-safe endpoint fold using one reciprocal and a wire loan.

The source coordinate is measured and its phase paid by the exact quadratic
reciprocal-pair identity. Its reset wire supplies the twelfth coordinate of
each consuming temporary. The source returns before the reciprocal is erased
or either target mask is repaid. No source, target, rank, or order promise is
added; source zero retains the inherited reset and dephasing channel.
"""
from contextlib import contextmanager
from pathlib import Path
import hashlib

import reopen_endpoint_cache_square_local as Current
import reciprocal_coordinate_puncture10 as Puncture
from compact_inverse22 import compact_inverse_twelve
from projective_carry import erase_inverse_word

Fold = Current.Fold
R = Fold.R
ORIGINAL_CORE_CLOSING = Fold.core_closing
PUNCTURE_SOURCE_SHA256 = 'd067875d796d94779bd33230e9b788fa64abd6d667da2055537006fdaa8f8a31'
COORDINATE_SOURCE_SHA256 = 'b8dd92b73fa785333b9d9a0b0fc0b9814153e8f7a6d147a32241d5fc0baa74f0'


def core_closing(builder, P, N, D, masks):
    """The existing triangular return with a 23-helper inverse strategy."""
    assert len(P) == len(D) == len(masks) == 2
    assert all(len(word) == 12 for word in (*P, N, *D))
    assert len({q for word in (*P, N, *D) for q in word}) == 60
    before = builder.num_allocated_qubits
    a, b = P
    c, d = D
    reciprocal = compact_inverse_twelve(builder, c)
    puncture = Puncture.erase(builder, c, reciprocal)
    mac = Puncture.consume(builder, puncture, a)
    R.xor_product(builder, a, d, b)
    mbc = Puncture.consume(builder, puncture, b)
    Puncture.restore(builder, puncture)
    assert puncture.restored and not puncture.temporary_live
    erase_inverse_word(builder, c, reciprocal, False)
    Puncture.pay_mask(builder, puncture, a, mac)
    Puncture.pay_mask(builder, puncture, b, mbc)
    R.xor_product(builder, b, d, N)
    for word, mask in zip((a, b), masks):
        builder.cz(mask, word)
        builder.free(mask)
    assert builder.num_allocated_qubits == before


def _validate():
    assert Fold.core_closing in (ORIGINAL_CORE_CLOSING, core_closing)
    assert hashlib.sha256(Path(Puncture.__file__).read_bytes()).hexdigest() == PUNCTURE_SOURCE_SHA256
    assert hashlib.sha256(Path(Puncture.Coordinate.__file__).read_bytes()).hexdigest() == COORDINATE_SOURCE_SHA256


@contextmanager
def binding():
    """Temporarily install only this fold replacement for component checks."""
    _validate()
    previous = Fold.core_closing
    Fold.core_closing = core_closing
    try:
        yield
    finally:
        Fold.core_closing = previous


def install():
    """Install after the separately certified endpoint normalizer provider."""
    _validate()
    Fold.core_closing = core_closing
