# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Uninstalled last-seed return with one retained reciprocal and two wire loans.

The entry source I stays available while its reciprocal N scales the heads.
Each consume mask is paid on its immediate post-consume value, before that
target changes again. Both loans are closed before any source value read.
The four inherited prefix masks are paid at the same semantic head/source
values as the old closing. No promise about entry heads or I is added.
"""
from contextlib import contextmanager
from pathlib import Path
import hashlib

import reopen_endpoint_direct_square_seed as Seed
import reciprocal_coordinate_puncture10 as Puncture
from compact_inverse22 import compact_inverse_twelve
from projective_carry import erase_inverse_word

R = Seed.R
ORIGINAL_CLOSING = Seed.closing
PUNCTURE_SHA256 = 'd067875d796d94779bd33230e9b788fa64abd6d667da2055537006fdaa8f8a31'
SEED_SHA256 = '5d80c4d8d94801d036de416f952fe531eb1dd308edcb7a8525fbfb49faf54efd'


def closing(builder, u, v, source, record):
    """Return (u,v,I) using 23 helpers; retain the inherited zero channel."""
    assert len(record) == 4
    assert all(len(word) == 12 for word in (u, v, source))
    assert len({q for word in (u, v, source) for q in word}) == 36
    mN, mu, mv, msv = record
    entry = builder.num_allocated_qubits
    reciprocal = compact_inverse_twelve(builder, source)

    first = Puncture.erase(builder, source, reciprocal)
    R.power_map(builder, u, 2048)
    m_u = Puncture.consume(builder, first, u)
    m_v = Puncture.consume(builder, first, v)
    Puncture.restore(builder, first)
    # u is still sqrt(entry_u)*N here; square only after its exact mask
    # payment. v is entry_v*N and must retain that value until m_v is paid.
    Puncture.pay_mask(builder, first, u, m_u)
    Puncture.pay_mask(builder, first, v, m_v)
    R.power_map(builder, u, 2)

    # The old closing pays these at (entry_u*N^2, entry_v*N, N).
    # The reciprocal owns N until the final public-source swap.
    for word, mask in ((u, mu), (v, msv), (reciprocal, mN)):
        builder.cz(mask, word)
        builder.free(mask)

    second = Puncture.erase(builder, source, reciprocal)
    R.power_map(builder, v, 2048)
    m_v2 = Puncture.consume(builder, second, v)
    Puncture.restore(builder, second)
    Puncture.pay_mask(builder, second, v, m_v2)
    R.power_map(builder, v, 2)
    builder.cz(mv, v)
    builder.free(mv)

    # Both coordinates of the reciprocal pair are restored before swapping.
    # The public source receives N; the temporary I is erased with its exact
    # local inverse phase, including I=N=0.
    builder.swap(source, reciprocal)
    erase_inverse_word(builder, source, reciprocal, False)
    assert builder.num_allocated_qubits == entry


def validate():
    assert Seed.closing in (ORIGINAL_CLOSING, closing)
    assert hashlib.sha256(Path(Seed.__file__).read_bytes()).hexdigest() == SEED_SHA256
    assert hashlib.sha256(Path(Puncture.__file__).read_bytes()).hexdigest() == PUNCTURE_SHA256


@contextmanager
def binding():
    """Use only for the separate successor component and caller checks."""
    validate()
    previous = Seed.closing
    Seed.closing = closing
    try:
        yield
    finally:
        Seed.closing = previous


def install():
    """Whole-decoder installation remains gated by the component proofs."""
    validate()
    Seed.closing = closing
