# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Ten-Toffoli completion of one erased coordinate of a reciprocal pair.

The quadratic identity was synthesized in our own exact evaluation space on
all4095 units. Its alternating quadratic matrix has rank20. The ten pairs
below are an exact symplectic decomposition; no search runs in this emitter.
The constant term is zero, so the origin also obeys the identity. The
component requires a source and its unchanged full inverse-zero partner.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'research'/p) for p in ('lead','space')]
from reopen_native_support import F
from inverse_phase27 import _view_pair
from tower_inverse import apply_inplace_linear,rows_from_columns
NOTICE=Path(__file__).read_text().splitlines()[0][2:]

LINEAR=3837831
PAIRS=((6074604,6210627),(6884208,8287970),(3611264,3556456),
       (1067776,7503968),(7489024,5487680),(2316288,4781056),
       (1597440,6737920),(3571712,5980160),(4456448,2686976),
       (3670016,2228224))


def _scale(builder,word,coefficient):
    columns=tuple(F.mul(coefficient,1<<k) for k in range(12))
    apply_inplace_linear(builder,word,rows_from_columns(columns))


def _restore_zero(builder,partial_source,reciprocal):
    signals=[*reciprocal,*partial_source[1:]];target=partial_source[0]
    for left,right in PAIRS:
        view,undo=_view_pair(builder,signals,left,right)
        builder.ccx(view[0],view[1],target)
        apply_inplace_linear(builder,view,undo)
    for j,signal in enumerate(signals):
        if LINEAR>>j&1:builder.cx(signal,target)


def restore(builder,partial_source,reciprocal,index=0):
    assert len(partial_source)==len(reciprocal)==12 and 0<=index<12
    assert len(set([*partial_source,*reciprocal]))==24
    if index==0:return _restore_zero(builder,partial_source,reciprocal)
    direction=1<<index;inverse_direction=F.invert(direction)
    _scale(builder,partial_source,inverse_direction)
    _scale(builder,reciprocal,direction)
    # Original partial_source[index]=0. In the divided source, this
    # constraint is u0=sum_{j>0} bit_index(direction*e_j)*u_j.
    for j in range(1,12):
        if F.mul(direction,1<<j)>>index&1:builder.cx(partial_source[j],partial_source[0])
    _restore_zero(builder,partial_source,reciprocal)
    # Do not undo the constraint shear: completion has made this the full
    # normalized source. Multiplying by direction restores the desired word.
    _scale(builder,partial_source,direction)
    _scale(builder,reciprocal,inverse_direction)


def install_key(key):
    import reopen_scalar_seed_coordinate35_loan as Seed
    old=Seed.closing
    def closing(builder,scale,head,record):
        previous=Seed.Coordinate.coordinate
        def coordinate(b,reciprocal,target,index):
            assert target==scale[index]
            restore(b,scale,reciprocal,index)
        Seed.Coordinate.coordinate=coordinate
        try:return old(builder,scale,head,record)
        finally:Seed.Coordinate.coordinate=previous
    key.P.Base.Scalar.emit_closing=closing
