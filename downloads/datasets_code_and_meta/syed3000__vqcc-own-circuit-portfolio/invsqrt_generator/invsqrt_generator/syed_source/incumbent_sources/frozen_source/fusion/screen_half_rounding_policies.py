# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""All512 half-product rounding policies: favorable full-domain rational rank.

The closed formula and a continuous common numerator shift are used for
ranking only. Physical modular wrapping, native phases and cost are later
gates. This is not a native circuit qualification.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import precision_sensitivity as ps
import root12_half_product as hp

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();start=time.time()
    _,_,o=ps.ra.load_everything();N=ps.ra.MAX_X;base=np.empty(N,np.int16);terms=np.empty((8,N),np.int8);last=np.empty(N,np.int8)
    target=np.empty(N,np.float64);tol=np.empty(N,np.float64)
    for lo in range(0,N,65536):
        hi=min(lo+65536,N);xs=np.arange(lo+1,hi+1,dtype=np.uint64);_,ch=o._model.phase_units(xs,return_chart=True)
        D=np.asarray(ch['D'],np.int64);h=np.asarray(ch['h'],np.int64);seed=np.asarray(ch['seed'],np.int64)//2;q=h+512
        base[lo:hi]=hp.balanced_u(D,seed,h);p=(D>>8)&1
        for i in range(8):
            s=8-i;lower=(D>>(s-2))&1 if s>=2 else np.zeros(len(D),np.int64)
            terms[i,lo:hi]=(lower-((D>>(s-1))&1))*(1-p-((q>>i)&1))
        last[lo:hi]=((q>>9)&1)+p-1
        d=2*np.asarray(ch['v'],np.int64)+8193;n=np.asarray(ch['n'],np.int64)
        target[lo:hi]=(2.0**23)*d/np.sqrt(n)-2.0**26;tol[lo:hi]=4*(1+target[lo:hi]/(2.0**26))
    records=[]
    for last_zero in (False,True):
        value=base.astype(np.int16)+(last if last_zero else 0);previous=0
        for index in range(256):
            mask=index^(index>>1)
            if index:
                change=mask^previous;bit=change.bit_length()-1
                if mask&change:value+=terms[bit]
                else:value-=terms[bit]
            previous=mask;difference=target-value
            low=float(np.max(difference-tol));high=float(np.min(difference+tol));shift=(low+high)/2;margin=(high-low)/2
            error=np.abs(value+shift-target)/tol;worst=int(np.argmax(error))
            records.append(dict(rounding_mask=mask,last_zero=last_zero,common_Uprime_shift=shift,minimum_Uprime_margin=margin,
                rational_violations_after_common_shift=int(np.sum(error>1)),worst_relative_error=float(error[worst]),worst_x=worst+1))
        print(json.dumps(dict(last_zero=last_zero,policies=len(records),seconds=time.time()-start)),flush=True)
    records.sort(key=lambda z:(-z['minimum_Uprime_margin'],z['rational_violations_after_common_shift']))
    report=dict(notice=NOTICE,status='FULL_DOMAIN512_POLICY_RATIONAL_CLOSED_FORM_SCREEN_ONLY',full_domain_inputs=N,
        physical_modular_invariants_checked=False,native_phase_checked=False,policies=records,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),seconds=time.time()-start)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
    for row in records[:12]:print(json.dumps(row),flush=True)


if __name__=='__main__':main()
