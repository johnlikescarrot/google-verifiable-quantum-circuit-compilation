#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own all-label classical mode selector for the unchanged mask gauge.

Copy4025 residual labels and a virtual zero, pad with a larger sentinel,
sort classically, and choose the smallest label with a maximum true count.
The public masks are read only; every private classical register is cleared.
"""
from pathlib import Path
import adaptive_pool

Old = adaptive_pool.Old
NOTICE = Path(__file__).read_text().splitlines()[1][2:]


def greater(code, left, right, result, different):
    """Unsigned comparison with one overwrite at each differing higher bit."""
    assert len(left) == len(right)
    code.store(result, False)
    code.store(different, False)
    for a,b in zip(left,right):
        code.cx(a,different)
        code.cx(b,different)
        code.push(different)
        code.store(result,False)
        code.cx(a,result)
        code.pop()
        code.store(different,False)


def equal(code, left, right, result, different):
    assert len(left) == len(right)
    code.store(result,True)
    code.store(different,False)
    for a,b in zip(left,right):
        code.cx(a,different)
        code.cx(b,different)
        code.store(result,False,control=different)
        code.store(different,False)


def compare_exchange(code, left, right, flag, different, ascending=True):
    greater(code,left if ascending else right,right if ascending else left,flag,different)
    code.push(flag)
    for a,b in zip(left,right):
        code.cx(a,b)
        code.cx(b,a)
        code.cx(a,b)
    code.pop()


def bitonic_pairs(size):
    assert size > 0 and size & (size-1) == 0
    block = 2
    while block <= size:
        distance = block//2
        while distance:
            for left in range(size):
                right = left ^ distance
                if right > left:
                    yield left,right,not bool(left & block)
            distance //= 2
        block *= 2


def increment(code, counter, carry):
    """Classical in-place increment modulo2^width; no persistent carry."""
    code.store(carry,True)
    for bit in counter:
        code.cx(carry,bit)
        code.store(carry,False,control=bit)
    code.store(carry,False)


def choose_sorted_mode(code, words, count, running, best, label, work):
    flag,different,match,carry = work
    assert count <= len(words) and count < 1 << len(running)
    assert len(best) == len(running) and len(words[0]) >= len(label)
    for ordinal,word in enumerate(words[:count]):
        if ordinal:
            equal(code,words[ordinal-1],word,match,different)
            code.cx(True,match)
            code.push(match)
            code.store(running,False)
            code.pop()
            code.cx(True,match)
        increment(code,running,carry)
        greater(code,running,best,flag,different)
        code.push(flag)
        code.store(best,False)
        code.store(label,False)
        for source,target in zip(running,best):
            code.cx(source,target)
        for source,target in zip(word,label):
            code.cx(source,target)
        code.pop()


class Provider(adaptive_pool.Provider):
    def __init__(self):
        super().__init__(128)
        self.LABELS = 4096
        self.LABEL_BITS = 12
        self.CAP = None
        self.SELECTOR_PEAK_BITS = 4096*13+4+12+12+12
        self.__name__ = 'own_full_alphabet_true_mode_sort'

    def select(self,builder,words,*,stage=lambda _:None):
        assert len(words) == 4025 and all(len(word) == 12 for word in words)
        wires = [bit for word in words for bit in word]
        assert all(isinstance(bit,adaptive_pool.km.b) for bit in wires)
        assert len(set(wires)) == len(wires)
        entry_q = builder.num_allocated_qubits
        code = Old.Classical(builder)
        buffer = builder.alloc_bits(13*4096)
        work = builder.alloc_bits(4)
        running = builder.alloc_bits(12)
        best = builder.alloc_bits(12)
        label = builder.alloc_bits(12)
        for register in (buffer,work,running,best,label):
            code.store(register,False)
        copies = [buffer[13*i:13*(i+1)] for i in range(4096)]
        for source,target in zip(words,copies):
            for a,b in zip(source,target):
                code.cx(a,b)
        # Position4025 is the virtual zero; the last70 keys are4096.
        for word in copies[4026:]:
            code.store(word[12],True)
        sort_begin = code.instructions
        comparisons = 0
        for left,right,ascending in bitonic_pairs(4096):
            compare_exchange(code,copies[left],copies[right],work[0],work[1],ascending)
            comparisons += 1
        assert comparisons == 159744
        sort_instructions = code.instructions-sort_begin
        assert sort_instructions == comparisons*134
        stage(dict(stage='full_mode_classical_sort',compare_exchanges=comparisons,
                   classical_instructions=sort_instructions))
        mode_begin = code.instructions
        choose_sorted_mode(code,copies,4026,running,best,label,work)
        mode_instructions = code.instructions-mode_begin
        for register in (buffer,work,running,best):
            code.store(register,False)
            builder.free(register)
        assert builder.num_allocated_qubits == entry_q
        return label,dict(notice=NOTICE,candidate_count=4096,label_bits=12,cap=None,
            exact_true_maximum=True,zero_first_strict_tie_policy=True,
            copied_residuals=4025,fixed_virtual_zero=1,sentinels=70,sorted_word_bits=13,
            compare_exchanges=comparisons,sort_instructions=sort_instructions,
            mode_instructions=mode_instructions,total_selector_instructions=code.instructions,
            maximum_additional_classical_bits=self.SELECTOR_PEAK_BITS,
            remaining_classical_bits=12,additional_qubits=0,static_T=0,
            original_masks_read_only=True,all_nonlabel_private_bits_cleared=True)

    def emit_scan(self,builder,D,K,masks,record,**kwargs):
        result = Old.emit_scan(builder,D,K,masks,record,**kwargs)
        result.update(expected_gain_certificate='own bounded-EGF exact true-mode expectation',
                      adaptive_candidates=4096,adaptive_count_cap=None)
        return result


def install(pipeline):
    assert pipeline.Adaptive.LABELS == 128
    provider = Provider()
    assert provider.OriginalScan is pipeline.NewScan
    assert provider.OriginalMasks is pipeline.P.Masks
    pipeline.Adaptive = provider
    return provider
