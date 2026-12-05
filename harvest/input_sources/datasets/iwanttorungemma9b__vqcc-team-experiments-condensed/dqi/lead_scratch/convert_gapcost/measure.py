import collections, random, sys
from pathlib import Path
import numpy as np
import kickmix as km
R = Path('/work/bundle/public_source/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder')
sys.modules['circ'] = km
for p in ('', 'exp', 'exp/decoder', 'exp/convert', 'exp/arithmetic'):
    sys.path.insert(0, str(R / p))
sys.path.insert(0, '/work/bundle/tools')
import convert_harness as H
from final_decoder.conversion import convert_safe

NAMES = {'rotate','canonical_permute','masked_product','fresh_zero_flag','zero_toggle','clear_flag','q_post','q_inverse',
         'look_solve','look_root_cached','cached_root_action','base_case','base','pre','post_look','scale','runops',
         'inverse_apply','inverse_apply_safe','erase','erase_product_zero','_bez_monic','bez_lookahead','hankel','tri','rank_update','mul_xor0','mul_xor','phase_inverse34','frob'}
GAPLEAF = {'rotate','canonical_permute','masked_product','fresh_zero_flag','zero_toggle','clear_flag'}
class Tally:
    def __init__(s): s.t=0; s.by=collections.Counter(); s.gate=collections.Counter(); s.direct=collections.Counter()
T = Tally()
def isq(x):
    return 'q' in str(x)[:3].lower() or hasattr(x,'__len__') and len(x) and 'q' in str(x[0])[:3].lower()
def nbit(x):
    try: return len(x)
    except TypeError: return 1
def who():
    f = sys._getframe(2); leaf=None
    while f is not None:
        n = f.f_code.co_name
        if n in NAMES:
            return n, f.f_back.f_code.co_name if f.f_back else '?'
        f = f.f_back
    return '?', '?'
class P:
    def __init__(s, inner): object.__setattr__(s,'inner',inner)
    def __getattr__(s, name):
        a = getattr(s.inner, name)
        if name in ('init_and','cswap','ccx','ccz'):
            def c(*x, **k):
                if name=='init_and': n=1
                elif name=='cswap': n=nbit(x[1])
                elif name=='ccx': n=nbit(x[2])
                else:
                    n=nbit(x[2])
                    if not all('q' in str(v).lower()[:6] for v in (x[0],x[1],x[2] if nbit(x[2])==1 else x[2][0])): n=0
                w,_=who(); T.t+=n; T.by[w]+=n; T.gate[name]+=n
                return a(*x, **k)
            return c
        return a
def meas(f, d, w, seed, reverse_too):
    rng = random.Random(seed); b = km.CircuitBuilder(); A=[b.alloc_qubits(w) for _ in range(d)]; B=[b.alloc_qubits(w) for _ in range(d)]
    tok = convert_safe(b,A,B,monic_root=True)
    if reverse_too: convert_safe(b,A,B,True,phase_token=tok)
    c = b.finish_circuit(); shots=4096
    mods=[H.split_squarefree(f,d,rng,w) for _ in range(shots)]; inp=[[rng.randrange(1<<w) for _ in range(d)] for _ in range(shots)]
    a_q=km.array([q for x in A for q in x]); b_q=km.array([q for x in B for q in x])
    s=km.Simulator(batch_size=shots,debug_print=False,counting_operations=True,seed=seed); s.use_same_registers_as(c)
    s.write_across_shots(a_q,H.to_bits(inp,w)); s.write_across_shots(b_q,H.to_bits([m[:d] for m in mods],w)); s.do(c)
    t=s.operation_statistics().num_toffoli_like/shots
    a_out=H.from_bits(s.read_across_shots(a_q),d,w)
    if reverse_too: ok=sum(a_out[i]==inp[i] for i in range(shots))
    else: ok=sum(H.pmod(f,H.pmul(f,a_out[i],H.derivative(mods[i])),mods[i])==inp[i] for i in range(shots))
    return round(t,1), ok, shots, c.num_qubits
d,w=35,12; f=km.GF2Field(w)
print('sim forward', meas(f,d,w,3,False)); print('sim fwd+rev', meas(f,d,w,4,True))
for rev in (False,True):
    T.__init__(); b=P(km.CircuitBuilder()); A=[b.alloc_qubits(w) for _ in range(d)]; B=[b.alloc_qubits(w) for _ in range(d)]
    if not rev: convert_safe(b,A,B,monic_root=True)
    else:
        tok=convert_safe(b,A,B,monic_root=True); fwd=T.t; T.__init__(); convert_safe(b,A,B,True,phase_token=tok)
    print('=== reverse' if rev else '=== forward','static total',T.t,dict(T.gate))
    for n,v in T.by.most_common(22): print(f'  {n:22s}{v:8d}{"  <-gap" if n in GAPLEAF else ""}')
    print('  gap leaf total', sum(v for n,v in T.by.items() if n in GAPLEAF))
