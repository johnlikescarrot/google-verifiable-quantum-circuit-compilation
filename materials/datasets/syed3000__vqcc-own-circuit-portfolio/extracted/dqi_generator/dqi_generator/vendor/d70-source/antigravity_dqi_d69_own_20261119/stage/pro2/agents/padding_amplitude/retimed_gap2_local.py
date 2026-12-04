# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Run the raw local factor after the existing source flag retirement.

Its current/prior quotient words and RHS heads are disjoint from the raw
source route and low-bank exchange.  It therefore needs no early flag
HMR/requery roundtrip.  Source arithmetic and all admitted modes are intact.
"""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import io
import json
import random
import sys
import time

import typed_three_level_single_moment as T

A=T.A;B=T.B
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NOTICE=Path(__file__).read_text().splitlines()[0][2:]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def retimed(C,original,builder,A0,B0,rhss,monic,inverse,previous=None,context=None,closing=False):
    n=len(B0);W=sys.modules['transpose14_window']
    if monic or context is None or previous is None or n==1 or n in W.WINDOWS:
        return original(builder,A0,B0,rhss,monic,inverse,previous,context,closing)
    assert not previous[3]
    assert len(A0)==n+1 and all(len(r)==n for r in rhss)
    flag=builder.alloc_qubits(1);C.toggle_zero(builder,B0[-1],flag[0])
    if closing:
        incoming=context.flags.pop(n);builder.cz(incoming,flag);builder.free(incoming)
    virtual=n>4
    def route(right):
        if virtual:builder.cswap(flag[0],B0[-1],B0[-2])
        else:C.rotate(builder,B0,flag[0],right)
    def lower():
        if virtual:C.virtual.lower(builder,B0[:-1],rhss,flag[0])
        else:C.lower_border(builder,B0,rhss)
    def upper():
        if virtual:C.virtual.upper(builder,B0[:-1],rhss,flag[0])
        else:C.upper_border(builder,B0,rhss)
    heads=[r[-1] for r in rhss];low=A0[:-2]
    quotient=(heads,A0[-2],A0[-1],False)
    local_words=[A0[-1],previous[1],previous[2],*heads,*previous[0]]
    source_low=set(q for word in low+B0[:-1] for q in word)
    assert not source_low&set(q for word in local_words for q in word)
    route(True);beta=B0[-1];reciprocal=C.compact_inverse_twelve(builder,beta)
    C.accept_debt(builder,reciprocal,n,context,closing)
    C.scale(builder,heads,beta,reciprocal,inverse)
    (lower if inverse else upper)()
    if virtual:debt=C.virtual.source_forward(builder,A0,B0,reciprocal,flag[0],True)
    else:
        C.source_division(builder,A0,B0,reciprocal,False)
        debt=C.erase_inverse_word(builder,beta,reciprocal,True)
    route(False);C.swap_low(builder,low,B0[:-1],flag[0])
    flag_debt=builder.alloc_bits(1);builder.hmr(flag,flag_debt);builder.free(flag)
    # The raw local map does not read a low source coefficient.  The old
    # early_route query served only to bring the same flag to this point.
    if inverse:C.local(builder,A0,B0,rhss,previous,True,context,closing)
    C.frame(builder,B0,low,[r[:-1] for r in rhss],False,inverse,quotient,context,closing)
    if not inverse:C.local(builder,A0,B0,rhss,previous,False,context,closing)
    flag=builder.alloc_qubits(1);C.toggle_zero(builder,B0[-1],flag[0])
    C.pay_local_flag(builder,B0[-1],flag,n,context,closing)
    builder.cz(flag_debt,flag);builder.free(flag_debt)
    C.swap_low(builder,low,B0[:-1],flag[0]);route(True)
    if virtual:reciprocal=C.virtual.source_reverse(builder,A0,B0,flag[0])
    else:
        reciprocal=C.compact_inverse_twelve(builder,beta)
        C.source_division(builder,A0,B0,reciprocal,False,True)
    C.repay_inverse_mask(builder,reciprocal,debt)
    (upper if inverse else lower)()
    C.scale(builder,heads,beta,reciprocal,inverse)
    C.finish_reciprocal(builder,beta,reciprocal,n,context,closing)
    route(False)
    if not closing:
        assert n not in context.flags
        mask=builder.alloc_bits(1);builder.hmr(flag,mask);context.flags[n]=mask
    else:C.erase_zero(builder,B0[-1],flag)
    builder.free(flag)


@contextmanager
def binding(R):
    C=R.Core;old=C.frame
    def frame(*args,**kwargs):return retimed(C,old,*args,**kwargs)
    C.frame=frame
    try:yield
    finally:C.frame=old


def native(R,n):
    with binding(R):built=A.build_small(R,n)
    rows=A.fixtures(n);km,np=R.km,R.np
    bits=lambda key:np.asarray([[bool(v>>j&1) for v in row[key] for j in range(12)] for row in rows],dtype=bool).T
    before,middle=bits('input'),bits('output');rng=random.Random(20261116154800+n)
    masks=np.asarray([[bool(rng.getrandbits(1)) for _ in rows] for _ in range(852)],dtype=bool)
    phase=((middle&masks).sum(axis=0)&1).astype(bool);i,j,k=built['probe'];phase^=middle[i]&middle[j]&middle[k]
    checks=[]
    for seed in (20261116154901,20261116154902):
        for stage,body,want in (('inverse_bezout',built['prefix'],middle),('return',built['circuit'],before)):
            sim=km.Simulator(batch_size=8,seed=seed);sim.use_same_registers_as(built['circuit'])
            sim.write_across_shots(built['data'],before);sim.write_across_shots(built['masks'],masks);sim.do(body)
            errors=dict(values=int(np.count_nonzero(sim.read_across_shots(built['data'])^want)),
                        masks=int(np.count_nonzero(sim.read_across_shots(built['masks'])^masks)),
                        helpers=int(np.count_nonzero(sim.read_across_shots([km.q(j) for j in range(852,877)]))))
            if stage=='return':errors['phase']=int(np.count_nonzero(sim.read_phase_flipped_across_shots()^phase))
            assert not any(errors.values()),(n,seed,stage,errors);checks.append(dict(seed=seed,stage=stage,**errors))
    one,two=io.BytesIO(),io.BytesIO();built['circuit'].to_file(one,format='kmb')
    with binding(R):A.build_small(R,n)['circuit'].to_file(two,format='kmb')
    assert one.getvalue()==two.getvalue();path=HERE/f'retimed_gap2_local_n{n}.kmb';assert not path.exists();path.write_bytes(one.getvalue())
    with binding(R):count=A.build_small(R,n,True)
    prior=A.build_small(R,n,True);assert prior['T']-count['T']==11*(n-2)
    return dict(classification='MEASURED_ACTUAL_GAP2_LOCAL_RETIMING_NATIVE',n=n,**count,previous=prior,
                saving_T=prior['T']-count['T'],cases=8,HMR_seeds=2,fixtures=rows,checks=checks,
                native_path=str(path.relative_to(ROOT)),native_sha256=sha(path),native_bytes=len(one.getvalue()),byte_reproduced=True)


def census(R):
    b=R.CountingBuilder(877);words=[b.create_quantum_register(12,f'actual_retimed_gap2_field_{j}') for j in range(71)]
    old=R.Monic.evaluate_low;aliases=[]
    for module in list(sys.modules.values()):
        if module is not None:
            for name,value in list(vars(module).items()):
                if value is old:aliases.append((module,name,value));setattr(module,name,lambda *a,**kw:None)
    try:
        with T.binding(),binding(R):
            record=A.prefix(b,words[:36],words[36:],R);pre=b.T;A.closing(b,words[:36],words[36:],record,R)
    finally:
        for module,name,value in aliases:setattr(module,name,value)
    assert (b.T,b.Q,b.num_allocated_qubits)==(121162,877,852)
    return dict(classification='MEASURED_ACTUAL_FULL35_INHERITED_COUNTER',T=b.T,prefix_T=pre,return_T=b.T-pre,Q=b.Q,
                previous_T=121272,saving_T=110,removed_queries=10,source_products_unchanged=True,
                typed_windows_unchanged=[17,14],full_native_emitted=False)


def main():
    began=time.monotonic();out=Path(__file__).with_suffix('.json');assert not out.exists()
    R=B.Shared.S.Old.setup();small=[native(R,n) for n in (3,5)];full=census(R)
    report=dict(notice=NOTICE,status='PASS_EXACT_RAW_LOCAL_RETIMING_WITH_GAP2_SEMANTICS',source_sha256=sha(__file__),
                natives=small,full35=full,
                commutation='The actual current and previous quotient heads and both RHS heads are disjoint from route(False) and swap_low. The raw local map reads no B coefficient in this nonmonic branch.',
                mask_ownership='The same source flag debt is measured after the source low-bank route; the existing post-recursion query pays it and the child local debt. No early_route flag mask or duplicate query is created.',
                exclusions=['No source-product or polynomial-bank exchange is removed.',
                    'No whole-width narrowing claim: actual25-helper beta/source epochs remain.',
                    'All inherited gap2 and typed-window101 restrictions remain.'],
                bindings={str(p.relative_to(ROOT)):sha(p) for p in (Path(T.__file__),Path(A.__file__))},
                complete_decoder=False,whole_gain_credited=0,seconds=time.monotonic()-began)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],source_sha256=report['source_sha256'],full35=full,
                         natives=[{k:r[k] for k in ('n','T','Q','saving_T','native_sha256')} for r in small],seconds=report['seconds'])),flush=True)


if __name__=='__main__':main()
