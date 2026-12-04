# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro,
# Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science
# supporting the research.
"""Two parity CCZs for K*R11 on the complete scalar care set at the new row13 terminal.

Call inside the row13 high-measurement b condition. The supplied R9 and R10
must be RAW: terminal bb values are s13 XOR R9/R10, so CX sign into both
before this function and undo afterward. The bank contains K on this b=1
branch. All eight owners are restored. No extra quantum or classical owner
is allocated, and no phase constant is omitted.

This pays ONLY b*K*R11. Caller still owes b*s13*K, parity*K, the explicit
high constants, K erasure, and the delayed mA=b / mC=a XOR b row12 phases.
"""
from pathlib import Path
import hashlib,json
NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'
OWNER_ORDER=('v8','v9','v10','v11','R9','R10','s13','K')
FACTOR_MASKS=((18,100,232),(245,182,8))
FREE_MASKS=(4,64,9,129,20,36,40,48,80,96,160)
ORIGINAL_CUBICS=(22,25,82,138,146,148,152,161,176,193,224)
ORIGINAL_FREE=(3,5,8,10,12,20,34,36,40,64,65,66,68,80,96,129)

def emit_phase(builder,v,r9,r10,sign,bank):
    owners=[v[8],v[9],v[10],v[11],r9,r10,sign,bank]
    assert len(set(owners))==8
    for masks in FACTOR_MASKS:
        pivots=[(mask&-mask).bit_length()-1 for mask in masks]
        assert len(set(pivots))==3
        assert all(not(mask>>pivots[j]&1)for i,mask in enumerate(masks)for j in range(3)if i!=j)
        moves=[]
        for mask,pivot in zip(masks,pivots):
            for source in range(8):
                if source!=pivot and mask>>source&1:
                    builder.cx(owners[source],owners[pivot]);moves.append((source,pivot))
        builder.ccz(*(owners[p]for p in pivots))
        for source,pivot in reversed(moves):builder.cx(owners[source],owners[pivot])
    for mask in FREE_MASKS:
        wires=[owners[i]for i in range(8)if mask>>i&1]
        if len(wires)==1:builder.z(wires[0])
        elif len(wires)==2:builder.cz(*wires)
        else:raise AssertionError(mask)

def self_check():
    class Replay:
        def __init__(self,x):self.values=[x>>i&1 for i in range(8)];self.phase=0;self.ccz_count=0
        def cx(self,a,b):self.values[b]^=self.values[a]
        def z(self,a):self.phase^=self.values[a]
        def cz(self,a,b):self.phase^=self.values[a]&self.values[b]
        def ccz(self,a,b,c):self.phase^=self.values[a]&self.values[b]&self.values[c];self.ccz_count+=1
    actual=[]
    for x in range(256):
        replay=Replay(x);v=[None]*8+[0,1,2,3];emit_phase(replay,v,4,5,6,7)
        expected=sum(all((x&mask).bit_count()&1 for mask in gate)for gate in FACTOR_MASKS)&1
        expected^=sum((x&mask)==mask for mask in FREE_MASKS)&1
        assert replay.values==[x>>i&1 for i in range(8)]and replay.phase==expected and replay.ccz_count==2
        actual.append(replay.phase)
    care=json.loads(Path(__file__).with_name('row14_early_product_v2.json').read_text())['local_cubic_records'][0]
    assert care['names']==list(OWNER_ORDER)+['C9']
    for code in care['encoded_care']:assert actual[code&255]==(code>>9&1)
    rec=dict(notice=NOTICE,status='EXACT_EMITTER_ALGEBRA_AND_FULL_SCALAR_CARE_NOT_NATIVE_PROOF',
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),owner_order=OWNER_ORDER,
        factor_masks=FACTOR_MASKS,free_masks=FREE_MASKS,exhaustive_arbitrary_assignments=256,
        original_inputs_covered_by_scalar_care=3133452,distinct_complete_scalar_rows=94852,local_care_rows=len(care['encoded_care']),
        all_values_restored=True,constant_phase_omitted=False,care_set_only_identity=True,CCZ_count=2,new_quantum_owners=0,new_classical_owners=0,
        conditional_expected_Toffolis='1',full_domain_all_HMR_proof=False,two_native_builds=False)
    Path(__file__).with_suffix('.algebra.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2))
if __name__=='__main__':self_check()
