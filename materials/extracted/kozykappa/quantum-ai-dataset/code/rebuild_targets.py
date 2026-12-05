"""Rebuild the exact oracle and labelled examples from bundled numeric inputs.
Usage: python rebuild_targets.py --competition /path/to/competition --atlas /path/to/atlas --output /path/to/new-targets
"""
import argparse,json,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--competition',required=True)
    p.add_argument('--atlas',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();root=Path(a.atlas);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    sys.path[:0]=[str(Path(a.competition)/'kickmix'),str(Path(a.competition)/'verifiers'),str(root/'code')]
    import numpy as np
    from atlas_data import fusion_oracle,dqi_examples,check_dqi_labels
    import kickmix as km
    from dqi import verify_submission_dqi as D
    with np.load(root/'fusion/selected_coefficients.npz',allow_pickle=False) as z:
        coeff=z['table'];config=z['config'].tolist();drop=z['drop'].tolist()
    data=fusion_oracle(np.arange(1,3133453,dtype=np.uint64),coeff,config,drop)
    error=np.abs((data['selected_phase_units']-data['reference_phase_units']).view(np.int64)).astype(np.uint64)
    assert (error<data['tolerance_units']).all()
    np.savez_compressed(out/'all_inputs.npz',**data)
    tables=D.FieldTables(km.GF2Field(12));cases=dqi_examples(np.random.default_rng(2026102301),1024,tables=tables)
    check_dqi_labels(cases,tables);np.savez_compressed(out/'weighted_examples.npz',**cases)
    print(json.dumps(dict(status='PASS',fusion_rows=len(data['x']),decoder_rows=1024)))
if __name__=='__main__':main()
