# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Root12 half-scale numerator: seed5/h10 and a signed14-bit product.

The incumbent coefficient D and seed6 are retained. Removing seed bit0
gives floor(seed6/2); that removed bit equals 1 xor D11 xor D8 and therefore
has a Clifford HMR erasure/restoration. The divider receives 2*Uprime.
This file supplies a physical modular model and native component ledger;
it does not assert phase accuracy or whole-circuit correctness.
"""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np
import precision_sensitivity as ps
from root11_product import native_build


def product_word(D,seed,h):
    D=np.asarray(D,np.int64);seed=np.asarray(seed,np.int64);h=np.asarray(h,np.int64)
    word=(seed&31)|((h&1023)<<5);word^=1<<14;parity=(D>>8)&1
    for i in range(10):
        q=(word>>(5+i))&1;shift=8-i
        if shift>0:
            source=D>>(shift+1);upper=(D>>shift)&1;lower=(D>>(shift-1))&1
            carry=((lower^upper)*(q^parity^1))^upper
        elif shift==0:source=D>>1;carry=(D&1)*(q^parity)
        else:source=D;carry=q^parity^1
        mask=(1<<(5+i))-1
        word=(word&~mask)|((word+(1-2*q)*(source+carry))&mask)
    return word^(1<<14)


def balanced_u(D,seed,h):
    D=np.asarray(D,np.int64);q=np.asarray(h,np.int64)+512;F=np.zeros_like(D)
    for i in range(10):
        shift=8-i
        term=(D+(1<<(shift-1)))>>shift if shift>0 else D if shift==0 else 2*D+1
        F+=(2*((q>>i)&1)-1)*term
    return np.asarray(seed,np.int64)-F//2


def signed_u(word):return ((word+8192)&16383)-8192


def half_product_from_chart(chart,seed_mode='floor'):
    D=np.asarray(chart['D'],np.int64);oldseed=np.asarray(chart['seed'],np.int64);h=np.asarray(chart['h'],np.int64)
    assert seed_mode in ('floor','ceil')
    seed=(oldseed+int(seed_mode=='ceil'))//2
    return signed_u(product_word(D,seed,h))


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--seed-mode',choices=('floor','ceil'),default='floor')
    ap.add_argument('--cap',type=int,default=46);ap.add_argument('--forward-owners',type=int,default=43)
    ap.add_argument('--inverse-owners',type=int,default=41);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);began=time.monotonic()
    f,p,ft,pt,fc,pc=native_build(a.cap,a.forward_owners,True,0,a.inverse_owners,10)
    f.to_file(str(a.out/'forward.kmb'),format='kmb');p.to_file(str(a.out/'roundtrip.kmb'),format='kmb')
    (a.out/'forward.kmx').write_text(ft);(a.out/'roundtrip.kmx').write_text(pt)
    report=dict(status='ROOT12_HALF_NUMERATOR_NATIVE_COMPONENT_AND_INTEGER_MODEL_ONLY',Q=p.num_qubits,
        forward_owners=a.forward_owners,inverse_owners=a.inverse_owners,
        forward_Toffolis=fc['mean_numeric']['toffoli_like'],
        inverse_Toffolis=pc['mean_numeric']['toffoli_like']-fc['mean_numeric']['toffoli_like'],
        original_product_total=223,seed_mode=a.seed_mode,seed_floor_removal_is_affine=True,
        ceil_seed_adjustment_not_priced=a.seed_mode=='ceil',whole_circuit_built=False,phase_accuracy_proved=False,
        official_salt_panels_run=0,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        native_source_sha256=hashlib.sha256((Path(__file__).parent/'root11_product.py').read_bytes()).hexdigest())
    _,_,oracle=ps.ra.load_everything();Dtable=np.asarray(oracle._model.MODEL['C'],np.int64)//2
    seedtable=np.asarray(oracle._model.MODEL['U0'],np.int64);v=np.arange(4096,dtype=np.int64)
    prediction=1^((Dtable>>11)&1)^((Dtable>>8)&1)
    report['seed_lsb_identity_root_mismatches']=int(np.sum(prediction!=(seedtable&1)))
    checks=dict(inputs=0,physical_balanced_mismatches=0,top_retirement_failures=0,
                seed_range=[100,-100],Uprime_range=[100000,-100000],first_bad_n=None,first_top_bad_n=None)
    digest=hashlib.sha256()
    for start in range(1<<20,1<<22,65536):
        n=np.arange(start,min(start+65536,1<<22),dtype=np.int64);Q=np.sqrt(16*n).astype(np.int64)
        assert np.all(Q*Q<=16*n) and np.all((Q+1)*(Q+1)>16*n)
        v=Q-4096;d=2*Q+1;h=(64*n-d*d)//64;D=Dtable[v]
        seed=(seedtable[v]+int(a.seed_mode=='ceil'))//2
        word=product_word(D,seed,h);physical=signed_u(word);balanced=balanced_u(D,seed,h)
        bad=np.flatnonzero(physical!=balanced);topbad=np.flatnonzero((((word>>14)^(word>>13))&1)!=1)
        checks['inputs']+=len(n);checks['physical_balanced_mismatches']+=len(bad);checks['top_retirement_failures']+=len(topbad)
        if len(bad) and checks['first_bad_n'] is None:checks['first_bad_n']=int(n[bad[0]])
        if len(topbad) and checks['first_top_bad_n'] is None:checks['first_top_bad_n']=int(n[topbad[0]])
        for key,values in [('seed',seed),('Uprime',physical)]:
            checks[key+'_range'][0]=min(checks[key+'_range'][0],int(values.min()));checks[key+'_range'][1]=max(checks[key+'_range'][1],int(values.max()))
        digest.update(physical.astype('<i8').tobytes())
    checks['Uprime_sha256']=digest.hexdigest();report.update(full_normalized_model=checks,seconds=time.monotonic()-began)
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
