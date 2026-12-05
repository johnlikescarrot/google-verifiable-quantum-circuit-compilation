"""Try a partial nested-norm cache inside the released 321T GF24 division."""
import json, sys
from pathlib import Path
from types import FunctionType
import numpy as np
import kickmix as km

sys.modules['circ'] = km
ROOT = Path('/home/user/work/bundle/dqi_lean_v3/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source')
sys.path.insert(0, str(ROOT / 'playbook/kit/decoder'))
sys.path.insert(0, str(ROOT / 'playbook/kit/decoder/exp/arithmetic'))
FRONT = ROOT / 'exp/frontier'
for rel in ('a16', 'root', 'a04'):
    sys.path.insert(0, str(FRONT / rel))
import field as ar
import division
import decode_partial_many as pm

def make_partial_inverse(keep):
    scope = dict(pm.pair.partial.__dict__)
    scope.update(pm.pair.__dict__)
    scope.update(pm.__dict__)
    scope.update(original_produce=pm.pair.partial.inverse12_keep_partial_norm,
                 original_erase=pm.pair.partial.erase_norm_with_partial,
                 COLUMNS=pm.pair.COLUMNS, ROWS=pm.pair.ROWS,
                 INVERSE=pm.pair.INVERSE, transpose_mask=pm.pair.transpose_mask,
                 phase_many_fused=pm.phase_many_fused)
    for name in ('inverse12_keep_partial_norm', 'erase_norm_with_partial'):
        fn = getattr(pm, name)
        scope[name] = FunctionType(fn.__code__, scope, fn.__name__, fn.__defaults__, fn.__closure__)
    source = pm.inverse24_reverse_partial.__code__  # only used as a scope anchor
    fn = pm.inverse12_keep_partial_norm
    cloned = FunctionType(fn.__code__, scope, fn.__name__, fn.__defaults__, fn.__closure__)
    return cloned

def make_divider(keep):
    partial_inverse = make_partial_inverse(keep)
    def divide_partial(b, x, y, K=None):
        if K is None:
            K = division.extension_columns()[2]
        b.cx(y[12:], y[:12])
        oldmask = division.multiply_forward(b, x, y, K)
        b.cx(y[12:], y[:12])
        N = b.alloc_qubits(12)
        ar._norm_xor(b, y, N, K)
        t, u, D = partial_inverse(b, N, keep)
        for offset in (0, 12):
            half = x[offset:offset+12]
            out = b.alloc_qubits(12)
            division.mul_xor(b, half, t, out)
            division.erase_product(b, out, N, half)
            b.swap(half, out)
            b.free(out)
        # t = inverse(N), norm(t) = inverse(norm(N)) = u.
        ar._erase_inverse_with_norm(b, N, t, u)
        b.free(t)
        # Reconstruct norm(N) to erase u and the retained subset D exactly.
        to, frm, K12 = division.tower(12)
        ar.linear_inplace(b, N, to)
        M = b.alloc_qubits(6)
        ar._norm_xor(b, N, M, K12)
        ar.erase_inverse(b, M, u)
        b.free(u)
        ar._erase_norm(b, N, M, K12)
        b.free(M)
        dm = b.alloc_bits(6)
        b.bit_store(dm, False)
        b.hmr(D, dm[:keep])
        b.free(D)
        original_mask = pm.pair.transpose_mask(b, dm)
        ar._phase_norm(b, N, original_mask, K12)
        b.free(original_mask)
        b.free(dm)
        ar.linear_inplace(b, N, frm)
        ar._erase_norm(b, y, N, K)
        b.free(N)
        division.phase_product24(b, x, y, oldmask, K)
        b.free(oldmask)
    divide_partial.__name__ = f'divide_partial_keep{keep}'
    return divide_partial

def make_divider_helper_cleanup(keep):
    partial_inverse = make_partial_inverse(keep)
    partial_erase = FunctionType(pm.erase_norm_with_partial.__code__,
        partial_inverse.__globals__, pm.erase_norm_with_partial.__name__,
        pm.erase_norm_with_partial.__defaults__, pm.erase_norm_with_partial.__closure__)
    def divide_partial_helper_cleanup(b, x, y, K=None):
        if K is None:
            K = division.extension_columns()[2]
        b.cx(y[12:], y[:12])
        oldmask = division.multiply_forward(b, x, y, K)
        b.cx(y[12:], y[:12])
        N = b.alloc_qubits(12)
        ar._norm_xor(b, y, N, K)
        t, u, D = partial_inverse(b, N, keep)
        for offset in (0, 12):
            half = x[offset:offset+12]
            out = b.alloc_qubits(12)
            division.mul_xor(b, half, t, out)
            division.erase_product(b, out, N, half)
            b.swap(half, out)
            b.free(out)
        partial_erase(b,t,N,u,D)
        # Recompute the denominator norm so the remaining inverse can be erased exactly.
        N2 = b.alloc_qubits(12)
        ar._norm_xor(b, y, N2, K)
        ar.erase_inverse(b,N2,t)
        b.free(t)
        ar._erase_norm(b,y,N2,K)
        b.free(N2)
        division.phase_product24(b,x,y,oldmask,K)
        b.free(oldmask)
    divide_partial_helper_cleanup.__name__ = f'divide_partial_helper_cleanup_keep{keep}'
    return divide_partial_helper_cleanup

