# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Finite interpolation architecture screen on an exact recorded C grid.

Bias freedom is reported explicitly: a per-row fractional bias needs an actual
loader and arithmetic implementation before any native cost can be claimed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import precision_sensitivity as ps


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--grid',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();_,_,o=ps.ra.load_everything();oldS=np.asarray(o._model.MODEL['S'],np.int64)
    d=np.load(a.grid);base=d['Cbase'];offsets=d['offsets'];mm=d['relative_margins'];inv=d['physical_invalid_counts'];mm[inv>0]=-np.inf
    assert np.array_equal(offsets,np.arange(offsets[0],offsets[-1]+1))
    r=np.arange(16);results=[]
    for mode,biases in [('single_nearest',[8]),('single_half_intercept',[0,8]),('single_fractional_intercept',list(range(16)))]:
        for parity in (True,False):
            rows=[];AA=[];SS=[];BB=[];CC=[]
            for address in range(128):
                v=np.arange(16*address,16*(address+1));best=None;tried=0
                for s in range(64):
                    if parity and (s&1)!=(oldS[address]&1):continue
                    for bias in biases:
                        f=(s*(15-2*r)+bias)//16
                        for first in base[v[0]]+offsets:
                            intercept=int(first-f[0]);c=intercept+f;ix=c-base[v]-offsets[0]
                            if not 0<=intercept<8192 or np.any((ix<0)|(ix>=len(offsets))):continue
                            z=mm[v,ix];tried+=1
                            if not np.all(np.isfinite(z)):continue
                            key=(float(z.min()),float(z.mean()))
                            if best is None or key>best[0]:best=(key,intercept,s,bias,c.copy())
                if best is None:
                    rows.append({'address':address,'feasible_grid':False});continue
                key,aa,ss,bb,cc=best;AA.append(aa);SS.append(ss);BB.append(bb);CC.extend(map(int,cc))
                rows.append({'address':address,'feasible_grid':True,'minimum_relative_margin':key[0],'tried':tried})
            result=dict(mode=mode,S_parity_preserved=parity,positive_rows=sum(z.get('minimum_relative_margin',-1)>=0 for z in rows),
                minimum_relative_margin=min(z.get('minimum_relative_margin',-1e99) for z in rows),A=AA,S=SS,bias=BB,C=CC,rows=rows)
            results.append(result);print(json.dumps({k:v for k,v in result.items() if k not in ['A','S','bias','C','rows']}),flush=True)
    out=dict(status='EXACT_FIXED_ANGLE_FINITE_C_GRID_ARCHITECTURE_SCREEN_ONLY',grid=str(a.grid),
             grid_sha256=hashlib.sha256(a.grid.read_bytes()).hexdigest(),rows=results,native_circuit=False)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':main()
