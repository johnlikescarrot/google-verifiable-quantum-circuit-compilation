#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own larger classical candidate pool for the existing exact mask gauge.

The selected label is a purely classical function of the masks. The existing
gauge polynomial, field convention, quantum scan and CAP=7 remain identical.
Strict comparisons retain the old 64 candidates before the extra labels.
"""
from pathlib import Path
import adaptive_gauge64 as Old
import kickmix as km

NOTICE = Path(__file__).read_text().splitlines()[1][2:]


def emit_decoder(code, word, decoder, label_bits):
    """Known-zero tree to one-hot eligible label; input word is preserved."""
    code.store(decoder[0], True)
    for high in word[label_bits:]:
        code.store(decoder[0], False, control=high)
    for depth in range(label_bits):
        for parent in range((1 << depth)-1, (1 << (depth+1))-1):
            left, right = 2*parent+1, 2*parent+2
            code.and_into_zero(decoder[parent], word[label_bits-1-depth], decoder[right])
            code.cx(decoder[parent], decoder[left])
            code.cx(decoder[right], decoder[left])


def replace_if_larger(code, counter, best, label, candidate, comparison, label_bits):
    """Strict unsigned three-bit comparison; keep earlier labels on ties."""
    equal, greater, different = comparison
    code.store(equal, True)
    code.store(greater, False)
    code.store(different, False)
    for bit in (2, 1, 0):
        code.cx(counter[bit], different)
        code.cx(best[bit], different)
        code.cx(True, best[bit])
        code.push(equal)
        code.push(counter[bit])
        code.store(greater, True, control=best[bit])
        code.pop()
        code.pop()
        code.cx(True, best[bit])
        code.store(equal, False, control=different)
        code.store(different, False)
    code.push(greater)
    code.store(best, False)
    for source, target in zip(counter, best):
        code.cx(source, target)
    for bit in range(label_bits):
        code.store(label[bit], bool(candidate >> bit & 1))
    code.pop()
    code.store(equal, False)
    code.store(greater, False)


class Provider:
    def __init__(self, labels=128):
        assert labels in (64, 128, 256)
        assert Old.CAP == 7 and Old.BITS == 12 and Old.RESIDUALS == 4025
        self.LABELS = labels
        self.LABEL_BITS = labels.bit_length()-1
        self.SELECTOR_PEAK_BITS = 5*labels+2
        self.CAP = 7
        self.OriginalScan = Old.OriginalScan
        self.OriginalMasks = Old.OriginalMasks
        self.__name__ = f'own_adaptive_pool{labels}_cap7'

    def geometry(self):
        return Old.geometry()

    def select(self, builder, words, *, stage=lambda _: None):
        labels, label_bits = self.LABELS, self.LABEL_BITS
        assert len(words) == Old.RESIDUALS and all(len(word) == 12 for word in words)
        wires = [bit for word in words for bit in word]
        assert all(isinstance(bit, km.b) for bit in wires) and len(wires) == len(set(wires))
        entry_q = builder.num_allocated_qubits
        code = Old.Classical(builder)
        counters = builder.alloc_bits(3*labels)
        decoder = builder.alloc_bits(2*labels-1)
        work = builder.alloc_bits(3)
        code.store(counters, False)
        code.store(counters[0], True)  # Virtual pivot gives label zero one vote.
        code.store(decoder[1:], False)
        code.store(work, False)
        assert code.instructions == self.SELECTOR_PEAK_BITS
        begin = code.instructions
        for ordinal, word in enumerate(words):
            emit_decoder(code, word, decoder, label_bits)
            for candidate in range(labels):
                Old._increment_saturated(code, counters[3*candidate:3*candidate+3],
                                         decoder[labels-1+candidate], work)
            code.store(decoder, False)
            if (ordinal+1) % 256 == 0:
                stage(dict(stage=f'adaptive{labels}_histogram', words=ordinal+1,
                           classical_instructions=code.instructions-begin))
        per_word = 25*labels+7-label_bits
        histogram = code.instructions-begin
        assert histogram == Old.RESIDUALS*per_word
        builder.free(decoder)
        best = work
        label = builder.alloc_bits(12)
        comparison = builder.alloc_bits(3)
        code.store(label, False)
        for source, target in zip(counters[:3], best):
            code.cx(source, target)
        for candidate in range(1, labels):
            replace_if_larger(code, counters[3*candidate:3*candidate+3],
                              best, label, candidate, comparison, label_bits)
        builder.free(comparison)
        code.store(counters, False)
        code.store(best, False)
        builder.free(counters)
        builder.free(best)
        overhead = self.SELECTOR_PEAK_BITS + 15 + (labels-1)*(46+label_bits) + 3*labels + 3
        assert code.instructions == histogram+overhead
        assert builder.num_allocated_qubits == entry_q
        return label, dict(notice=NOTICE, candidate_count=labels, label_bits=label_bits,
                          cap=7, histogram_instructions=histogram,
                          histogram_instructions_per_word=per_word,
                          initialize_select_retire_instructions=overhead,
                          total_selector_instructions=code.instructions,
                          maximum_additional_classical_bits=self.SELECTOR_PEAK_BITS,
                          remaining_classical_bits=12, additional_qubits=0, static_T=0,
                          zero_first_strict_tie_policy=True)

    def open_transport(self, builder, masks, *, stage=lambda _: None):
        Old._masks_contract(masks)
        entry_q = builder.num_allocated_qubits
        spec = self.geometry()
        count = sum(Old.scale_mask(builder, masks[index], spec['inverses'][index])
                    for index in spec['residual_indices'])
        label, ledger = self.select(builder, [masks[index] for index in spec['residual_indices']],
                                    stage=stage)
        for index in spec['residual_indices']:
            for bit in range(self.LABEL_BITS):
                builder.cx(label[bit], masks[index][bit])
        assert builder.num_allocated_qubits == entry_q
        return Old.Record(id(builder), tuple(tuple(word) for word in masks), label,
                          ledger, count, entry_q)

    def compensate(self, builder, syndromes, masks, record):
        Old._check_record(builder, masks, record)
        Old._syndromes_contract(syndromes)
        assert not record.compensated
        count = 0
        for scalar, syndrome in zip(self.geometry()['coefficients'], syndromes):
            for output in range(12):
                column = Old.F.mul(scalar, 1 << output)
                for source in range(self.LABEL_BITS):
                    if column >> source & 1:
                        builder.cz(record.pivot[source], syndrome[output])
                        count += 1
        record.compensation_instructions = count
        record.compensated = True
        return count

    def _close_transport(self, builder, masks, record):
        Old._check_record(builder, masks, record)
        spec = self.geometry()
        entry_q = builder.num_allocated_qubits
        for index in spec['residual_indices']:
            for bit in range(self.LABEL_BITS):
                builder.cx(record.pivot[bit], masks[index][bit])
        count = sum(Old.scale_mask(builder, masks[index], spec['inverses'][index], inverse=True)
                    for index in spec['residual_indices'])
        assert count == record.normalization_instructions
        builder.bit_store(record.pivot, False)
        builder.free(record.pivot)
        record.closed = True
        assert builder.num_allocated_qubits == entry_q
        return dict(normalization_instructions=count,
                    shift_instructions=self.LABEL_BITS*Old.RESIDUALS,
                    pivot_reset_instructions=12,
                    all_owned_classical_bits_retired_zero=True)

    def close_transport(self, builder, masks, record):
        Old._check_record(builder, masks, record, kind='transport')
        return self._close_transport(builder, masks, record)

    def open_gauge(self, builder, syndromes, masks, *, stage=lambda _: None):
        Old._masks_contract(masks)
        Old._syndromes_contract(syndromes)
        self.OriginalMasks.open_gauge(builder, syndromes, masks, self.geometry()['plan'], stage=stage)
        record = self.open_transport(builder, masks, stage=stage)
        record.kind = 'gauge'
        self.compensate(builder, syndromes, masks, record)
        return record

    def close_gauge(self, builder, masks, record, *, stage=lambda _: None):
        Old._check_record(builder, masks, record, kind='gauge')
        assert record.compensated
        receipt = self._close_transport(builder, masks, record)
        self.OriginalMasks.close_gauge(builder, masks, self.geometry()['plan'], stage=stage)
        assert builder.num_allocated_qubits == record.entry_qubits
        return receipt

    def emit_scan(self, builder, D, K, masks, record, **kwargs):
        result = Old.emit_scan(builder, D, K, masks, record, **kwargs)
        result.update(expected_gain_certificate=f'own adaptive candidate pool {self.LABELS}, cap 7',
                      adaptive_candidates=self.LABELS)
        return result


def install(pipeline, labels=128):
    provider = Provider(labels)
    assert pipeline.Adaptive is Old
    assert provider.OriginalScan is pipeline.NewScan
    assert provider.OriginalMasks is pipeline.P.Masks
    pipeline.Adaptive = provider
    return provider
