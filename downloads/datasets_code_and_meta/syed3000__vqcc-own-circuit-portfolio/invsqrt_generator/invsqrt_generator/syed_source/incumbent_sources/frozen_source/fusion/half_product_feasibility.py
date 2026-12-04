# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Favorable per-root coefficient/seed rational screen for half numerator.

Independent4096 coefficients and seeds are permitted; neither a native table
nor the quotient/endpoint phase is represented by this favorable bound.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import precision_sensitivity as ps
import root12_half_product as hp

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--radius',type=int,default=4);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    start=time.time();_,_,o=ps.ra.load_everything();D0=np.asarray(o._model.MODEL['C'],np.int64)//2;seed0=np.asarray(o._model.MODEL['U0'],np.int64)//2
    offsets=np.arange(-a.radius,a.radius+1);low=np.full((4096,len(offsets)),-np.inf);high=np.full_like(low,np.inf);counts=np.zeros(4096,np.int64)
    for lo in range(0,ps.ra.MAX_X,65536):
        hi=min(lo+65536,ps.ra.MAX_X);x=np.arange(lo+1,hi+1,dtype=np.uint64);_,ch=o._model.phase_units(x,return_chart=True)
        v=np.asarray(ch['v'],np.int64);h=np.asarray(ch['h'],np.int64);n=np.asarray(ch['n'],np.int64);d=2*v+8193
        target=(2.0**23)*d/np.sqrt(n)-2.0**26;tol=4*(1+target/(2.0**26));counts+=np.bincount(v,minlength=4096)
        for j,offset in enumerate(offsets):
            body=hp.balanced_u(D0[v]+offset,np.zeros(len(v),np.int64),h)
            np.maximum.at(low[:,j],v,target-body-tol);np.minimum.at(high[:,j],v,target-body+tol)
    care=counts>0;best=None
    for gamma in np.arange(-512,512)/512:
        center=(low+high)/2-gamma;seeds=np.clip(np.rint(center),-16,15)
        margins=np.minimum(seeds+gamma-low,high-seeds-gamma);choice=np.argmax(margins,axis=1);selected=margins[np.arange(4096),choice]
        key=(int(np.sum(selected[care]>=0)),float(selected[care].min()),float(selected[care].sum()))
        if best is None or key>best[0]:best=(key,float(gamma),choice.copy(),seeds[np.arange(4096),choice].astype(np.int64),selected.copy())
    key,gamma,choice,seeds,margins=best;C=D0+offsets[choice];physical_bad=top_bad=0;violations=0;worst=0.0
    for lo in range(0,ps.ra.MAX_X,65536):
        hi=min(lo+65536,ps.ra.MAX_X);x=np.arange(lo+1,hi+1,dtype=np.uint64);_,ch=o._model.phase_units(x,return_chart=True)
        v=np.asarray(ch['v'],np.int64);h=np.asarray(ch['h'],np.int64);n=np.asarray(ch['n'],np.int64);d=2*v+8193
        w=hp.product_word(C[v],seeds[v],h);u=hp.signed_u(w);physical_bad+=int(np.sum(u!=hp.balanced_u(C[v],seeds[v],h)))
        top_bad+=int(np.sum((((w>>14)^(w>>13))&1)!=1));target=(2.0**23)*d/np.sqrt(n)-2.0**26;tol=4*(1+target/(2.0**26))
        errors=np.abs((u+gamma-target)/tol);violations+=int(np.sum(errors>1));worst=max(worst,float(errors.max()))
    a.out.mkdir(parents=True,exist_ok=True);np.savez_compressed(a.out/'intervals.npz',low=low,high=high,counts=counts,D0=D0,seed0=seed0,offsets=offsets)
    report=dict(notice=NOTICE,status='FAVORABLE_INDEPENDENT_ROOT_HALF_PRODUCT_RATIONAL_SCREEN_ONLY',
        full_domain_inputs=ps.ra.MAX_X,root_states=int(care.sum()),coefficient_offset_radius=a.radius,
        roots_with_any_real_seed_and_coefficient=sum(np.max((high-low),axis=1)[care]>=0),
        roots_with_integer_seed_at_best_common_shift=key[0],minimum_seed_margin_Uprime=key[1],common_shift_Uprime=gamma,
        physical_closed_mismatches=physical_bad,top_retirement_failures=top_bad,rational_violations=violations,worst_relative_error=worst,
        D=C.tolist(),seed=seeds.tolist(),per_root_margin=margins.tolist(),native_table_built=False,phase_endpoint_screened=False,
        seconds=time.time()-start,grid_sha256=hashlib.sha256((a.out/'intervals.npz').read_bytes()).hexdigest())
    # Convert NumPy integer results explicitly for a portable JSON receipt.
    report['roots_with_any_real_seed_and_coefficient']=int(report['roots_with_any_real_seed_and_coefficient'])
    (a.out/'model.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['D','seed','per_root_margin']}),flush=True)


if __name__=='__main__':main()
