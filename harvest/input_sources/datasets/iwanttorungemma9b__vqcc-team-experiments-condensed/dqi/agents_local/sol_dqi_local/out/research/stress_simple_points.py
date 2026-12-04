"""Additional all-zero/constant/subfield edge cases for the saved simple-point stage."""
import json, time
import numpy as np
import kickmix as km
import simple_point_extraction as S
from pathlib import Path

def main():
    out=S.W/'out/work/simple_points'
    c=km.Circuit.from_file(out/'extract_roundtrip.kmb',format='kmb')
    words=[[km.array([km.q(24*g+j) for j in range(12)]),km.array([km.q(24*g+12+j) for j in range(12)])] for g in range(35)]
    rng=np.random.default_rng(11609);rows=[];t0=time.monotonic()
    cases=[('zero',np.zeros((256,35),dtype=np.uint64)),
           ('one',np.ones((256,35),dtype=np.uint64)),
           ('subfield',rng.integers(0,4096,size=(8192,35),dtype=np.uint64)),
           ('upper_half',rng.integers(0,4096,size=(8192,35),dtype=np.uint64)<<12)]
    for i,(name,values) in enumerate(cases):
        row=S.run(c,words,values,220+i,roundtrip=True);row['case']=name
        assert not any(row[k] for k in ['value_failures','dirty_failures','phase_failures']),row
        rows.append(row);print(json.dumps(row),flush=True)
    (out/'edge_stress.json').write_text(json.dumps({'claim':'harness/measured, not official-verify','rows':rows,'seconds':round(time.monotonic()-t0,2)},indent=2)+'\n')

if __name__=='__main__':main()
