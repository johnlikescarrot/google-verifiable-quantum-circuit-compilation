# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Native 27-position routed phase core for a 38-bit root11 quotient.

This resource component starts with the 26 required sign bits already
available and one high root owner retired. It does not implement or price
the missing quotient-sign decoder or the root retirement itself. Those
contracts must be proved before any whole fusion candidate can be built.
"""
from fractions import Fraction
from pathlib import Path
import argparse
import hashlib
import json
import precision_sensitivity as ps
import endpoint45_core as enc

N=27
CENTRES=(2,6,25,0,26)
CONTROLS=((0,4),(8,),(0,2,4,8),(0,1,2),(0,1))
HOLDS={(12,13):(0,2),(11,14):(0,3),(8,17):(3,6),(7,18):(4,7)}


def build(angles,cap=46):
    variant,_,_=ps.ra.load_everything();variant.install();d=variant.old.divider;km=d.km
    from branch_prover import generated_text
    from fourier_resource_expectation import exact_expectation
    b=km.CircuitBuilder();b.set_max_qubits(cap)
    word=list(b.alloc_qubits(26));flags=list(b.alloc_qubits(4));b.alloc_qubits(10)
    one=b.alloc_qubits(1)[0];b.x(one);word.append(one)
    slots=[word[(j-5)%N] for j in range(N)];position_to_slot={(j-5)%N:j for j in range(N)}
    variables=flags+[None];visited=set();held_e={};held_r={}
    def pairs(stage):return [(i,(CENTRES[stage]-i)%N) for i in range(N) if i<(CENTRES[stage]-i)%N]
    def swap_stage(stage,edges):
        with d._affine_control(b,variables,CONTROLS[stage]) as control:
            for left,right in edges:b.cswap(control,word[left],word[right])
    def hold(stage,edge):
        left,right=(word[i] for i in edge);anc=b.alloc_qubits(1)[0]
        with d._affine_control(b,variables,CONTROLS[stage]) as control:
            b.cx(left,right);b.ccx(control,right,anc);b.cx(left,right)
        b.cx(anc,left);b.cx(anc,right);return anc
    def release(stage,edge,anc):
        left,right=(word[i] for i in edge);b.cx(anc,left);b.cx(anc,right)
        outcome=b.alloc_bits(1)[0];b.hmr(anc,outcome)
        with d._affine_control(b,variables,CONTROLS[stage]) as control:
            b.push_condition(outcome);b.cz(control,left);b.cz(control,right);b.pop_condition()
        b.free(outcome);b.free(anc)
    def feature(j):
        if j in enc.ENC:
            terms=enc.ENC[j];args=variables+[slots[j]];q=b.alloc_qubits(1)[0]
            d.xor_polynomial(b,args,q,terms)
            turns=Fraction(angles[N+j],1<<50) if j<7 else Fraction(1,8)
            b.z_pow(q,2*turns);d._erase_polynomial(b,q,args,terms)
        else:
            terms=enc.THR[j+1]
            if max(t.bit_count() for t in terms)<=1:
                with d._affine_control(b,variables,terms) as control:
                    d._feature(b,control,slots[j],Fraction(angles[N+j],1<<50) if j<7 else Fraction(1,4))
            else:
                q=b.alloc_qubits(1)[0];d.xor_polynomial(b,variables,q,terms)
                d._feature(b,q,slots[j],Fraction(angles[N+j],1<<50) if j<7 else Fraction(1,4))
                d._erase_polynomial(b,q,variables,terms)
    def visit(position):
        assert position not in visited;visited.add(position);j=position_to_slot[position]
        b.z_pow(word[position],Fraction(2*angles[j],1<<50))
        if j<=8:feature(j)
    def open_r(step):
        for edge,(start,stop) in HOLDS.items():
            if start==step:held_r[edge]=hold(2,edge)
    def close_r(step):
        for edge,(start,stop) in HOLDS.items():
            if stop==step:release(2,edge,held_r.pop(edge))
    late=[edge for edge in pairs(2) if edge not in HOLDS]
    swap_stage(0,pairs(0));swap_stage(1,pairs(1));swap_stage(2,late)
    open_r(0);held_e[13]=hold(3,(13,14));visit(13);close_r(0)
    for k in reversed(range(13)):
        step=13-k
        if step==9:
            p=b.alloc_qubits(1)[0];d.xor_polynomial(b,flags,p,(6,10));variables[4]=p
        open_r(step)
        if k:held_e[k]=hold(3,(k,N-k))
        edge=(k,26-k);anc=hold(4,edge);visit(edge[0]);visit(edge[1]);release(4,edge,anc)
        release(3,(k+1,N-k-1),held_e.pop(k+1));close_r(step)
    assert visited==set(range(N)) and not held_e and not held_r
    b.cz(flags[1],flags[3]);swap_stage(2,late);swap_stage(1,pairs(1));swap_stage(0,pairs(0))
    d._erase_polynomial(b,variables[4],flags,(6,10));b.x(one);b.free(one)
    assert b.num_allocated_qubits==40 and angles[-1]==0
    c=b.finish_circuit();text=generated_text(c);cost=exact_expectation(text)
    # Check the affine routing permutation on every exponent class.
    for exponent in range(11):
        f=[(exponent>>i)&1 for i in range(4)];active=[1^f[2],f[3],1^f[1]^f[2]^f[3],1^f[0]^f[1],1^f[0]]
        current=list(range(N))
        for stage,enabled in enumerate(active):
            if enabled:current=[current[(CENTRES[stage]-i)%N] for i in range(N)]
        assert all(current[(j-5)%N]==(j-exponent)%N for j in range(N))
    return c,text,cost


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--angles',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    record=json.loads(a.angles.read_text());angles=record['new_angles_units50'];assert len(angles)==35
    c,text,cost=build(angles);c.to_file(str(a.out/'core.kmb'),format='kmb');(a.out/'core.kmx').write_text(text)
    report=dict(status='NATIVE_RING27_ENDPOINT_CORE_LEDGER_NOT_QUOTIENT_DECODER_OR_CANDIDATE',Q=c.num_qubits,
        native_core_expectation=cost,phase_angles_sha256=hashlib.sha256(a.angles.read_bytes()).hexdigest(),
        core_toffolis=cost['mean_numeric']['toffoli_like'],
        conditional_root_retirement_rebuild_estimate=1,
        conditional_core_plus_one_root_rebuild=cost['mean_numeric']['toffoli_like']+1,
        quotient_sign_decoder_cost_not_included=True,root_retirement_not_emitted_or_proved_here=True,
        routing_permutation_checked_for_all_11_exponent_classes=True,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),official_salt_panels_run=0)
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
