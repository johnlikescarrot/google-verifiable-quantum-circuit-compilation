# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Split new row12 phase H_q XOR1, with one/two early CCZs for q=0/1.

Caller places BOTH calls under mB, exposes raw I8 at both cuts, and exposes
raw I9 and rebuilt raw I10 at the late cut. C9 stays live. Early pre9 is the
unsummed physical final target and K is the captured C10 bank. No C8 owner
is required. q_classical is preserved. Every quantum owner is restored.

CONSTANT CONVENTION: applies H_q XOR1, deliberately omitting the phase1
from the complete H_q identity. The caller must cancel that omitted1 against
the explicit raw mB constant, exactly as the qualified old main helper did.
H_q=I12 XOR (s12 XOR I11 XOR q)*C11 includes the FULL q*C11 liability.
"""
from pathlib import Path
import hashlib,json
NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'
Q0_FACTORS=((37,6,360),)
Q0_EARLY_FREE=(2,4,8,32,64,128,5,33,65,129,6,10,66,130,12,36)
Q0_LATE_FREE=(65,72)
Q1_FACTORS=((3090,12,3136),(3602,3164,2688))
Q1_EARLY_ORDER=('v6','v7','v8','v9','v10','v11','I8','pre9','C8','C9','s12','K')
Q1_LATE_ORDER=('v6','v7','v8','v9','v10','v11','I8','I9','I10','C8','C9','s12')
Q1_EARLY_MONOMIALS=(('s12',),('v6','I8'),('v8','K'),('v9','K'),('v11','K'),('C9','K'),('s12','K'))
Q1_LATE_MONOMIALS=(('v6',),('v9',),('v10',),('I9',),('v6','v8'),('v7','I8'),('v7','I9'),('v8','I10'),('v8','C9'),('v8','s12'),('v10','I10'),('v11','I10'),('I8','I9'),('I9','I10'),('I10','s12'))

def _factors(builder,owners,gates):
    assert len({q for q in owners if q is not None})==sum(q is not None for q in owners)
    for masks in gates:
        pivots=[(mask&-mask).bit_length()-1 for mask in masks];assert len(set(pivots))==3
        assert all(not(mask>>pivots[j]&1)for i,mask in enumerate(masks)for j in range(3)if i!=j)
        moves=[]
        for mask,pivot in zip(masks,pivots):
            assert owners[pivot]is not None
            for source in range(len(owners)):
                if source!=pivot and mask>>source&1:
                    assert owners[source]is not None;builder.cx(owners[source],owners[pivot]);moves.append((source,pivot))
        builder.ccz(*(owners[p]for p in pivots))
        for source,pivot in reversed(moves):builder.cx(owners[source],owners[pivot])

def _free_masks(builder,owners,masks):
    for mask in masks:
        wires=[owners[i]for i in range(len(owners))if mask>>i&1];assert all(q is not None for q in wires)
        if len(wires)==1:builder.z(wires[0])
        elif len(wires)==2:builder.cz(*wires)
        else:raise AssertionError(mask)

def _free_named(builder,env,monomials):
    for mon in monomials:
        if len(mon)==1:builder.z(env[mon[0]])
        elif len(mon)==2:builder.cz(*(env[n]for n in mon))
        else:raise AssertionError(mon)

def emit_early(builder,v,raw_I8,pre9,C9,sign,K,q_classical):
    builder.x(q_classical);builder.push_condition(q_classical)
    owners=[v[7],v[8],v[9],v[10],v[11],pre9,C9,sign,K]
    _factors(builder,owners,Q0_FACTORS);_free_masks(builder,owners,Q0_EARLY_FREE)
    builder.pop_condition();builder.x(q_classical);builder.push_condition(q_classical)
    env={f'v{i}':v[i]for i in range(6,12)};env.update(I8=raw_I8,pre9=pre9,C8=None,C9=C9,s12=sign,K=K)
    _factors(builder,[env[n]for n in Q1_EARLY_ORDER],Q1_FACTORS);_free_named(builder,env,Q1_EARLY_MONOMIALS)
    builder.pop_condition()

def emit_late(builder,v,raw_I8,raw_I9,I10,C9,sign,q_classical):
    builder.x(q_classical);builder.push_condition(q_classical)
    _free_masks(builder,[v[7],v[8],v[9],v[10],v[11],raw_I9,I10,C9,sign],Q0_LATE_FREE)
    builder.pop_condition();builder.x(q_classical);builder.push_condition(q_classical)
    env={f'v{i}':v[i]for i in range(6,12)};env.update(I8=raw_I8,I9=raw_I9,I10=I10,C9=C9,s12=sign)
    _free_named(builder,env,Q1_LATE_MONOMIALS);builder.pop_condition()

class Replay:
    def __init__(self,x,q):self.values=[x>>i&1 for i in range(12)];self.q=q;self.stack=[];self.phase=0;self.ccz_count=0
    def active(self):return all(self.stack)
    def x(self,q):assert q=='q';self.q^=1
    def push_condition(self,q):assert q=='q';self.stack.append(bool(self.q))
    def pop_condition(self):self.stack.pop()
    def cx(self,a,b):
        if self.active():self.values[b]^=self.values[a]
    def z(self,a):
        if self.active():self.phase^=self.values[a]
    def cz(self,a,b):
        if self.active():self.phase^=self.values[a]&self.values[b]
    def ccz(self,a,b,c):
        if self.active():self.phase^=self.values[a]&self.values[b]&self.values[c];self.ccz_count+=1

def self_check():
    v=[None]*6+list(range(6));early=[[],[]];late=[[],[]]
    for q in(0,1):
        for x in range(4096):
            a=Replay(x,q);emit_early(a,v,6,7,9,10,11,'q');assert a.values==[x>>i&1 for i in range(12)]and a.q==q and not a.stack and a.ccz_count==q+1;early[q].append(a.phase)
            b=Replay(x,q);emit_late(b,v,6,7,8,10,11,'q');assert b.values==[x>>i&1 for i in range(12)]and b.q==q and not b.stack and b.ccz_count==0;late[q].append(b.phase)
    source=Path(__file__).resolve().parents[1]/'arithmetic/row12_early_bank_phase_screen.json';care=json.loads(source.read_text());cases=0
    for q,index in[(0,1),(1,3)]:
        table=care['local_tables'][index];assert table['q']==q and table['names']==list(Q1_EARLY_ORDER)
        for code in table['encoded_care']:
            x=code&4095;env={name:x>>i&1 for i,name in enumerate(Q1_EARLY_ORDER)};i9=env['s12']^env['v10']^env['pre9']^env['C9'];i10=env['v10']^env['v8']^env['v7']^((env['v7']^i9)&(env['v9']^i9));env.update(I9=i9,I10=i10)
            y=sum(env[name]<<i for i,name in enumerate(Q1_LATE_ORDER));assert early[q][x]^late[q][y]==((code>>12&1)^1);cases+=1
    record=dict(notice=NOTICE,status='EXACT_SPLIT_EMITTER_Hq_XOR1_COMPLETE_SCALAR_CARE_NOT_NATIVE_PROOF',source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),arithmetic_care_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),independent_gate_inputs_per_cut_per_q=4096,care_cases=cases,original_scalar_inputs=3133452,phase_convention='H_q XOR1; omitted1 cancels explicit raw mB constant',full_q_C11_liability_included=True,all_quantum_and_classical_q_restored=True,new_quantum_owners=0,new_classical_bits=0,C8_required=False,q0_CCZ=1,q1_CCZ=2,all_late_phases_K_free=True,modelled_complete_gain='3/4',full_native_proof=False,two_native_builds=False)
    Path(__file__).with_suffix('.algebra.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
if __name__=='__main__':self_check()
