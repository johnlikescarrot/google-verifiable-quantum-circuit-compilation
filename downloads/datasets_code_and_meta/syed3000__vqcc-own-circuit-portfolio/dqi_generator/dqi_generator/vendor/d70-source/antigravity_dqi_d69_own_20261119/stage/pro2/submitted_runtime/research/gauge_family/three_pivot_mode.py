#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Uninstalled three-pivot provider with smaller exact classical selectors.

Use pivots70,69,68 in that order, retain the oldest family on equal true
counts, and route the same single virtual point cell within coset64.
The selector uses the inherited comparison and the proved ascending
12-bit real-key network. Component and complete-candidate gates are separate.
"""
from functools import cache
from pathlib import Path
import compact_mode as Compact
import sorting_selector as Sort
import two_pivot_mode as Two

Old = Sort.Old
F = Old.F
km = Sort.adaptive_pool.km
NOTICE = Path(__file__).read_text().splitlines()[1][2:]
PIVOTS = (70, 69, 68)


@cache
def geometry():
    spec = dict(Old.geometry())
    families = []
    for pivot in PIVOTS:
        polynomial = [0, 1]
        for root in range(1, 71):
            if root == pivot:
                continue
            following = [0]*(len(polynomial)+1)
            for i, value in enumerate(polynomial):
                following[i] ^= F.mul(value, root)
                following[i+1] ^= value
            polynomial = following
        values = tuple(Old.OriginalScan.evaluate(polynomial, x) for x in spec['plan'].points)
        assert len(polynomial) == 71 and polynomial[0] == 0
        roots = set(range(1, 71))-{pivot}
        assert all((value == 0) == (x in roots) for value, x in zip(values, spec['plan'].points))
        ratios = {i: F.mul(spec['values'][i], F.invert(values[i]))
                  for i in spec['residual_indices']}
        assert all(ratios.values())
        if pivot == 70:
            assert tuple(polynomial[1:]) == spec['coefficients'] and values == spec['values']
            assert set(ratios.values()) == {1}
        else:
            assert len(set(ratios.values())) == 4025
        families.append(dict(pivot=pivot, coefficients=tuple(polynomial[1:]), values=values,
                             pivot_index=spec['plan'].points.index(pivot), residual_ratios=ratios))
    assert families[1]['coefficients'] == Two.geometry()['alternate_coefficients']
    assert families[1]['values'] == Two.geometry()['alternate_values']
    spec['families'] = tuple(families)
    return spec


def replace_if_larger(code, primary, count_a, alternative, count_b, family, ordinal, different):
    """Keep earlier families on ties; family is a one-hot alternative pair."""
    assert ordinal in (1, 2) and len(family) == 2
    assert len(primary) == len(alternative) == len(count_a) == len(count_b) == 12
    winner = family[ordinal-1]
    Sort.greater(code, count_b, count_a, winner, different)
    code.push(winner)
    if ordinal == 2:
        code.store(family[0], False)
    code.store(primary, False)
    code.store(count_a, False)
    for source, target in zip(alternative, primary):
        code.cx(source, target)
    for source, target in zip(count_b, count_a):
        code.cx(source, target)
    code.pop()


def virtual_pivot_cell(builder, D, K, mask, family, ladder, factors):
    """Route one unchanged11T cell to pivot70,69 or68 using classical flags."""
    assert len(D) == len(K) == 3 and len(family) == 2 and len(factors) == 3
    assert all(factors)
    ratios = tuple(F.mul(value, F.invert(factors[0])) for value in factors[1:])
    for ordinal, flag in enumerate(family, 1):
        builder.push_condition(flag)
        builder.swap(D[0], D[ordinal])
        builder.swap(K[0], K[ordinal])
        builder.pop_condition()
    scaling = Old.scale_mask(builder, mask, factors[0])
    for flag, ratio in zip(family, ratios):
        builder.push_condition(flag)
        scaling += Old.scale_mask(builder, mask, ratio)
        builder.pop_condition()
    Two.clean_point_cell(builder, D[0], K[0], mask, ladder)
    for flag, ratio in reversed(tuple(zip(family, ratios))):
        builder.push_condition(flag)
        scaling += Old.scale_mask(builder, mask, ratio, inverse=True)
        builder.pop_condition()
    scaling += Old.scale_mask(builder, mask, factors[0], inverse=True)
    for ordinal in (2, 1):
        builder.push_condition(family[ordinal-1])
        builder.swap(K[0], K[ordinal])
        builder.swap(D[0], D[ordinal])
        builder.pop_condition()
    return scaling


class Provider(Sort.Provider):
    def __init__(self):
        super().__init__()
        # A previous chosen label/count (24) and two family flags stay live
        # while one additional compact mode (48,352) is evaluated.
        self.SELECTOR_PEAK_BITS = Compact.SINGLE_MODE_PEAK_BITS+24+2
        self.__name__ = 'own_three_pivot_true_mode_compact_network'

    def geometry(self):
        return geometry()

    def select_family(self, builder, words, *, stage=lambda _: None):
        spec = self.geometry()
        primary, count_a, first = Compact.mode_with_count(
            builder, words, stage=stage, label='pivot70', compact_comparator=False)
        code = Old.Classical(builder)
        family = builder.alloc_bits(2)
        code.store(family, False)
        ledgers = [first]
        for ordinal in (1, 2):
            data = spec['families'][ordinal]
            ratios = [data['residual_ratios'][i] for i in spec['residual_indices']]
            alternative, count_b, ledger = Compact.mode_with_count(
                builder, words, ratios, stage=stage, label=f'pivot{data["pivot"]}',
                compact_comparator=False)
            ledgers.append(ledger)
            different = builder.alloc_bits(1)
            replace_if_larger(code, primary, count_a, alternative, count_b,
                              family, ordinal, different[0])
            for register in (alternative, count_b, different):
                code.store(register, False)
                builder.free(register)
        code.store(count_a, False)
        builder.free(count_a)
        ledger = dict(notice=NOTICE, candidate_count=4096, label_bits=12, cap=None,
                      gauge_families=3, pivot_choices=list(PIVOTS),
                      strict_family_ties_keep_oldest=True, family_encoding='one_hot_alternative_flags',
                      exact_true_maximum=True, zero_first_strict_label_tie_policy=True,
                      mode_ledgers=ledgers, family_comparison_instructions=code.instructions,
                      maximum_additional_classical_bits=self.SELECTOR_PEAK_BITS,
                      remaining_classical_bits=14, additional_qubits=0, static_T=0,
                      selector_comparison_style='inherited_seven_operation_scope')
        return primary, family, ledger

    def open_transport(self, builder, masks, *, stage=lambda _: None):
        Old._masks_contract(masks)
        entry = builder.num_allocated_qubits
        spec = self.geometry()
        count = sum(Old.scale_mask(builder, masks[i], spec['inverses'][i])
                    for i in spec['residual_indices'])
        pivot, family, ledger = self.select_family(
            builder, [masks[i] for i in spec['residual_indices']], stage=stage)
        alternate_counts = []
        for flag, data in zip(family, spec['families'][1:]):
            builder.push_condition(flag)
            alternate_counts.append(sum(Old.scale_mask(builder, masks[i], data['residual_ratios'][i])
                                        for i in spec['residual_indices']))
            builder.pop_condition()
        for i in spec['residual_indices']:
            builder.cx(pivot, masks[i])
        assert builder.num_allocated_qubits == entry
        record = Old.Record(id(builder), tuple(tuple(word) for word in masks), pivot, ledger, count, entry)
        record.family = family
        record.alternate_normalization_instructions = tuple(alternate_counts)
        return record

    def compensate(self, builder, syndromes, masks, record):
        Old._check_record(builder, masks, record)
        Old._syndromes_contract(syndromes)
        assert not record.compensated
        spec = self.geometry()
        count = 0
        for ordinal, data in enumerate(spec['families']):
            coefficients = data['coefficients'] if ordinal == 0 else tuple(
                a ^ b for a, b in zip(spec['coefficients'], data['coefficients']))
            if ordinal:
                builder.push_condition(record.family[ordinal-1])
            for scalar, syndrome in zip(coefficients, syndromes):
                for output in range(12):
                    column = F.mul(scalar, 1 << output)
                    for source in range(12):
                        if column >> source & 1:
                            builder.cz(record.pivot[source], syndrome[output])
                            count += 1
            if ordinal:
                builder.pop_condition()
        record.compensated = True
        record.compensation_instructions = count
        return count

    def _close_transport(self, builder, masks, record):
        Old._check_record(builder, masks, record)
        spec = self.geometry()
        entry = builder.num_allocated_qubits
        for i in spec['residual_indices']:
            builder.cx(record.pivot, masks[i])
        alternate_counts = [0, 0]
        for ordinal in (2, 1):
            data = spec['families'][ordinal]
            builder.push_condition(record.family[ordinal-1])
            alternate_counts[ordinal-1] = sum(
                Old.scale_mask(builder, masks[i], data['residual_ratios'][i], inverse=True)
                for i in spec['residual_indices'])
            builder.pop_condition()
        count = sum(Old.scale_mask(builder, masks[i], spec['inverses'][i], inverse=True)
                    for i in spec['residual_indices'])
        assert count == record.normalization_instructions
        assert tuple(alternate_counts) == record.alternate_normalization_instructions
        for register in (record.pivot, record.family):
            builder.bit_store(register, False)
            builder.free(register)
        record.closed = True
        assert builder.num_allocated_qubits == entry
        return dict(normalization_instructions=count,
                    alternate_normalization_instructions=alternate_counts,
                    shift_instructions=12*4025, pivot_and_family_reset_bits=14,
                    all_owned_classical_bits_retired_zero=True)

    def emit_scan(self, builder, D, K, masks, record, *, start_index=0, positions=4095,
                  stage=lambda _: None):
        Old._check_record(builder, masks, record)
        assert start_index == 0 and positions == 4095
        assert len(D) == 36 and len(K) == 35 and all(len(word) == 12 for word in (*D, *K))
        scan = Old.OriginalScan
        fft = scan.fft_geometry()
        spec = self.geometry()
        U, M = scan.geometry()['U'], scan.Finish.geometry()['M']
        entry = builder.num_allocated_qubits
        ladder = builder.alloc_qubits(10)
        scan.emit_basis(builder, D)
        scan.emit_basis(builder, K)
        active = covered = cosets = scaling = 0
        for coset in fft['cosets']:
            points = [(offset, coset ^ offset, fft['log'][coset ^ offset])
                      for offset in range(32) if coset ^ offset]
            if not points:
                continue
            cosets += 1
            scan.emit_coset_view(builder, D, coset)
            scan.emit_coset_view(builder, K, coset)
            for offset, point, index in points:
                covered += 1
                if point in spec['fixed_points']:
                    continue
                divisor = F.mul(point, F.mul(scan.evaluate(U, point), scan.evaluate(M, point)))
                assert divisor and spec['values'][index]
                factor = F.mul(spec['values'][index], F.invert(divisor))
                if index == spec['pivot_index']:
                    assert point == 70 and coset == 64 and offset == 6
                    factors = []
                    for data in spec['families']:
                        p = data['pivot']
                        div = F.mul(p, F.mul(scan.evaluate(U, p), scan.evaluate(M, p)))
                        assert div and data['values'][data['pivot_index']]
                        factors.append(F.mul(data['values'][data['pivot_index']], F.invert(div)))
                    scaling += virtual_pivot_cell(
                        builder, [D[p ^ 64] for p in PIVOTS], [K[p ^ 64] for p in PIVOTS],
                        record.pivot, record.family, ladder, factors)
                else:
                    mask = masks[index]
                    ratios = [F.invert(data['residual_ratios'][index]) for data in spec['families'][1:]]
                    scaling += Old.scale_mask(builder, mask, factor)
                    for flag, ratio in zip(record.family, ratios):
                        builder.push_condition(flag)
                        scaling += Old.scale_mask(builder, mask, ratio)
                        builder.pop_condition()
                    Two.clean_point_cell(builder, D[offset], K[offset], mask, ladder)
                    for flag, ratio in reversed(tuple(zip(record.family, ratios))):
                        builder.push_condition(flag)
                        scaling += Old.scale_mask(builder, mask, ratio, inverse=True)
                        builder.pop_condition()
                    scaling += Old.scale_mask(builder, mask, factor, inverse=True)
                active += 1
            scan.emit_coset_view(builder, K, coset, inverse=True)
            scan.emit_coset_view(builder, D, coset, inverse=True)
            stage(dict(stage='three_pivot_scan', cosets=cosets,
                       public_positions=covered, point_tests=active))
        assert active == 4026 and covered == 4095
        scan.emit_basis(builder, K, inverse=True)
        scan.emit_basis(builder, D, inverse=True)
        builder.free(ladder)
        assert builder.num_allocated_qubits == entry
        record.scans += 1
        return dict(physical_positions=positions, point_tests=active, full_cycle=True,
                    static_T=11*active,
                    actual_T_law='11*(4026-max(full_mode_G70,full_mode_G69,full_mode_G68))',
                    classical_mask_scaling_instructions=scaling, quantum_helpers=10,
                    additional_adaptive_qubits=0, admitted_domain_change=False, native_checked=False)


def install(pipeline):
    assert pipeline.Adaptive.LABELS == 4096
    provider = Provider()
    assert provider.OriginalScan is pipeline.NewScan and provider.OriginalMasks is pipeline.P.Masks
    pipeline.Adaptive = provider
    return provider
