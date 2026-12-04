"""Verify the chart's fractional-bit-free seed preparation against the physical modular rows."""
from pathlib import Path
import json
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
CAM=HERE.parents[1]/'q43_campaign'
sys.path.insert(0,str(CAM))
from root11_validate import product
from root11_port import chart,N0,COUNT
D=np.load(CAM/'root11_64_chart.npz')
C=D['coefficients'];seed=D['seed']
out={'normalized':0,'wrong_formula':0,'wrong_high':0,'wrong_even_guard':0,'wrong_restored':0,'raw_zero_seed_shift':0}
for off in range(0,COUNT,65536):
    v,h,_=chart(np.arange(N0+off,N0+min(off+65536,COUNT)));c=C[v];s=seed[v]
    raw=product(c,s,h);l=raw&1
    t=(c>>9)&1
    for i in range(8):t ^= ((h>>i)&1)&((c>>(8-i))^(c>>(7-i)))&1
    t ^= ((h>>8)&1)&(c&1)
    m=product(c,s-l,h);rest=product(c,s-l,h,m)
    out['normalized']+=len(h);out['wrong_formula']+=int(np.count_nonzero((t^(s&1))!=l))
    out['wrong_high']+=int(np.count_nonzero((raw>>1)!=(m>>1)))
    out['wrong_even_guard']+=int(np.count_nonzero(m&1))
    out['wrong_restored']+=int(np.count_nonzero(rest!=(((s-l)&63)|((h&2047)<<6))))
    out['raw_zero_seed_shift']+=int(np.count_nonzero((s==0)&(l==1)))
print(out)
(HERE/'precondition.json').write_text(json.dumps(out,indent=2)+'\n')
