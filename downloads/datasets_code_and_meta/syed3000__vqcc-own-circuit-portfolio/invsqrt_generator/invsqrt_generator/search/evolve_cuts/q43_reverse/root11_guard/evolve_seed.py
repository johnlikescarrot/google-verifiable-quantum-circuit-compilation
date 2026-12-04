"""Archive verified Q43 mutations of the fractional-seed correction on the actual modular product."""
from compile_guard import *
import compile_guard as base
from datetime import datetime, timezone
orig=base.compile_all
def halfinc(ctrl,w,down,free):
    # Gate all four high digits; both seed signs are invariant across the +/-1 correction.
    z=([x(k) for k in w] if down else [])
    for j in reversed(range(len(w))):
        z+=mc([ctrl]+w[:j],w[j],False)
    if down:z+=[x(k) for k in w]
    return z
def narrowed():return ([cx(W[0],E)]+low(E)+plus(E,W[:5],True)+[f'HMR q{E} b{M}'],[cx(W[0],E)]+sigma(E)+[f'Z q{E} if b{M}']+plus(E,W[:5],False)+[f'HMR q{E} b{M+1}',f'Z q{W[0]} if b{M+1}']+low(None,M+1))
def borrow():
    # Save the forward control record until the true seed parity is reconstructed on return.
    b=42
    z=[cx(W[0],E)]+low(E)+[cx(E,W[0]),ccx(E,W[0],b),f'HMR q{E} b{M}']
    wa=W[1:5]
    # E is a true clean lane now. Hold the low two-control prefix through the three top toggles.
    z += [x(k) for k in wa]+[ccx(b,wa[0],E)]+mc([E,wa[1],wa[2]],wa[3],False)+[ccx(E,wa[1],wa[2]),cx(E,wa[1]),f'HMR q{E} b{M+2}',f'CZ q{b} q{wa[0]} if b{M+2}',cx(b,wa[0])]+[x(k) for k in wa]+[f'HMR q{b} b{M+5}']
    p=[cx(W[0],E)]+sigma(E)+[f'Z q{E} if b{M}',ccx(E,W[0],b),f'Z q{b} if b{M+5}']
    # Keep original E and t through the inverse so that the borrow HMR is repaid by a single CZ.
    p+=halfinc(b,wa,False,False)+[f'HMR q{b} b{M+4}',f'CZ q{E} q{W[0]} if b{M+4}',cx(E,W[0]),f'HMR q{E} b{M+1}',f'Z q{W[0]} if b{M+1}']+low(None,M+1)
    return z,p
def run(name,fn,parent):
    base.compile_all=fn
    # Use the same route, coverage and checks as the baseline, writing each full artifact to its own directory.
    import inspect
    code=inspect.getsource(base.test).replace("HERE/'s_adjust_native'","HERE/"+repr(name)).replace("'generic_precondition_s_minus_low'",repr(name)).replace("'unadjusted native Q43 product'",repr(parent))
    scope=dict(base.__dict__);exec(code,scope);scope['test']()
    doc=json.loads((HERE/name/'component.json').read_text());doc['UTC']=datetime.now(timezone.utc).isoformat();doc['admissibility']='exact 3,145,728 modular inputs and 33,794 sampled coherent native trajectories';doc['full_rust']=False
    with (HERE/'evolution.jsonl').open('a') as f:f.write(json.dumps(doc)+'\n')
if __name__=='__main__':
    run('s_adjust_native',orig,'326.5 native product, no fractional erasure')
    run('narrow_sign',narrowed,'c39ed616')
    run('borrow_split',borrow,'narrow_sign')
