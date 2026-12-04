# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Zero-safe0T source-coordinate erasure and10T restoration beside inv0.

Unlike an arbitrary-flag loan, this directly lends source[0].  Every other
source coordinate and the reciprocal must stay unchanged until restoration.
The source coordinate is clean between borrowed uses; source value reads
that include that coordinate are forbidden until restore().
"""
from contextlib import contextmanager
from dataclasses import dataclass
import kickmix as km
import reciprocal_pair_coordinate10 as Coordinate
from tower_inverse import apply_inplace_linear,xor_product,phase_product,kernel


@dataclass
class Record:
    builder_id:int
    source:tuple
    reciprocal:tuple
    temporary_live:bool=False
    restored:bool=False


def _signals(record):return [*record.reciprocal,*record.source[1:]]


def erase(b,source,reciprocal):
    """0T,0 helpers. Requires reciprocal=inv0(source), including source0."""
    assert len(source)==len(reciprocal)==12 and not(set(source)&set(reciprocal))
    record=Record(id(b),tuple(source),tuple(reciprocal))
    mask=b.alloc_bits(1);b.hmr(source[0],mask[0]);signals=_signals(record)
    for left,right in Coordinate.PAIRS:
        view,undo=Coordinate._view_pair(b,signals,left,right)
        b.ccz(mask[0],view[0],view[1]);apply_inplace_linear(b,view,undo)
    for j,signal in enumerate(signals):
        if Coordinate.LINEAR>>j&1:b.cz(mask[0],signal)
    b.free(mask)
    return record


@contextmanager
def temporary(b,record):
    """One12-bit temporary from11 helpers plus the clean source[0] wire."""
    assert record.builder_id==id(b) and not record.restored and not record.temporary_live
    record.temporary_live=True;extra=b.alloc_qubits(11)
    try:yield km.array([*extra,record.source[0]])
    finally:b.free(extra);record.temporary_live=False


def consume(b,record,word):
    """42T reciprocal scale; returned old-target mask is explicitly deferred."""
    assert len(word)==12 and not(set(word)&(set(record.source)|set(record.reciprocal)))
    with temporary(b,record) as target:
        xor_product(b,word,km.array(record.reciprocal),target)
        b.swap(word,target);mask=b.alloc_bits(12);b.hmr(target,mask)
    return mask


def restore(b,record):
    """10T,0 helpers; the source word returns exactly, even at source0."""
    assert record.builder_id==id(b) and not record.restored and not record.temporary_live
    signals=_signals(record);target=record.source[0]
    for left,right in Coordinate.PAIRS:
        view,undo=Coordinate._view_pair(b,signals,left,right)
        b.ccx(view[0],view[1],target);apply_inplace_linear(b,view,undo)
    for j,signal in enumerate(signals):
        if Coordinate.LINEAR>>j&1:b.cx(signal,target)
    record.restored=True


def pay_mask(b,record,word,mask):
    """0T; requires the target's immediate post-scale value, source restored."""
    assert record.builder_id==id(b) and record.restored
    phase_product(b,word,km.array(record.source),mask,kernel(12));b.free(mask)
