# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact finite C-grid screen for cheaper root11 seven-bit slope ownership."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import precision_sensitivity as ps
import root11_fine_coefficient as fine


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--grid',type=Path,required=True)
    ap.add_argument('--contract',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    _,_,o=ps.ra.load_everything();oldS=np.asarray(o._model.MODEL['S'],np.int64)
    contract=json.loads(a.contract.read_text());bits=contract['coefficient_extra_bits'];assert bits==1
    data=np.load(a.grid);base=data['Cbase'];offsets=data['offsets'];margins=data['relative_margins'].copy()
    margins[data['physical_invalid_counts']>0]=-np.inf;r=np.arange(16);a.out.mkdir(parents=True,exist_ok=True)
    for mode in ['even_slope','even_preserve_old_parity','exact_doubled_old_slope','preserve_shifted_old_parity']:
        AA=[];SS=[];CC=[];rows=[]
        for address in range(128):
            v=np.arange(address*16,address*16+16);best=None
            for slope in range(128):
                if mode in ['even_slope','even_preserve_old_parity','exact_doubled_old_slope'] and slope%2:continue
                if mode in ['even_preserve_old_parity','preserve_shifted_old_parity'] and ((slope>>1)&1)!=(oldS[address]&1):continue
                if mode=='exact_doubled_old_slope' and slope!=2*oldS[address]:continue
                f=np.zeros(16,np.int64)
                for i in range(4):
                    shift=3-i;sign=(r>>i)&1
                    carry=(((slope>>shift)&1)*(1-sign)+((slope>>(shift-1))&1)*sign) if shift else (slope&1)*(1-sign)
                    f+=(1-2*sign)*((slope>>(shift+1))+carry)
                for first in base[v[0]]+offsets:
                    intercept=int(first-f[0]);c=intercept+f;ix=c-base[v]-offsets[0]
                    if not 0<=intercept<16384 or np.any((ix<0)|(ix>=len(offsets))):continue
                    z=margins[v,ix]
                    if not np.all(np.isfinite(z)):continue
                    key=(float(z.min()),float(z.mean()))
                    if best is None or key>best[0]:best=(key,intercept,slope,c)
            assert best is not None,(mode,address)
            key,aa,ss,cc=best;AA.append(aa);SS.append(ss);CC.extend(map(int,cc))
            rows.append(dict(address=address,minimum_relative_margin=key[0]))
        output=dict(contract);output.update(status='EXACT_FIXED_PHASE_SCALED_SLOPE_ARCHITECTURE_MODEL_ONLY',slope_constraint=mode,
            A=AA,S=SS,C=CC,base_seed=fine.seed_values(np.asarray(CC),bits,contract.get('seed_mode','template')).tolist(),
            rows=rows,rows_with_nonnegative_margin=sum(z['minimum_relative_margin']>=0 for z in rows),
            minimum_fixed_angle_relative_margin=min(z['minimum_relative_margin'] for z in rows),
            grid_sha256=hashlib.sha256(a.grid.read_bytes()).hexdigest(),source_contract_sha256=hashlib.sha256(a.contract.read_bytes()).hexdigest())
        (a.out/(mode+'.json')).write_text(json.dumps(output,indent=2)+'\n')
        print(json.dumps({k:output[k] for k in ['slope_constraint','rows_with_nonnegative_margin','minimum_fixed_angle_relative_margin']}),flush=True)


if __name__=='__main__':main()
