# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact full-input correction-cell refit for a fixed extra-bit phase contract."""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np
import precision_sensitivity as ps
from root11_product import product_word11_coefficient,balanced_u11,signed_u
from root11_extra_bit_phase import phase_word38


def fitted_phase38(word,k,angles):
    z=word&((1<<28)-1);p=((z>>k)|(z<<(28-k)))&((1<<28)-1);w=p>>1
    r=((w<<k)|(w>>(27-k)))&((1<<27)-1);phase=np.full(len(r),angles[34],dtype=np.int64)
    for i in range(27):phase+=((r>>i)&1)*angles[i]
    for j in range(7):phase+=((r>>j)&1)*(k>j)*angles[27+j]
    for j in (7,8,9):phase+=((r>>j)&1)*(k>j)*(1<<(40+j))
    return phase&((1<<50)-1)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--phase',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();began=time.monotonic()
    contract=json.loads(a.phase.read_text());path=Path(contract['seed_table']);record=json.loads(path.read_text())
    angles=np.asarray([int(x)%(1<<50) for x in contract['new_angles_units50']],np.int64);assert len(angles)==35
    C=np.asarray(record['C'],np.int64);seed=np.asarray(record['base_seed'],np.int64)
    rb=record['root_high_bits'];hb=record['reflected_residual_high_bits'];cells=1<<(rb+hb)
    minimum=np.full((cells,7),np.iinfo(np.int64).max,np.int64);invalid=np.zeros((cells,7),np.int64);counts=np.zeros(cells,np.int64)
    for first in range(1,3133453,65536):
        x=np.arange(first,min(first+65536,3133453),dtype=np.int64)
        leading=np.searchsorted(1<<np.arange(22,dtype=np.int64),x,side='right')-1;k=(21-leading)//2;norm=x<<(2*k)
        q=np.sqrt(4*norm).astype(np.int64);assert np.all(q*q<=4*norm) and np.all((q+1)*(q+1)>4*norm)
        v=q-2048;d=2*q+1;h=(16*norm-d*d)//16
        region=((v>>(11-rb))<<hb)|((h^(h>>10))>>(10-hb));counts+=np.bincount(region,minlength=cells)
        target,tol=ps.ra.reference(x)
        for delta in range(7):
            s=seed[v]+delta;product=product_word11_coefficient(C[v],s,h);u=signed_u(product)
            valid=(s>=-16)&(s<16)&(u==balanced_u11(C[v],s,h))&((((product>>15)^(product>>14))&1)==1)
            word=phase_word38(v,u,k,contract['late_k_delta']);phase=fitted_phase38(word,k,angles)
            error=((phase.astype(np.uint64)<<np.uint64(14))-target).view(np.int64)
            margin=tol.astype(np.int64)-np.abs(error);margin[~valid]=-(1<<62)
            np.minimum.at(minimum[:,delta],region,margin)
            invalid[:,delta]+=np.bincount(region[~valid],minlength=cells)
        if (first-1)//65536%12==0:print(json.dumps(dict(inputs_checked=int(x[-1]),seconds=time.monotonic()-began)),flush=True)
    assert counts.sum()==3133452
    old=record['correction_table'];table=[];allowed=[]
    for cell in range(cells):
        choices=[d for d in range(7) if invalid[cell,d]==0]
        assert choices or counts[cell]==0,(cell,invalid[cell].tolist())
        best=max(choices,key=lambda d:(int(minimum[cell,d]),-abs(d-old[cell]))) if counts[cell] else 0
        table.append(best);allowed.append(choices)
    changes=sum(table[i]!=old[i] for i in range(cells) if counts[i])
    margin=min(int(minimum[cell,table[cell]]) for cell in range(cells) if counts[cell])
    out=dict(status='EXACT_FIXED_ANGLE_ROOT11_EXTRA_BIT_CORRECTION_CELL_REFIT_NOT_CIRCUIT',
        C=C.tolist(),base_seed=seed.tolist(),root_high_bits=rb,reflected_residual_high_bits=hb,
        correction_table=table,care_counts=counts.tolist(),allowed_corrections_per_cell=allowed,
        source_seed_table=str(path.resolve()),source_seed_table_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        source_phase=str(a.phase.resolve()),source_phase_sha256=hashlib.sha256(a.phase.read_bytes()).hexdigest(),
        changed_care_cells=changes,selected_minimum_margin_units64=margin,
        per_cell_per_delta_minimum_margin_units64=minimum.tolist(),per_cell_per_delta_physical_failures=invalid.tolist(),
        full_domain_inputs=3133452,selected_physical_failures=0,native_whole_circuit_built=False,
        official_salt_panels_run=0,seconds=time.monotonic()-began,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k not in ('C','base_seed','correction_table','care_counts','allowed_corrections_per_cell','per_cell_per_delta_minimum_margin_units64','per_cell_per_delta_physical_failures')}),flush=True)


if __name__=='__main__':main()
