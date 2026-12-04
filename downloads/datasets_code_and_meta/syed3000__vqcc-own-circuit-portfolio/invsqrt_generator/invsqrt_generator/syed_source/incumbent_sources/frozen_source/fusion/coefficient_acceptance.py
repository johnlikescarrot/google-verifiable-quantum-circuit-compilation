# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""All-input per-root coefficient accuracy lattice for whole-table resynthesis."""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np
import precision_sensitivity as ps
import coefficient_precision as cp


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--radius',type=int,default=8)
    a=ap.parse_args();started=time.monotonic();_,_,oracle=ps.ra.load_everything()
    old_angles=list(map(int,oracle.ANGLES));bank=json.loads((Path(__file__).parent/'search/root_refit_k1_from27.json').read_text());bank_angles=bank['new_angles_units50']
    offsets=np.arange(-a.radius,a.radius+1,dtype=np.int64);margins=np.full((2,4096,len(offsets)),np.iinfo(np.int64).max,dtype=np.int64)
    failures=np.zeros((2,4096,len(offsets)),np.int64);top_failures=np.zeros((4096,len(offsets)),np.int64)
    inputs=np.zeros(4096,np.int64);oldD=np.asarray(oracle._model.MODEL['D'],np.int64)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    for first in range(1,ps.ra.MAX_X+1,65536):
        stop=min(first+65536,ps.ra.MAX_X+1);xs=np.arange(first,stop,dtype=np.uint64)
        _,chart=oracle._model.phase_units(xs,return_chart=True)
        v=np.asarray(chart['v'],np.int64);h=np.asarray(chart['h'],np.int64);k=np.asarray(chart['flags'],np.int64)
        target,tol=ps.ra.reference(xs);np.add.at(inputs,v,1)
        for column,delta in enumerate(offsets):
            newU,valid,seed=cp.product_for_coefficient(v,h,oldD[v]+delta)
            np.add.at(top_failures[:,column],v,(~valid).astype(np.int64))
            for mode,angles in enumerate((old_angles,bank_angles)):
                word=ps.coarse_word(v,newU,k,extra_k=mode,extra_start=27)
                phase=ps.fitted_phase(word,k,angles)
                error=((phase.astype(np.uint64)<<np.uint64(14))-target).view(np.int64)
                margin=tol.astype(np.int64)-np.abs(error)
                np.minimum.at(margins[mode,:,column],v,margin);np.add.at(failures[mode,:,column],v,(margin<0).astype(np.int64))
        print(json.dumps(dict(checked_inputs=stop-1,seconds=time.monotonic()-started)),flush=True)
        if (stop-1)%262144==0 or stop==ps.ra.MAX_X+1:
            np.savez_compressed(a.out,offsets=offsets,minimum_margins=margins,accuracy_failures=failures,
                product_top_retirement_failures=top_failures,inputs_per_root=inputs,original_D=oldD,
                original_A=np.asarray(oracle._model.MODEL['A'],np.int64),original_S=np.asarray(oracle._model.MODEL['S'],np.int64))
            report=dict(status='EXACT_FULL_DOMAIN_COEFFICIENT_ACCEPTANCE_LATTICE' if stop==ps.ra.MAX_X+1 else 'PARTIAL_COEFFICIENT_ACCEPTANCE_LATTICE',
                inputs_checked=stop-1,offsets=list(map(int,offsets)),phase_modes=['original_t17','banked_selective27'],
                required_product_top_retirement_failures=0,coefficient_values='original_D[root]+offset',
                original_phase_minimum_margin=int(margins[0,:,a.radius].min()),
                banked_phase_minimum_margin=int(margins[1,:,a.radius].min()),
                elapsed_seconds=time.monotonic()-started,official_salt_panels_run=0,
                data_sha256=hashlib.sha256(a.out.read_bytes()).hexdigest(),
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
            a.out.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    assert inputs.sum()==ps.ra.MAX_X and np.all(inputs>0)
    assert margins[0,:,a.radius].min()==124370688 and margins[1,:,a.radius].min()==22968554
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
