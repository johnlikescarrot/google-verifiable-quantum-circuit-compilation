# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Late-pair flag phases paid on return and zero tests fused into inverse norms."""
from pathlib import Path
import json,random,time
import reopen_late_pair_controller as Old
from coherent_border import toggle_zero
from zero_erasure import erase
km,Seam=Old.km,Old.Seam

def inverse_with_zero(b,Z,flag,closed=False):
    function=Seam.Div.A.inverse_closed if closed else Seam.Div.A.inverse_deferred
    namespace=function.__globals__
    if 'Arithmetic' in namespace:namespace=namespace['Arithmetic'].__dict__
    original=namespace['init_norm'];calls=0
    def observe(builder,lo,hi,delta):
        nonlocal calls
        norm=original(builder,lo,hi,delta)
        assert tuple(lo)==tuple(Z[:12]) and tuple(hi)==tuple(Z[12:])
        toggle_zero(builder,norm,flag);calls+=1
        return norm
    namespace['init_norm']=observe
    try:result=function(b,Z)
    finally:namespace['init_norm']=original
    assert calls==1
    return result

def prefix(b,N,D,Z,previous,first=False):
    mask=None
    if first:f=previous
    else:
        mask=b.alloc_bits(1);b.hmr(previous,mask);b.free(previous);f=b.alloc_qubits(1)
    toggle_zero(b,N,f[0]);b.ccx(f[0],D,N)
    division=Seam.S.divide_pair_prefix(b,N,D,Z);b.cx(D[12:],Z[:12])
    # The selected-first-zero flip changes only H0's low coordinate, so
    # it commutes with the derivative correction and can precede inv0.
    b.cx(f[0],D[0]);inverse=inverse_with_zero(b,Z,f[0])
    return dict(flag=f,division=division,inverse=inverse,first=first,previous_mask=mask)

def closing(b,N,D,Z,record,next_words=(),next_inputs=(),*,retain_child=False):
    f=record['flag'];inverse_with_zero(b,Z,f[0],True)
    Seam.Div.A.repay_source_masks(b,Z,record['inverse']);b.cx(f[0],D[0])
    b.cx(D[12:],Z[:12]);Seam.closing(b,N,D,Z,record['division'],next_words,next_inputs,retain_child=retain_child)
    b.ccx(f[0],D,N);erase(b,N,f)
    if record['first']:previous=f
    else:
        b.free(f);previous=b.alloc_qubits(1);toggle_zero(b,D,previous[0])
        b.cz(record['previous_mask'],previous);b.free(record['previous_mask']);record['previous_mask']=None
    return previous

def main():
    # The same independently specified profiles and arbitrary diagonal probes
    # are used, including the first-boundary Dzero active-head case.
    oldprefix,oldclose,oldfile=Old.prefix,Old.closing,Old.__file__
    Old.prefix=prefix;Old.closing=closing;Old.__file__=str(Path(__file__))
    original=Old.main
    # The old harness asserts its old census. Use an exact small wrapper
    # to replace only that asserted constant in our own owned harness source.
    source=Path(oldfile).read_text()
    start=source.index('def main():');stop=source.index("if __name__=='__main__':main()")
    body=source[start:stop].replace('1401+(139 if first else 184)','1401+(115 if first else 138)')
    body=body.replace('128 if first else 162','104 if first else 127')
    body=body.replace('PASS_NATIVE_LATE_PAIR_ROLLING_CONTROLLER','PASS_NATIVE_BATCHED_LATE_PAIR_ROLLING_CONTROLLER')
    try:
        exec(compile(body,str(Path(__file__)), 'exec'),Old.__dict__)
        Old.main()
    finally:Old.prefix,Old.closing,Old.__file__,Old.main=oldprefix,oldclose,oldfile,original

if __name__=='__main__':main()
