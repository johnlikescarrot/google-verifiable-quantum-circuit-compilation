# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own64-row bounded coefficient interpolation and root12 seed contract.

The stored coefficient has12 or13 bits. Numerical D equals the stored
coefficient times2**(13-bits). This module makes no native resource claim.
"""
from pathlib import Path
import argparse
import hashlib
import json
import time
import numpy as np

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def coefficient(A,S,v,bits=13):
    A=np.asarray(A,np.int64);S=np.asarray(S,np.int64);v=np.asarray(v,np.int64)
    lowbits=bits-5;low=A&((1<<lowbits)-1)
    for i in range(6):
        shift=5-i;sign=(v>>i)&1;source=S>>(shift+1)
        carry=(((S>>shift)&1)*(1-sign)+((S>>(shift-1))&1)*sign) if shift else (S&1)*(1-sign)
        low=(low+(1-2*sign)*(source+carry))&((1<<lowbits)-1)
    sign=(v>>5)&1
    wrap=(((A>>(lowbits-1))&1)^sign)*(((low>>(lowbits-1))&1)^sign^1)
    high=((A>>lowbits)+(1-2*sign)*wrap)&31
    return (high<<lowbits)|low


def displacement(S,v):
    S=np.asarray(S,np.int64);v=np.asarray(v,np.int64);answer=np.zeros(np.broadcast_shapes(S.shape,v.shape),np.int64)
    for i in range(6):
        shift=5-i;sign=(v>>i)&1;source=S>>(shift+1)
        carry=(((S>>shift)&1)*(1-sign)+((S>>(shift-1))&1)*sign) if shift else (S&1)*(1-sign)
        answer+=(1-2*sign)*(source+carry)
    return answer


def seed_full(v,D):
    v=np.asarray(v,np.int64);D=np.asarray(D,np.int64);rootclass=(v*(v+1)//2)&7
    seed=-np.ones(np.broadcast_shapes(v.shape,D.shape),np.int64);C=2*D
    for i in range(3):seed+=(2*((rootclass>>i)&1)-1)*((C+(1<<(11-i)))>>(12-i))
    return seed


def make_table(bits=13,even_s=False,s0_frame='free'):
    roots=np.arange(4096,dtype=np.int64);scale=1<<(13-bits)
    ideal=2.0**39/(8193+2*roots).astype(float)**2/scale
    aa=[];ss=[];rows=[]
    for address in range(64):
        v=np.arange(address*64,(address+1)*64,dtype=np.int64);wanted=ideal[v];best=None
        for slope in range(0,1<<(bits-6),2 if even_s else 1):
            if s0_frame != 'free':
                parity=(address>>2)&1
                if s0_frame=='a2mix':parity^=((address>>1)&1)^((address&1)&(((address>>4)^(address>>1))&1))
                if slope&1 != parity:continue
            f=displacement(slope,v);center=(float(np.min(wanted-f))+float(np.max(wanted-f)))/2
            for intercept in (int(np.floor(center)),int(np.ceil(center))):
                if not 0<=intercept<(1<<bits):continue
                physical=coefficient(intercept,slope,v,bits)
                if not np.array_equal(physical,intercept+f):continue
                error=physical-wanted;key=(float(np.max(np.abs(error))),float(np.sum(error*error)),int(slope).bit_count()+int(intercept).bit_count())
                if best is None or key<best[0]:best=(key,intercept,slope)
        assert best is not None,address
        key,A,S=best;aa.append(A);ss.append(S);rows.append(dict(address=address,A=A,S=S,max_real_stored_error=key[0]))
    A=np.asarray(aa,np.int64);S=np.asarray(ss,np.int64)
    stored=coefficient(A[roots>>6],S[roots>>6],roots,bits)
    assert np.array_equal(stored,A[roots>>6]+displacement(S[roots>>6],roots))
    D=scale*stored;seed=seed_full(roots,D)
    assert np.all((seed&1)==(1^((D>>11)&1)^((D>>8)&1)))
    return dict(notice=NOTICE,status='INITIAL64_ROW_MINIMAX_NUMERICAL_TABLE_ONLY',
                root_bits=12,address_bits=6,low_root_bits=6,coefficient_storage_bits=bits,
                coefficient_scale=scale,slope_storage_bits=bits-6,low_window_bits=bits-5,
                even_slope=even_s,S0_reversible_address_frame=s0_frame,A=A.tolist(),S=S.tolist(),stored_coefficient=stored.tolist(),D=D.tolist(),
                seed_full=seed.tolist(),seed_half=(seed//2).tolist(),rows=rows,
                max_real_D_error=float(np.max(np.abs(D-ideal*scale))),
                min_D=int(D.min()),max_D=int(D.max()),min_S=int(S.min()),max_S=int(S.max()),
                coefficient_physical_additive_mismatches=0,seed_LSB_identity_failures=0,
                native_whole_circuit_built=False,phase_accuracy_proved=False,official_panels_run=0)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--bits',type=int,choices=(12,13),default=13)
    ap.add_argument('--s0-frame',choices=('free','a2','a2mix'),default='free')
    ap.add_argument('--even-slope',action='store_true');ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();start=time.monotonic();report=make_table(a.bits,a.even_slope,a.s0_frame)
    report.update(source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),seconds=time.monotonic()-start)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('A','S','D','stored_coefficient','seed_full','seed_half','rows')},indent=2),flush=True)


if __name__=='__main__':main()
