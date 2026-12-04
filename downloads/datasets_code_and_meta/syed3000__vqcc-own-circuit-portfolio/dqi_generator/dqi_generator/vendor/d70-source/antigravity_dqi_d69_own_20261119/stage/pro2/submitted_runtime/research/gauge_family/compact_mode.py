#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Uninstalled successor selector: real 12-bit keys and ascending merges.

This is new research for a successor to V8. It does not modify or install
anything in the delivered/frozen V8 production chain.
"""
from pathlib import Path
import sorting_selector as Sort

Old = Sort.Old
km = Sort.adaptive_pool.km
NOTICE = Path(__file__).read_text().splitlines()[1][2:]
REAL_KEYS = 4026
WORD_BITS = 12
SINGLE_MODE_PEAK_BITS = REAL_KEYS*WORD_BITS + 4 + 3*12
REAL_COMPARISONS = 137025


def greater(code, left, right, result, different):
    """Exact lexicographic comparison, including arbitrary incoming work.

    At a bit with values a,b, update r to
    a XOR ((r XOR a) AND NOT(a XOR b)). Equal bits retain r; unequal
    bits overwrite it with a. Processing low to high gives the result
    of the highest differing bit. The conditional classical store costs
    one instruction and needs no extra condition scope.
    """
    assert len(left) == len(right)
    code.store(result, False)
    code.store(different, False)
    for a, b in zip(left, right):
        code.cx(a, different)
        code.cx(b, different)
        code.cx(a, result)
        code.store(result, False, control=different)
        code.cx(a, result)
        code.store(different, False)


def compare_exchange(code, left, right, flag, different):
    greater(code, left, right, flag, different)
    code.push(flag)
    for a, b in zip(left, right):
        code.cx(a, b)
        code.cx(b, a)
        code.cx(a, b)
    code.pop()


def _merge_pairs(first, count, stride):
    doubled = stride*2
    if doubled < count:
        yield from _merge_pairs(first, count, doubled)
        yield from _merge_pairs(first+stride, count, doubled)
        for left in range(first+stride, first+count-stride, doubled):
            yield left, left+stride
    else:
        yield first, first+stride


def _sort_pairs(first, count):
    if count > 1:
        half = count//2
        yield from _sort_pairs(first, half)
        yield from _sort_pairs(first+half, half)
        yield from _merge_pairs(first, count, 1)


def ascending_pairs(size):
    assert size > 0 and size & (size-1) == 0
    yield from _sort_pairs(0, size)


def real_pairs(count):
    """Delete only comparisons involving a fixed high-sentinel suffix.

    Every comparison is ascending and has left index smaller than right.
    Starting with all real keys before all high sentinels, that suffix
    never changes. Any comparison touching it is identity on real keys.
    No sentinel wires or thirteenth key bits need to be emitted.
    """
    assert count > 0
    size = 1 << (count-1).bit_length()
    for left, right in ascending_pairs(size):
        assert 0 <= left < right < size
        if right < count:
            yield left, right


def choose_sorted_mode(code, words, count, running, best, label, work):
    flag, different, match, carry = work
    assert count <= len(words) and count < 1 << len(running)
    assert len(best) == len(running) and len(words[0]) >= len(label)
    for ordinal, word in enumerate(words[:count]):
        if ordinal:
            Sort.equal(code, words[ordinal-1], word, match, different)
            code.cx(True, match)
            code.push(match)
            code.store(running, False)
            code.pop()
            code.cx(True, match)
        Sort.increment(code, running, carry)
        greater(code, running, best, flag, different)
        code.push(flag)
        code.store(best, False)
        code.store(label, False)
        for source, target in zip(running, best):
            code.cx(source, target)
        for source, target in zip(word, label):
            code.cx(source, target)
        code.pop()


def mode_with_count(builder, words, ratios=None, *, stage=lambda _: None, label='primary',
                    compact_comparator=True):
    assert len(words) == REAL_KEYS-1 and all(len(word) == WORD_BITS for word in words)
    wires = [bit for word in words for bit in word]
    assert all(isinstance(bit, km.b) for bit in wires) and len(set(wires)) == len(wires)
    if ratios is not None:
        assert len(ratios) == len(words) and all(ratios)
    entry_q = builder.num_allocated_qubits
    code = Old.Classical(builder)
    buffer = builder.alloc_bits(WORD_BITS*REAL_KEYS)
    work = builder.alloc_bits(4)
    running = builder.alloc_bits(12)
    best = builder.alloc_bits(12)
    chosen = builder.alloc_bits(12)
    for register in (buffer, work, running, best, chosen):
        code.store(register, False)
    copies = [buffer[WORD_BITS*i:WORD_BITS*(i+1)] for i in range(REAL_KEYS)]
    normalization = 0
    for i, (source, target) in enumerate(zip(words, copies)):
        for a, b in zip(source, target):
            code.cx(a, b)
        if ratios is not None:
            normalization += Old.scale_mask(builder, target, ratios[i])
    # The last real key is the fixed virtual zero, already initialized.
    sort_begin, comparisons = code.instructions, 0
    comparator = compare_exchange if compact_comparator else Sort.compare_exchange
    for left, right in real_pairs(REAL_KEYS):
        comparator(code, copies[left], copies[right], work[0], work[1])
        comparisons += 1
    assert comparisons == REAL_COMPARISONS
    assert code.instructions-sort_begin == REAL_COMPARISONS*(112 if compact_comparator else 124)
    chooser = choose_sorted_mode if compact_comparator else Sort.choose_sorted_mode
    chooser(code, copies, REAL_KEYS, running, best, chosen, work)
    for register in (buffer, work, running):
        code.store(register, False)
        builder.free(register)
    assert builder.num_allocated_qubits == entry_q
    assert code.instructions == (16361330 if compact_comparator else 18053942)
    ledger = dict(notice=NOTICE, family=label, compare_exchanges=comparisons,
        classical_instructions=code.instructions, copy_normalization_instructions=normalization,
        returned_classical_bits=24, quantum_operations=0, original_masks_read_only=True,
        real_keys=REAL_KEYS, stored_key_bits=WORD_BITS, materialized_sentinels=0,
        additional_single_mode_classical_peak=SINGLE_MODE_PEAK_BITS,
        comparison_style='six_operation_mux' if compact_comparator else 'inherited_seven_operation_scope',
        exact_true_mode=True, smallest_label_on_count_ties=True)
    stage(dict(stage='compact_full_mode', **ledger))
    return chosen, best, ledger
