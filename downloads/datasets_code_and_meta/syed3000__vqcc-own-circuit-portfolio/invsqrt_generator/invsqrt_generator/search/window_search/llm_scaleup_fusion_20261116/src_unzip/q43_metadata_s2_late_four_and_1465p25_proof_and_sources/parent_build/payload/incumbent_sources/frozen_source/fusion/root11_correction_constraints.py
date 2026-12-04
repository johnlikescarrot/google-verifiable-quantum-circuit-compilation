# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Numerical allowed-value constraints for a low-cost seed correction table.

This screen preserves the supplied table's physical-product care constraints.
The accuracy calculation is a floating point rational numerator model; an
exact integer native-divider phase proof is a separate, mandatory gate.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
from root11_product import balanced_u11


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--table',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();record=json.loads(a.table.read_text())
    rb=record['root_high_bits'];hb=record['reflected_residual_high_bits'];cells=1<<(rb+hb)
    C=np.asarray(record['C'],np.int64);seed=np.asarray(record['base_seed'],np.int64)
    count=np.asarray(record['care_counts'],np.int64);care=count>0
    lo=np.full((cells,7),-np.inf);hi=np.full((cells,7),np.inf)
    for first in range(1,3133453,65536):
        x=np.arange(first,min(first+65536,3133453),dtype=np.int64)
        leading=np.searchsorted(1<<np.arange(22,dtype=np.int64),x,side='right')-1;k=(21-leading)//2;n=x<<(2*k)
        q=np.sqrt(4*n).astype(np.int64);v=q-2048;d=2*q+1;h=(16*n-d*d)//16
        region=((v>>(11-rb))<<hb)|((h^(h>>10))>>(10-hb))
        base=balanced_u11(C[v],seed[v],h)
        target=float(1<<24)*d/np.sqrt(n)-float(1<<26);tol=(1+target/(1<<26))*4
        for delta in range(7):
            u=base+delta;factor=1+u/float(1<<26)
            np.maximum.at(lo[:,delta],region,(target-tol-u)/factor)
            np.minimum.at(hi[:,delta],region,(target+tol-u)/factor)
    choices=[('all',list(range(7))),('even',[0,2,4,6]),('odd',[1,3,5]),
             ('zero_four',[0,4]),('zero_two',[0,2]),('zero_three',[0,3]),('zero_five',[0,5])]
    gamma=np.arange(-8192,8193)/1024
    rows=[]
    for name,values in choices:
        objective=np.full(len(gamma),np.inf)
        for cell in np.flatnonzero(care):
            allowed=[d for d in values if d in record['allowed_corrections_per_cell'][int(cell)]]
            best=np.full(len(gamma),-np.inf)
            for delta in allowed:best=np.maximum(best,np.minimum(gamma-lo[cell,delta],hi[cell,delta]-gamma))
            objective=np.minimum(objective,best)
        where=int(np.argmax(objective));g=float(gamma[where]);margin=float(objective[where])
        allowed_sets=[];selected=[]
        for cell in range(cells):
            allowed=[d for d in values if d in record['allowed_corrections_per_cell'][cell]]
            if not care[cell]:allowed_sets.append(values.copy());selected.append(0 if 0 in values else values[0]);continue
            valid=[d for d in allowed if min(g-lo[cell,d],hi[cell,d]-g)>=0]
            allowed_sets.append(valid)
            selected.append(max(allowed,key=lambda d:min(g-lo[cell,d],hi[cell,d]-g)) if allowed else None)
        rows.append(dict(choice=name,values=values,global_rescale_U_shift_modelled=g,
            maximum_grid_minimum_gamma_margin=margin,feasible_all_care_cells=all(allowed_sets[cell] for cell in np.flatnonzero(care)),
            allowed_correction_values=allowed_sets,selected_table=selected,
            care_cells_with_multiple_choices=sum(len(allowed_sets[cell])>1 for cell in np.flatnonzero(care))))
        print(json.dumps({k:v for k,v in rows[-1].items() if k not in ('allowed_correction_values','selected_table')}),flush=True)
    result=dict(status='NUMERICAL_CORRECTION_VALUE_CONSTRAINTS_NOT_PHASE_OR_CIRCUIT_PROOF',
        inputs=3133452,source_table=str(a.table.resolve()),source_table_sha256=hashlib.sha256(a.table.read_bytes()).hexdigest(),
        root_high_bits=rb,reflected_residual_high_bits=hb,care_counts=count.tolist(),
        gamma_lower=lo.tolist(),gamma_upper=hi.tolist(),cases=rows,
        official_salt_panels_run=0,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':main()
