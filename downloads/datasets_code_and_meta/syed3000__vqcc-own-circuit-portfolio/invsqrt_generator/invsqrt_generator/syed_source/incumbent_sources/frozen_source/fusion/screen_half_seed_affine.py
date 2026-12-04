# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Screen Clifford changes to the half-seed's low bit.

Every affine Boolean function of either the12 root bits or13 coefficient
bits is considered. Physical arithmetic is checked over the full normalized
domain, and a favorable common numerator shift ranks the remaining policies.
This is not a phase proof or a compiled candidate.
"""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np
import precision_sensitivity as ps
import root12_half_rounding as hr

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();started=time.monotonic();_,_,o=ps.ra.load_everything()
    Dtable=np.asarray(o._model.MODEL['C'],np.int64)//2
    seedtable=np.asarray(o._model.MODEL['U0'],np.int64)//2
    lows=np.full((2,4096),-np.inf);highs=np.full((2,4096),np.inf)
    bad=np.zeros((2,4096),np.int64);counts=np.zeros(4096,np.int64)
    for lo in range(1<<20,1<<22,65536):
        n=np.arange(lo,min(lo+65536,1<<22),dtype=np.int64)
        q=np.sqrt(16*n).astype(np.int64)
        assert np.all(q*q<=16*n) and np.all(16*n<(q+1)*(q+1))
        v=q-4096;d=2*q+1;h=(64*n-d*d)//64;D=Dtable[v]
        ideal=2.0**23*d/np.sqrt(n)-2.0**26;tol=4*(1+ideal/2.0**26)
        np.add.at(counts,v,1)
        for flip in (0,1):
            s=seedtable[v]^flip
            w=hr.product_word(D,s,h,0,True);u=((w+8192)&16383)-8192
            invalid=(u!=hr.balanced_u(D,s,h,0,True))|(((((w>>14)^(w>>13))&1)!=1))
            np.add.at(bad[flip],v,invalid.astype(np.int64))
            np.maximum.at(lows[flip],v,ideal-u-tol)
            np.minimum.at(highs[flip],v,ideal-u+tol)
    assert np.all(counts>0) and np.all(bad[0]==0)
    records=[];valid_counts={};indices=np.arange(4096)
    for name,bits,values in [('root',12,indices),('D',13,Dtable)]:
        valid=0
        for mask in range(1<<bits):
            parity=np.bitwise_count((values&mask).astype(np.uint64))&1
            for constant in (0,1):
                choice=parity^constant
                if np.any(bad[choice,indices]):continue
                valid+=1
                lower=float(np.max(lows[choice,indices]));upper=float(np.min(highs[choice,indices]))
                records.append(dict(inputs=name,mask=mask,constant=constant,common_Uprime_shift=(lower+upper)/2,
                                    minimum_Uprime_margin=(upper-lower)/2,changed_roots=int(np.sum(choice))))
        valid_counts[name]=valid
    records.sort(key=lambda r:(-r['minimum_Uprime_margin'],r['changed_roots']))
    report=dict(notice=NOTICE,status='ALL_NORMALIZED_AFFINE_HALF_SEED_PHYSICAL_AND_RATIONAL_SCREEN_ONLY',
                normalized_inputs=int(counts.sum()),affine_policies_tested=2*((1<<12)+(1<<13)),
                physically_valid_policy_counts=valid_counts,roots_where_low_seed_flip_breaks_invariants=int(np.sum(bad[1]>0)),
                policies=records[:100],all_remaining_policies_have_no_better_margin_than_100th=len(records)>100,
                native_phase_proved=False,native_circuit_built=False,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),seconds=time.monotonic()-started)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
    np.savez_compressed(a.out.with_suffix('.npz'),lows=lows,highs=highs,invalid_counts=bad,D=Dtable,seed=seedtable)
    print(json.dumps({**{k:v for k,v in report.items() if k!='policies'},'best':records[:10]},indent=2),flush=True)


if __name__=='__main__':main()
