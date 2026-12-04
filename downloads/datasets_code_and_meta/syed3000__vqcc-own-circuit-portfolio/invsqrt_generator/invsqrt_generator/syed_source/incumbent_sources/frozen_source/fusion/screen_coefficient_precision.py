# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact full-domain sensitivity; does not claim native coefficient synthesis."""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np
import precision_sensitivity as ps
import coefficient_precision as cp


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();started=time.monotonic()
    _,_,oracle=ps.ra.load_everything();model=oracle._model.MODEL;angles=list(map(int,oracle.ANGLES))
    cases=[('baseline',{},'nearest')]+[(f'row{i}_k1',{i:1},'nearest') for i in range(5)]
    cases+=[('all_k1',{i:1 for i in range(5)},'nearest'),('from2_k1',{i:1 for i in range(2,5)},'nearest'),
            ('from3_k1',{i:1 for i in range(3,5)},'nearest'),('all_k1_floor',{i:1 for i in range(5)},'floor'),
            ('all_k2',{i:2 for i in range(5)},'nearest')]
    records=[];lookups=[];digests=[]
    for name,rows,rounding in cases:
        D=cp.coefficient_lookup(model,rows,rounding);oldD=np.asarray(model['D'],np.int64)
        if name=='baseline':assert np.array_equal(D,oldD)
        records.append(dict(case=name,coefficient_k_rows=rows,coefficient_rounding=rounding,
            roots_changed=int(np.sum(D!=oldD)),maximum_D_difference=int(np.max(np.abs(D-oldD))),
            high_D_bits_changed=int(np.sum((D>>9)!=(oldD>>9))),failures=0,minimum_margin_units64=2**63-1,
            high_retirement_failures=0,maximum_U_difference=0))
        lookups.append(D);digests.append(hashlib.sha256())
    a.out.parent.mkdir(parents=True,exist_ok=True)
    for first in range(1,ps.ra.MAX_X+1,65536):
        stop=min(first+65536,ps.ra.MAX_X+1);xs=np.arange(first,stop,dtype=np.uint64)
        _,chart=oracle._model.phase_units(xs,return_chart=True);v=np.asarray(chart['v'],np.int64)
        U=np.asarray(chart['U'],np.int64);k=np.asarray(chart['flags'],np.int64);h=np.asarray(chart['h'],np.int64);target,tol=ps.ra.reference(xs)
        for row,lookup,digest in zip(records,lookups,digests):
            D=lookup[v];newU,valid,seed=cp.product_for_coefficient(v,h,D)
            if row['case']=='baseline':assert np.array_equal(newU,U) and np.all(valid)
            row['high_retirement_failures']+=int(np.sum(~valid));row['maximum_U_difference']=max(row['maximum_U_difference'],int(np.max(np.abs(newU-U))))
            word=ps.coarse_word(v,newU,k);phase=ps.fitted_phase(word,k,angles);digest.update(phase.astype('<u8').tobytes())
            error=((phase.astype(np.uint64)<<np.uint64(14))-target).view(np.int64);margin=tol.astype(np.int64)-np.abs(error)
            row['failures']+=int(np.sum(margin<0));worst=int(np.argmin(margin))
            if int(margin[worst])<row['minimum_margin_units64']:row.update(minimum_margin_units64=int(margin[worst]),minimum_margin_x=first+worst)
            row.update(checked_inputs=stop-1,phase50_prefix_sha256=digest.hexdigest())
        report=dict(status='EXACT_FULL_DOMAIN_COEFFICIENT_MODEL_SCREEN_NOT_CIRCUIT_PROOF' if stop==ps.ra.MAX_X+1 else 'PARTIAL_COEFFICIENT_MODEL_SCREEN',
                    records=records,elapsed_seconds=time.monotonic()-started,official_salt_panels_run=0)
        a.out.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(checked_inputs=stop-1,seconds=report['elapsed_seconds'],failures={r['case']:r['failures'] for r in records})),flush=True)
    print(json.dumps(records),flush=True)


if __name__=='__main__':main()
