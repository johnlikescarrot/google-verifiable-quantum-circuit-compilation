# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Apply the new half-numerator architecture to frozen root11/C14 tables.

The C14 route previously failed the cost frontier. A shorter seed4/h11
product may recover an owner and arithmetic, so this first checks the exact
physical model before any native work or phase fitting is authorized.
"""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def product(C,seed,h):
    C=np.asarray(C,np.int64);seed=np.asarray(seed,np.int64);h=np.asarray(h,np.int64)
    word=(seed&15)|((h&2047)<<4);word^=1<<14;parity=(C>>10)&1
    for i in range(11):
        q=(word>>(4+i))&1;shift=10-i
        if shift:
            source=C>>(shift+1);upper=(C>>shift)&1;lower=(C>>(shift-1))&1
            carry=((lower^upper)*(q^parity^1))^upper
        else:source=C>>1;carry=(C&1)*(q^parity)
        mask=(1<<(4+i))-1;word=(word&~mask)|((word+(1-2*q)*(source+carry))&mask)
    return word^(1<<14)


def balanced(C,seed,h):
    q=np.asarray(h,np.int64)+1024;F=np.zeros_like(q)
    for i in range(11):
        shift=10-i;term=(C+(1<<(shift-1)))>>shift if shift else C
        F+=(2*((q>>i)&1)-1)*term
    return seed-F//2


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--contract',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--cell8-adjustment',type=int,default=0)
    a=ap.parse_args();started=time.monotonic()
    record=json.loads(a.contract.read_text());Ctable=np.asarray(record['C'],np.int64)
    seeds=np.asarray(record['base_seed'],np.int64);delta=np.asarray(record['correction_table'],np.int64)
    rb=record['root_high_bits'];hb=record['reflected_residual_high_bits'];delta[8]+=a.cell8_adjustment
    cases=[dict(rounding=name,physical_mismatches=0,top_failures=0,seed_overflows=0,p_retirement_failures=0,
                common_shift_low=-float('inf'),common_shift_high=float('inf'),first_bad=None,Uprime_range=[100000,-100000])
           for name in ('floor','ceil')]
    hashes=[hashlib.sha256(),hashlib.sha256()]
    for lo in range(1<<20,1<<22,65536):
        n=np.arange(lo,min(lo+65536,1<<22),dtype=np.int64);q=np.sqrt(4*n).astype(np.int64)
        assert np.all(q*q<=4*n) and np.all(4*n<(q+1)*(q+1))
        v=q-2048;d=2*q+1;h=(16*n-d*d)//16;region=((v>>(11-rb))<<hb)|((h^(h>>10))>>(10-hb))
        oldseed=seeds[v]+delta[region];C=Ctable[v];p=(v*(v+1)//2)&1
        ideal=2.0**23*d/np.sqrt(n)-2.0**25;tol=2*(1+ideal/2.0**25)
        for case,digest in zip(cases,hashes):
            seed=(oldseed+int(case['rounding']=='ceil'))//2;w=product(C,seed,h);u=((w+8192)&16383)-8192
            bad=np.flatnonzero(u!=balanced(C,seed,h));top=np.flatnonzero((((w>>14)^(w>>13))&1)!=1)
            case['physical_mismatches']+=len(bad);case['top_failures']+=len(top)
            case['seed_overflows']+=int(np.sum((seed<-8)|(seed>7)));case['p_retirement_failures']+=int(np.sum(p!=(1^((seed>>3)&1))))
            if len(bad) and case['first_bad'] is None:case['first_bad']=int(n[bad[0]])
            case['common_shift_low']=max(case['common_shift_low'],float(np.max(ideal-u-tol)))
            case['common_shift_high']=min(case['common_shift_high'],float(np.min(ideal-u+tol)))
            case['Uprime_range'][0]=min(case['Uprime_range'][0],int(u.min()));case['Uprime_range'][1]=max(case['Uprime_range'][1],int(u.max()))
            digest.update(u.astype('<i8').tobytes())
    for case,digest in zip(cases,hashes):
        low=case.pop('common_shift_low');high=case.pop('common_shift_high')
        case.update(common_Uprime_shift=(low+high)/2,minimum_Uprime_margin=(high-low)/2,Uprime_sha256=digest.hexdigest())
    report=dict(notice=NOTICE,status='ROOT11_HALF_NUMERATOR_PHYSICAL_AND_RATIONAL_SCREEN_ONLY',
                normalized_inputs=3*(1<<20),contract=str(a.contract),contract_sha256=hashlib.sha256(a.contract.read_bytes()).hexdigest(),
                cases=cases,cell8_adjustment=a.cell8_adjustment,native_circuit_built=False,native_cost_measured=False,native_phase_proved=False,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),seconds=time.monotonic()-started)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
