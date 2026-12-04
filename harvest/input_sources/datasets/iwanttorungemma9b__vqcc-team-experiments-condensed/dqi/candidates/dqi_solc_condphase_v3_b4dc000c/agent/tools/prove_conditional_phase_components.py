"""Exact component checks gating the emitted conditional-phase group."""
import collections
import datetime
import hashlib
import json
from pathlib import Path

from build_postprefix_reference import Builder,inverse_phase6,scalar_zero_phase
from build_prefix_fused_normalizer import phase_zero6_three_clean
from build_conditional_phase_group import guarded,phase_inverse6_classical6
from prove_native_scalar_return import anf_machine
from prove_g15_fixed_denominator import ZERO,ONE,mul
from low_workspace_inverse import ar

W=Path('out/work/reverse_arch/conditional_phase_groups')


def expected_inverse_phase(q,mask):
    truth=[];f=ar.field(6)
    for j in range(6):
        rows=[(f.invert(v)>>j)&1 for v in range(64)]
        for bit in range(6):
            for index in range(64):
                if index>>bit&1:rows[index]^=rows[index^(1<<bit)]
        polynomial=ZERO
        for index,value in enumerate(rows):
            if value:
                monomial=ONE
                for i in range(6):
                    if index>>i&1:monomial=mul(monomial,q[i])
                polynomial^=monomial
        truth.append(mul(mask[j],polynomial))
    result=ZERO
    for value in truth:result^=value
    return result


def check(name,function,size,clean_count,inverse=False):
    clean=[f'q{i}'for i in range(size,size+clean_count)]
    b=Builder(clean);b.nbits=0
    masks=b.alloc_bits(size if inverse else 1)
    function(b,[f'q{i}'for i in range(size)],masks if inverse else masks[0])
    raw=('\n'.join(b.lines)+'\n').encode();path=W/f'{name}.kmx';path.write_bytes(raw)
    initial=[frozenset([1<<(i+1)])for i in range(892)]
    for i in range(size,size+clean_count):initial[i]=ZERO
    if not inverse:
        for i in range(size):initial[i]^=ONE
    p=anf_machine(initial.copy(),path,1)
    mask_values=[p.fresh()for _ in masks]
    for token,value in zip(masks,mask_values):p.b[int(token[1:])]=value
    p.run()
    assert p.q==initial,'component changed data or scratch'
    assert all(p.b[int(token[1:])]==value for token,value in zip(masks,mask_values)),'input mask changed'
    if inverse:wanted=expected_inverse_phase(initial[:size],mask_values)
    else:
        wanted=mask_values[0]
        for value in initial[:size]:wanted=mul(wanted,ONE^value)
    assert p.phase==wanted,('component phase differs',name,len(p.phase^wanted))
    ops=collections.Counter(line.split()[0]for line in b.lines)
    return dict(name=name,status='EXACT_ALL_INPUTS_ALL_PRIVATE_OUTCOMES',
                quantum_inputs=size,classical_inputs=len(masks),HMR_outcomes=p.hmrs,
                all_data_and_scratch_restored=True,input_masks_preserved=True,
                phase_difference_monomials=0,raw_phase_monomials=len(p.phase),
                static_T=sum(ops[op]for op in ['CCX','CCZ','CSWAP']),
                clean_limit=clean_count,peak_clean=b.peak-(892-clean_count),
                literal_sha256=hashlib.sha256(raw).hexdigest())


def main():
    W.mkdir(exist_ok=True)
    rows=[]
    for name,function,size,clean,inverse in [
        ('old_inverse6_phase',inverse_phase6,6,6,True),
        ('new_inverse6_phase',phase_inverse6_classical6,6,5,True),
        ('old_zero6_phase',phase_zero6_three_clean,6,3,False),
        ('guarded_zero6_phase',guarded(phase_zero6_three_clean),6,3,False),
        ('old_zero12_phase',scalar_zero_phase,12,10,False),
        ('guarded_zero12_phase',guarded(scalar_zero_phase),12,10,False)]:
        rows.append(check(name,function,size,clean,inverse));print(json.dumps(rows[-1]),flush=True)
    result=dict(status='EXACT_COMPONENTS_GATE_CONDITIONAL_PHASE_GROUP_EMISSION',
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),rows=rows,
                use='These are the only semantic substitutions in build_conditional_phase_group.py relative to the already certified prefix_fused_v2 schedule. Each replacement restores all inputs/scratch, preserves incoming mask bits, and has no residual private-outcome phase on any input. Thus it composes in every named-register call.',
                expected_mean_saving_over_fused_v2='2*(9-6*63/64) + (10-5) + (3.5-2) =12.6875T/group for independent uniform private masks.',
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (W/'COMPONENT_COMPOSITION.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':main()
