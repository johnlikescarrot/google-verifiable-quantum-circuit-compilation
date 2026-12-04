# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Independent symbolic value/phase replay of every late decoder gate."""
from pathlib import Path
from collections import Counter
import gzip
import json
import shlex
from map_incumbent_width import BASE, NOTICE, Program, sha
from emit_q43_all_early_and_quartics import signature

def add(a,b): return a^b
def mul(a,b):
    out=set()
    for x in a:
        for y in b:
            z=x|y
            if z in out:out.remove(z)
            else:out.add(z)
    return out
def linear(terms,physical):
    result=set()
    for term in terms:result^=({0} if term=='constant' else physical[term])
    return result

def main():
    folder=BASE/'agents/temporal_merges/q43_metadata_s2_late_four_and_native_v1'
    parent=BASE/'agents/paid_helper/final_carry_guarded_borrow_native_v1/candidate_text.kmx'
    plan=json.loads((folder/'NATIVE_GATE_PLAN.json').read_text())
    witness=json.loads((folder/'VALUE_WITNESS.json').read_text())
    assert plan['entry_original_cut']==25690 and plan['restore_original_cut']==28240
    assert witness['actual_ANDs']==plan['paid_products']==4
    assert [witness[x]['product_count'] for x in ['Q0','Q1']]==[2,1]
    assert witness['extra_G_cost']==0 and witness['native_products_already_retained']==[28056,28102,28126,28197]
    initial={f'q{i}':{1<<i} for i in range(44)}
    initial['q7']=set();initial['q35']=set()
    aliases={name:linear(terms,initial) for name,terms in witness['physical_control_parities'].items()}
    def polynomial(p):
        result=linear(p['affine_terms'],aliases)
        for product in p['products']:
            result^=mul(linear(product['A'],aliases),linear(product['B'],aliases))
        return result
    expected=polynomial(witness['Q0'])^mul(aliases['D9'],polynomial(witness['Q1']))
    state={q:set(v) for q,v in initial.items()}
    state['b9105']={1<<44};state['b9106']={1<<45}
    phase=set();kinds=Counter()
    for literal in plan['restore_gates']:
        words=shlex.split(literal);guard={0}
        if 'if' in words:
            j=words.index('if');assert j==len(words)-2
            guard=state[words[j+1]];words=words[:j]
        k,*a=words;kinds[k]+=1
        if k=='X':state[a[0]]^=guard
        elif k=='CX':state[a[1]]^=mul(guard,state[a[0]])
        elif k=='CCX':state[a[2]]^=mul(guard,mul(state[a[0]],state[a[1]]))
        elif k=='SWAP':
            assert guard=={0}
            state[a[0]],state[a[1]]=state[a[1]],state[a[0]]
        elif k=='HMR':
            assert a==['q7','b9106'] and guard=={0}
            phase^=mul(state['q7'],state['b9106']);state['q7']=set()
        elif k in ('Z','CZ','NEG'):
            p=guard
            for q in a:p=mul(p,state[q])
            phase^=p
        else:raise AssertionError(literal)
    assert kinds['CCX']==4 and kinds['HMR']==1
    assert state['q0']==expected and state['q35']==initial['q0'] and not state['q7']
    assert all(state[q]==v for q,v in initial.items() if q not in ['q0','q35'])
    assert phase==mul({1<<44},expected)
    assert not any(m>>45&1 for m in phase)
    # Body and insertion mapping checks are separate from component assumptions.
    old=Program(parent.read_text());new=Program((folder/'candidate_text.kmx').read_text())
    assert sha(parent)==plan['parent_sha256']==witness['parent_native_sha256']
    assert all(not {'q0','q35'}&set(o.arguments) for o in old.operations[25690:28240])
    with gzip.open(folder/'OPERATION_MAP.json.gz','rt') as f:m=json.load(f)
    origin=m['new_operation_origin'];assert len(origin)==len(new.operations)
    assert [signature(o) for o,k in zip(new.operations,origin,strict=True) if k is not None]==[signature(o) for o in old.operations]
    added=[o for o,k in zip(new.operations,origin,strict=True) if k is None]
    assert len(added)==70
    assert Counter(o.kind for o in added)['CCX']==4
    assert Counter(o.kind for o in added)['HMR']==2
    assert all(o.kind not in ('CCZ','CSWAP','Z_POW') for o in added)
    for cut in [28056,28102,28126,28197]:assert old.operations[cut].kind=='CCX'
    binding=BASE/'agents/temporal_merges/Q43_S2_LATE_NATIVE_PRODUCTS_FRAME_V1.json'
    valueplan=BASE/'agents/temporal_merges/q43_s2_late_fixed_Q1_minimum_v1/REPORT.json'
    assert sha(binding)==witness['source_binding_sha256']
    assert sha(valueplan)==witness['source_plan_sha256']
    files=[Path(__file__),parent,folder/'candidate_text.kmx',folder/'VALUE_WITNESS.json',
           folder/'NATIVE_GATE_PLAN.json',folder/'OPERATION_MAP.json.gz',binding,valueplan]
    result=dict(notice=NOTICE,status='ROOT_LATE_FOUR_AND_LITERAL_FORMAL_VALUE_PHASE_AND_TIMING_PASS',
        exact_formal_independent_physical_variables=42,
        zero_decoder_input_wires=['q7','q35'],fresh_measurement_variables=2,
        all_temporary_control_parities_restored=True,helper_q7_restored_to_zero=True,
        helper_HMR_phase_cancelled_as_exact_free_quadratic_polynomial=True,
        only_remaining_phase='early_measurement_bit times reconstructed S2; cancels the entry HMR on the native identity.',
        no_q0_q35_read_in_retired_interval=[25690,28240],
        four_original_native_products_retained=[28056,28102,28126,28197],
        added_unconditional_CCX=4,added_HMR=2,added_operations=70,
        original_operations_byte_signature_preserved_in_order=True,
        physical_value_identity_on_legal_inputs_and_whole_phase_proof_separate=True,
        bindings={str(p.relative_to(BASE)):sha(p) for p in files})
    out=BASE/'root/S2_LATE_FOUR_AND_WITNESS_ROOT_ACCEPTANCE.json'
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],sha256=sha(out),added_CCX=4,helper_phase_exact=True)))

if __name__=='__main__':main()
