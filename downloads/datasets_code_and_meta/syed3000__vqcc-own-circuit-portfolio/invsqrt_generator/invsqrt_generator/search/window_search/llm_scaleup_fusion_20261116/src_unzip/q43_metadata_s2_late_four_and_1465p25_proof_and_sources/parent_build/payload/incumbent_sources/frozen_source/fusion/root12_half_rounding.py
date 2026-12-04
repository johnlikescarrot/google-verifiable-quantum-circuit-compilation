# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Equal-cost rounding policies for the half-scale root12 product.

For each positive-shift row, either adjacent discarded coefficient bit may
choose the integer tie. The physical recurrence is checked independently
against its closed change; numerical phase accuracy is a separate gate.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import precision_sensitivity as ps
import root12_half_product as base


def product_word(D,seed,h,rounding_mask=0,last_zero=False):
    D=np.asarray(D,np.int64);seed=np.asarray(seed,np.int64);h=np.asarray(h,np.int64)
    assert 0<=rounding_mask<256
    word=(seed&31)|((h&1023)<<5);word^=1<<14;parity=(D>>8)&1
    for i in range(10):
        q=(word>>(5+i))&1;shift=8-i
        if shift>0:
            source=D>>(shift+1);upper=(D>>shift)&1
            low_index=shift-1-int(bool(rounding_mask>>i&1));lower=(D>>low_index)&1 if low_index>=0 else 0
            carry=((lower^upper)*(q^parity^1))^upper
        elif shift==0:source=D>>1;carry=(D&1)*(q^parity)
        else:source=D;carry=0 if last_zero else q^parity^1
        mask=(1<<(5+i))-1
        word=(word&~mask)|((word+(1-2*q)*(source+carry))&mask)
    return word^(1<<14)


def balanced_u(D,seed,h,rounding_mask=0,last_zero=False):
    D=np.asarray(D,np.int64);q=np.asarray(h,np.int64)+512;parity=(D>>8)&1
    answer=base.balanced_u(D,seed,h)
    for i in range(8):
        if rounding_mask>>i&1:
            shift=8-i;old=(D>>(shift-1))&1;new=(D>>(shift-2))&1 if shift>=2 else 0
            answer+=(new-old)*(1-parity-((q>>i)&1))
    if last_zero:answer+=((q>>9)&1)+parity-1
    return answer


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--masks',default='0,85,170,255')
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    _,_,oracle=ps.ra.load_everything();Dtable=np.asarray(oracle._model.MODEL['C'],np.int64)//2
    stable=np.asarray(oracle._model.MODEL['U0'],np.int64)//2
    cases=[dict(rounding_mask=int(mask),last_zero=last,inputs=0,mismatches=0,top_failures=0,first_bad_n=None)
           for mask in a.masks.split(',') for last in (False,True)]
    for start in range(1<<20,1<<22,65536):
        n=np.arange(start,min(start+65536,1<<22),dtype=np.int64);Q=np.sqrt(16*n).astype(np.int64)
        v=Q-4096;d=2*Q+1;h=(64*n-d*d)//64;D=Dtable[v];seed=stable[v]
        for row in cases:
            word=product_word(D,seed,h,row['rounding_mask'],row['last_zero']);u=base.signed_u(word)
            desired=balanced_u(D,seed,h,row['rounding_mask'],row['last_zero'])
            bad=np.flatnonzero(u!=desired);top=np.flatnonzero((((word>>14)^(word>>13))&1)!=1)
            row['inputs']+=len(n);row['mismatches']+=len(bad);row['top_failures']+=len(top)
            if len(bad) and row['first_bad_n'] is None:row['first_bad_n']=int(n[bad[0]])
    report=dict(status='HALF_PRODUCT_ROUNDING_POLICY_PHYSICAL_MODEL_ONLY',cases=cases,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),official_salt_panels_run=0)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
