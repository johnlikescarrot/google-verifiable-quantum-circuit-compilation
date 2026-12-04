# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact full-domain screens of implementable consuming-product approximations."""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np
import precision_sensitivity as ps
import product_precision as pp


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--isolated',action='store_true')
    a=ap.parse_args();started=time.monotonic();_,_,oracle=ps.ra.load_everything();angles=list(map(int,oracle.ANGLES))
    cases=[('baseline',{},'nearest')]
    for k in (1,2):
        for start in (0,2,4,6):cases.append((f'k{k}from{start}',{i:k for i in range(start,10)},'nearest'))
    for stop in (2,4,6,8):cases.append((f'k1until{stop}',{i:1 for i in range(stop)},'nearest'))
    for mode in ('floor','exact_nearest','oldcarry'):cases.append((f'k1_{mode}',{i:1 for i in range(10)},mode))
    if a.isolated:
        cases=[('baseline',{},'nearest')]+[(f'row{i}_k{k}',{i:k},'nearest') for k in (1,2) for i in range(10)]
        cases+=[('rows8_9_k1',{8:1,9:1},'nearest'),('rows7_8_9_k1',{7:1,8:1,9:1},'nearest')]
    records=[dict(case=name,product_k_rows=rows,product_rounding=mode,failures=0,minimum_margin_units64=2**63-1,
        high_retirement_failures=0,U_unchanged_inputs=0,maximum_U_difference=0,lower=-2**63+1,upper=2**63-1)
        for name,rows,mode in cases]
    digests=[hashlib.sha256() for _ in cases];a.out.parent.mkdir(parents=True,exist_ok=True)
    for first in range(1,ps.ra.MAX_X+1,65536):
        stop=min(first+65536,ps.ra.MAX_X+1);xs=np.arange(first,stop,dtype=np.uint64)
        old,chart=oracle._model.phase_units(xs,return_chart=True)
        v=np.asarray(chart['v'],np.int64);U=np.asarray(chart['U'],np.int64);k=np.asarray(chart['flags'],np.int64)
        target,tol=ps.ra.reference(xs)
        for row,digest in zip(records,digests):
            word=pp.product_word(chart['D'],chart['seed'],chart['h'],row['product_k_rows'],row['product_rounding'])
            newU=pp.signed_u(word)
            if row['case']=='baseline':assert np.array_equal(newU,U) and np.all(pp.high_retirement_valid(word))
            row['high_retirement_failures']+=int(np.sum(~pp.high_retirement_valid(word)))
            row['U_unchanged_inputs']+=int(np.sum(newU==U));row['maximum_U_difference']=max(row['maximum_U_difference'],int(np.max(np.abs(newU-U))))
            routed=ps.coarse_word(v,newU,k);phase=ps.fitted_phase(routed,k,angles)
            if row['case']=='baseline':assert np.array_equal(phase,oracle.phase_units50(xs))
            digest.update(phase.astype('<u8').tobytes());error=((phase.astype(np.uint64)<<np.uint64(14))-target).view(np.int64)
            margin=tol.astype(np.int64)-np.abs(error);row['failures']+=int(np.sum(margin<0));worst=int(np.argmin(margin))
            if int(margin[worst])<row['minimum_margin_units64']:row.update(minimum_margin_units64=int(margin[worst]),minimum_margin_x=first+worst)
            row['lower']=max(row['lower'],int(np.max(-tol.astype(np.int64)-error)));row['upper']=min(row['upper'],int(np.min(tol.astype(np.int64)-error)))
            shift=int(round((row['lower']+row['upper'])/32768))*16384;row['best_global_shift_units50']=shift//16384
            row['best_global_margin_units64']=min(row['upper']-shift,shift-row['lower']);row['checked_inputs']=stop-1;row['phase50_prefix_sha256']=digest.hexdigest()
        report=dict(status='EXACT_FULL_DOMAIN_PRODUCT_MODEL_SCREEN_NOT_CIRCUIT_PROOF' if stop==ps.ra.MAX_X+1 else 'PARTIAL_PRODUCT_MODEL_SCREEN',
                    elapsed_seconds=time.monotonic()-started,records=records,official_salt_panels_run=0)
        a.out.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(checked_inputs=stop-1,seconds=report['elapsed_seconds'],failures={r['case']:r['failures'] for r in records})),flush=True)
    print(json.dumps(records),flush=True)


if __name__=='__main__':main()
