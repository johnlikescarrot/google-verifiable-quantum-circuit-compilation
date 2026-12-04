#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Research provider: choose the better full-mode gauge at pivots70 and69.

Unverified until its separate algebra/native and complete-decoder gates pass.
Every family decision is classical. A single virtual pivot scan cell remains.
"""
from pathlib import Path
from functools import cache
import sorting_selector as Sort

Old=Sort.Old
F=Old.F
km=Sort.adaptive_pool.km
NOTICE=Path(__file__).read_text().splitlines()[1][2:]


class _CleanCellBuilder:
    """Preserve the inherited cell channel, retiring private classical bits0.

    The inherited parity selector frees its copied classical choices and
    native del_and frees its fair HMR outcomes without zeroing them. This
    wrapper clears only that private cell workspace after its final use.
    Its explicit del_and is exactly the documented HMR plus controlled-CZ
    channel, followed by a classical store. No quantum gate cost is added.
    """
    def __init__(self,builder):self.builder=builder

    def __getattr__(self,name):return getattr(self.builder,name)

    def free(self,register):
        wires=[register] if isinstance(register,(km.q,km.b)) else list(register)
        if wires and all(isinstance(wire,km.b) for wire in wires):
            self.builder.bit_store(km.array(wires),False)
        self.builder.free(register)

    def del_and(self,left,right,target):
        assert all(isinstance(wire,km.q) for wire in (left,right,target))
        mask=self.builder.alloc_bits(1)
        self.builder.hmr(target,mask[0])
        self.builder.ccz(left,right,mask[0])
        self.builder.bit_store(mask,False)
        self.builder.free(mask)


def clean_point_cell(builder,*arguments):
    return Old.OriginalScan.point_cell(_CleanCellBuilder(builder),*arguments)


@cache
def geometry():
    spec=dict(Old.geometry())
    polynomial=[0,1]
    for root in range(1,71):
        if root==69:continue
        following=[0]*(len(polynomial)+1)
        for i,value in enumerate(polynomial):
            following[i]^=F.mul(value,root);following[i+1]^=value
        polynomial=following
    values=tuple(Old.OriginalScan.evaluate(polynomial,x) for x in spec['plan'].points)
    assert len(polynomial)==71 and polynomial[0]==0
    assert all((value==0)==(x in set(range(1,71))-{69}) for value,x in zip(values,spec['plan'].points))
    ratios={i:F.mul(spec['values'][i],F.invert(values[i])) for i in spec['residual_indices']}
    assert len(set(ratios.values()))==4025 and all(ratios.values())
    spec.update(alternate_coefficients=tuple(polynomial[1:]),alternate_values=values,
                alternate_pivot_index=spec['plan'].points.index(69),residual_ratios=ratios)
    return spec


def mode_with_count(builder,words,ratios=None,*,stage=lambda _:None,label='primary'):
    assert len(words)==4025 and all(len(word)==12 for word in words)
    wires=[bit for word in words for bit in word]
    assert all(isinstance(bit,km.b) for bit in wires) and len(set(wires))==len(wires)
    if ratios is not None:assert len(ratios)==4025 and all(ratios)
    code=Old.Classical(builder)
    buffer=builder.alloc_bits(13*4096);work=builder.alloc_bits(4)
    running=builder.alloc_bits(12);best=builder.alloc_bits(12);chosen=builder.alloc_bits(12)
    for register in (buffer,work,running,best,chosen):code.store(register,False)
    copies=[buffer[13*i:13*(i+1)] for i in range(4096)]
    normalization=0
    for i,(source,target) in enumerate(zip(words,copies)):
        for a,b in zip(source,target):code.cx(a,b)
        if ratios is not None:normalization+=Old.scale_mask(builder,target[:12],ratios[i])
    for word in copies[4026:]:code.store(word[12],True)
    comparisons=0
    for left,right,ascending in Sort.bitonic_pairs(4096):
        Sort.compare_exchange(code,copies[left],copies[right],work[0],work[1],ascending)
        comparisons+=1
    assert comparisons==159744
    Sort.choose_sorted_mode(code,copies,4026,running,best,chosen,work)
    for register in (buffer,work,running):
        code.store(register,False);builder.free(register)
    ledger=dict(family=label,compare_exchanges=comparisons,classical_instructions=code.instructions,
                copy_normalization_instructions=normalization,returned_classical_bits=24,
                quantum_operations=0,original_masks_read_only=True)
    stage(dict(stage='two_pivot_full_mode',**ledger))
    return chosen,best,ledger


def virtual_pivot_cell(builder,D_primary,K_primary,D_alternative,K_alternative,
                       mask,family,ladder,factor_primary,factor_alternative):
    """One existing11T cell, classically routed to either physical pivot."""
    assert factor_primary and factor_alternative
    ratio=F.mul(factor_alternative,F.invert(factor_primary));scaling=0
    builder.push_condition(family)
    builder.swap(D_primary,D_alternative);builder.swap(K_primary,K_alternative)
    builder.pop_condition()
    scaling+=Old.scale_mask(builder,mask,factor_primary)
    builder.push_condition(family);scaling+=Old.scale_mask(builder,mask,ratio);builder.pop_condition()
    clean_point_cell(builder,D_primary,K_primary,mask,ladder)
    builder.push_condition(family);scaling+=Old.scale_mask(builder,mask,ratio,inverse=True);builder.pop_condition()
    scaling+=Old.scale_mask(builder,mask,factor_primary,inverse=True)
    builder.push_condition(family)
    builder.swap(K_primary,K_alternative);builder.swap(D_primary,D_alternative)
    builder.pop_condition()
    return scaling


class Provider(Sort.Provider):
    def __init__(self):
        super().__init__()
        self.SELECTOR_PEAK_BITS=53312
        self.__name__='own_two_pivot_true_mode'

    def geometry(self):return geometry()

    def select_family(self,builder,words,*,stage=lambda _:None):
        spec=self.geometry()
        primary,count_a,ledger_a=mode_with_count(builder,words,stage=stage,label='pivot70')
        ratios=[spec['residual_ratios'][i] for i in spec['residual_indices']]
        alternative,count_b,ledger_b=mode_with_count(builder,words,ratios,stage=stage,label='pivot69')
        code=Old.Classical(builder)
        family=builder.alloc_bits(1);different=builder.alloc_bits(1)
        Sort.greater(code,count_b,count_a,family[0],different[0])
        code.push(family[0]);code.store(primary,False)
        for source,target in zip(alternative,primary):code.cx(source,target)
        code.pop()
        for register in (alternative,count_a,count_b,different):
            code.store(register,False);builder.free(register)
        ledger=dict(notice=NOTICE,candidate_count=4096,label_bits=12,cap=None,
                    gauge_families=2,pivot_choices=[70,69],strict_family_ties_keep_primary=True,
                    exact_true_maximum=True,zero_first_strict_tie_policy=True,
                    mode_ledgers=[ledger_a,ledger_b],family_comparison_instructions=code.instructions,
                    maximum_additional_classical_bits=self.SELECTOR_PEAK_BITS,
                    remaining_classical_bits=13,additional_qubits=0,static_T=0)
        return primary,family,ledger

    def open_transport(self,builder,masks,*,stage=lambda _:None):
        Old._masks_contract(masks)
        entry=builder.num_allocated_qubits;spec=self.geometry()
        count=sum(Old.scale_mask(builder,masks[i],spec['inverses'][i]) for i in spec['residual_indices'])
        pivot,family,ledger=self.select_family(builder,[masks[i] for i in spec['residual_indices']],stage=stage)
        builder.push_condition(family[0])
        alternate_count=sum(Old.scale_mask(builder,masks[i],spec['residual_ratios'][i]) for i in spec['residual_indices'])
        builder.pop_condition()
        for i in spec['residual_indices']:
            builder.cx(pivot,masks[i])
        assert builder.num_allocated_qubits==entry
        record=Old.Record(id(builder),tuple(tuple(word) for word in masks),pivot,ledger,count,entry)
        record.family=family;record.alternate_normalization_instructions=alternate_count
        return record

    def compensate(self,builder,syndromes,masks,record):
        Old._check_record(builder,masks,record);Old._syndromes_contract(syndromes)
        assert not record.compensated
        spec=self.geometry();count=0
        for alternate in (False,True):
            coefficients=spec['coefficients'] if not alternate else tuple(a^b for a,b in zip(spec['coefficients'],spec['alternate_coefficients']))
            if alternate:builder.push_condition(record.family[0])
            for scalar,syndrome in zip(coefficients,syndromes):
                for output in range(12):
                    column=F.mul(scalar,1<<output)
                    for source in range(12):
                        if column>>source&1:builder.cz(record.pivot[source],syndrome[output]);count+=1
            if alternate:builder.pop_condition()
        record.compensated=True;record.compensation_instructions=count
        return count

    def _close_transport(self,builder,masks,record):
        Old._check_record(builder,masks,record);spec=self.geometry()
        entry=builder.num_allocated_qubits
        for i in spec['residual_indices']:builder.cx(record.pivot,masks[i])
        builder.push_condition(record.family[0])
        alternate_count=sum(Old.scale_mask(builder,masks[i],spec['residual_ratios'][i],inverse=True) for i in spec['residual_indices'])
        builder.pop_condition()
        count=sum(Old.scale_mask(builder,masks[i],spec['inverses'][i],inverse=True) for i in spec['residual_indices'])
        assert count==record.normalization_instructions
        assert alternate_count==record.alternate_normalization_instructions
        builder.bit_store(record.pivot,False);builder.free(record.pivot)
        builder.bit_store(record.family,False);builder.free(record.family)
        record.closed=True
        assert builder.num_allocated_qubits==entry
        return dict(normalization_instructions=count,alternate_normalization_instructions=alternate_count,
                    shift_instructions=12*4025,pivot_and_family_reset_bits=13,
                    all_owned_classical_bits_retired_zero=True)

    def emit_scan(self,builder,D,K,masks,record,*,start_index=0,positions=4095,stage=lambda _:None):
        Old._check_record(builder,masks,record)
        assert start_index==0 and positions==4095,'This research provider implements the complete scan ABI only.'
        assert len(D)==36 and len(K)==35 and all(len(word)==12 for word in (*D,*K))
        scan=Old.OriginalScan;fft=scan.fft_geometry();spec=self.geometry()
        U,M=scan.geometry()['U'],scan.Finish.geometry()['M']
        entry=builder.num_allocated_qubits;ladder=builder.alloc_qubits(10)
        scan.emit_basis(builder,D);scan.emit_basis(builder,K)
        active=covered=cosets=scaling=0
        for coset in fft['cosets']:
            points=[(offset,coset^offset,fft['log'][coset^offset]) for offset in range(32) if coset^offset]
            if not points:continue
            cosets+=1;scan.emit_coset_view(builder,D,coset);scan.emit_coset_view(builder,K,coset)
            for offset,point,index in points:
                covered+=1
                if point in spec['fixed_points']:continue
                pivot=index==spec['pivot_index']
                mask=record.pivot if pivot else masks[index]
                divisor=F.mul(point,F.mul(scan.evaluate(U,point),scan.evaluate(M,point)))
                assert divisor and spec['values'][index]
                factor=F.mul(spec['values'][index],F.invert(divisor))
                if pivot:
                    assert point==70 and coset==64 and offset==6
                    other=spec['alternate_pivot_index'];other_divisor=F.mul(69,F.mul(scan.evaluate(U,69),scan.evaluate(M,69)))
                    assert other_divisor and spec['alternate_values'][other]
                    other_factor=F.mul(spec['alternate_values'][other],F.invert(other_divisor))
                    scaling+=virtual_pivot_cell(builder,D[6],K[6],D[5],K[5],mask,
                                                record.family[0],ladder,factor,other_factor)
                    active+=1
                    continue
                ratio=F.invert(spec['residual_ratios'][index])
                scaling+=Old.scale_mask(builder,mask,factor)
                builder.push_condition(record.family[0]);scaling+=Old.scale_mask(builder,mask,ratio);builder.pop_condition()
                clean_point_cell(builder,D[offset],K[offset],mask,ladder)
                builder.push_condition(record.family[0]);scaling+=Old.scale_mask(builder,mask,ratio,inverse=True);builder.pop_condition()
                scaling+=Old.scale_mask(builder,mask,factor,inverse=True)
                active+=1
            scan.emit_coset_view(builder,K,coset,inverse=True);scan.emit_coset_view(builder,D,coset,inverse=True)
            stage(dict(stage='two_pivot_scan',cosets=cosets,public_positions=covered,point_tests=active))
        assert active==4026 and covered==4095
        scan.emit_basis(builder,K,inverse=True);scan.emit_basis(builder,D,inverse=True);builder.free(ladder)
        assert builder.num_allocated_qubits==entry
        record.scans+=1
        return dict(physical_positions=positions,point_tests=active,full_cycle=True,static_T=11*active,
                    actual_T_law='11*(4026-max(full_mode_G70,full_mode_G69))',
                    classical_mask_scaling_instructions=scaling,quantum_helpers=10,
                    additional_adaptive_qubits=0,admitted_domain_change=False,native_checked=False)


def install(pipeline):
    assert pipeline.Adaptive.LABELS==4096
    provider=Provider()
    assert provider.OriginalScan is pipeline.NewScan and provider.OriginalMasks is pipeline.P.Masks
    pipeline.Adaptive=provider
    return provider
