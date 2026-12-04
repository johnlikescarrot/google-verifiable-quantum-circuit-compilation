# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Root11 numerical contract with one or more extra coefficient bits.

This is an architecture screen only. It does not assume that wider coefficient
or slope words fit the incumbent ownership schedule or metadata erasures.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import root11_product as old

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def product(C,seed,h,bits=1):
    C=np.asarray(C,np.int64);seed=np.asarray(seed,np.int64);h=np.asarray(h,np.int64)
    word=(seed&31)|((h&2047)<<5);word^=1<<15;parity=(C>>(8+bits))&1
    for i in range(11):
        q=(word>>(5+i))&1;shift=8+bits-i
        if shift>0:
            source=C>>(shift+1);upper=(C>>shift)&1;lower=(C>>(shift-1))&1
            carry=((lower^upper)*(q^parity^1))^upper
        elif shift==0:source=C>>1;carry=(C&1)*(q^parity)
        elif shift==-1:source=C;carry=q^parity^1
        elif shift==-2:source=2*C;carry=0
        else:raise AssertionError(shift)
        mask=(1<<(5+i))-1;word=(word&~mask)|((word+(1-2*q)*(source+carry))&mask)
    return word^(1<<15)


def balanced(C,seed,h,bits=1):
    C=np.asarray(C,np.int64);q=np.asarray(h,np.int64)+1024;F=np.zeros_like(C)
    for i in range(11):
        shift=8+bits-i
        term=(C+(1<<(shift-1)))>>shift if shift>0 else C if shift==0 else 2*C+1 if shift==-1 else 4*C
        F+=(2*((q>>i)&1)-1)*term
    return np.asarray(seed,np.int64)-F//2


def seed_values(C,bits=1,mode='template'):
    v=np.arange(2048,dtype=np.int64);p=(v*(v+1)//2)&1;C=np.asarray(C,np.int64)
    if mode=='rounded':return np.rint((8*p-7)*C/(1<<(12+bits))).astype(np.int64)
    assert mode=='template'
    return -((C+(1<<(11+bits)))>>(12+bits))-((C+(1<<(10+bits)))>>(11+bits))+(2*p-1)*((C+(1<<(9+bits)))>>(10+bits))


def coefficient_model(bits,kernel):
    v=np.arange(2048,dtype=np.int64);ideal=(1<<(37+bits))/(2*v+4097).astype(float)**2
    if kernel=='nearest':return np.rint(ideal).astype(np.int64),None,None
    A=[];S=[];C=[];r=np.arange(16,dtype=np.int64)
    for address in range(128):
        y=ideal[address*16:address*16+16];best=None
        for slope in range(64<<bits):
            if kernel=='single':f=(slope*(15-2*r)+8)//16
            else:
                assert kernel=='bounded';f=np.zeros(16,np.int64)
                for i in range(4):
                    shift=3-i;sign=(r>>i)&1
                    carry=(((slope>>shift)&1)*(1-sign)+((slope>>(shift-1))&1)*sign) if shift else (slope&1)*(1-sign)
                    f+=(1-2*sign)*((slope>>(shift+1))+carry)
            center=(float((y-f).min())+float((y-f).max()))/2
            for intercept in (int(np.floor(center)),int(np.ceil(center))):
                c=intercept+f;error=c-y;key=(float(np.max(np.abs(error))),float(np.sum(error**2)))
                if best is None or key<best[0]:best=(key,intercept,slope,c)
        _,aa,ss,cc=best;A.append(aa);S.append(ss);C.extend(map(int,cc))
    return np.asarray(C,np.int64),A,S


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--bits',type=int,choices=(0,1,2),default=1)
    ap.add_argument('--kernel',choices=('nearest','single','bounded'),default='bounded');ap.add_argument('--seed-mode',choices=('rounded','template'),default='template')
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    C,A,S=coefficient_model(a.bits,a.kernel);seed=seed_values(C,a.bits,a.seed_mode)
    if a.bits==0:
        h=np.arange(-1024,1024);assert np.array_equal(product(C,seed,h,0),old.product_word11_coefficient(C,seed,h))
        assert np.array_equal(balanced(C,seed,h,0),old.balanced_u11(C,seed,h))
    v=np.arange(2048);ideal=(1<<(37+a.bits))/(2*v+4097).astype(float)**2
    out=dict(notice=NOTICE,status='ROOT11_EXTRA_COEFFICIENT_BITS_NUMERICAL_TABLE_ONLY',coefficient_extra_bits=a.bits,kernel=a.kernel,seed_mode=a.seed_mode,
        C=C.tolist(),A=A,S=S,base_seed=seed.tolist(),coefficient_maximum_real_error=float(np.max(np.abs(C-ideal))),
        coefficient_maximum_error_in_old_units=float(np.max(np.abs(C-ideal))/(1<<a.bits)),native_circuit=False)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k not in ['C','A','S','base_seed','notice']}),flush=True)


if __name__=='__main__':main()