def profile(name, fn):
    b = km.CircuitBuilder(); x=b.alloc_qubits(24); y=b.alloc_qubits(24); fn(b,x,y)
    c=b.finish_circuit(); s=c.operation_statistics()
    return {'name':name,'peak_qubits':c.num_qubits,'workspace_qubits':c.num_qubits-48,
            'static_toffoli_like':s.num_toffoli_like,'operation_count':len(c)}

def write(sim, qs, values):
    values=np.asarray(values,dtype=np.uint64)
    bits=((values[None,:] >> np.arange(len(qs),dtype=np.uint64)[:,None]) & 1).astype(bool)
    sim.write_across_shots(km.array(qs),bits)

def read(sim, qs):
    return (sim.read_across_shots(km.array(qs)).astype(np.uint64) *
            (np.uint64(1) << np.arange(len(qs),dtype=np.uint64)[:,None])).sum(axis=0)

def run(fn, xv, yv, seed):
    shots=len(xv)
    xv=np.asarray(xv,dtype=np.uint64); yv=np.asarray(yv,dtype=np.uint64)
    b=km.CircuitBuilder(); x=b.alloc_qubits(24); y=b.alloc_qubits(24); fn(b,x,y)
    c=b.finish_circuit(); sim=km.Simulator(batch_size=shots,seed=seed)
    write(sim,x,xv); write(sim,y,yv); sim.do(c)
    xo=read(sim,x); yo=read(sim,y)
    work=sim.read_across_shots(km.array([km.q(i) for i in range(48,c.num_qubits)]))
    return {'x':xo,'y':yo,'workspace':int(np.count_nonzero(work.any(axis=0))),
            'phase_errors':int(np.count_nonzero(sim.read_phase_flipped_across_shots())),
            'qubits':c.num_qubits,'toffoli_like':c.operation_statistics().num_toffoli_like}

def roundtrip(fn, seed, baseline=None):
    shots=64; rng=np.random.default_rng(seed)
    xv=rng.integers(0,1<<24,shots,dtype=np.uint64)
    yv=rng.integers(1,1<<24,shots,dtype=np.uint64)
    xv[:8]=[0,1,(1<<24)-1,1<<23,0x555555,0xaaaaaa,0x800001,0x123456]
    yv[:8]=[1,2,(1<<24)-1,1<<23,0x555555,0xaaaaaa,0x800001,0x123456]
    xv[8]=0; yv[8]=0
    got=run(fn,xv,yv,seed)
    row={'shots':shots,'value_errors_x_vs_input':int(np.count_nonzero(got['x']!=xv)),
         'value_errors_y':int(np.count_nonzero(got['y']!=yv)),
         'dirty_workspace_shots':got['workspace'],'phase_errors':got['phase_errors'],
         'roundtrip_qubits':got['qubits'],'roundtrip_toffoli_like':got['toffoli_like']}
    if baseline is not None:
        ref=run(baseline,xv,yv,seed+1000)
        row['value_errors_x_vs_baseline']=int(np.count_nonzero(got['x']!=ref['x']))
        row['baseline_phase_errors']=ref['phase_errors']
        row['baseline_dirty_workspace_shots']=ref['workspace']
    return row

base_profile=profile('division.divide_via_norm.retain_norm', division.divide_via_norm)
base_profile['roundtrip_check']=roundtrip(division.divide_via_norm,0xD01FF)
rows=[base_profile]
for keep in range(0,2):
    fn=make_divider(keep)
    row=profile(fn.__name__,fn)
    row['roundtrip_check']=roundtrip(fn,0xD0200+keep,division.divide_via_norm)
    base=rows[0]
    row['delta_vs_baseline']={'qubits':row['peak_qubits']-base['peak_qubits'],
                              'toffoli_like':row['static_toffoli_like']-base['static_toffoli_like']}
    rows.append(row)
result={'source_lineage':'released lean-v3 arithmetic/division.py, not the public-best builder',
        'experiment':'replace inverse_keep_norm with a partial nested-norm cache, then erase the full inverse while retaining the outer denominator norm',
        'profiles':rows,'scope':'isolated 24-bit division helper only; no integrated public fold, public peak, or official verification'}
out=Path(__file__).with_name('division_partial_norm_keep01_profile.json')
out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
