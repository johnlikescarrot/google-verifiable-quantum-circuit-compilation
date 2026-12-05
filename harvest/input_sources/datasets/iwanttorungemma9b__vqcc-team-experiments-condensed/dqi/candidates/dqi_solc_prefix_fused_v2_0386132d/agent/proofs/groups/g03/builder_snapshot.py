"""Consume the native prepared source rather than restoring and reinverting it.

Research build only. The discovered cut and every changed nonlinear component
need exact proof before this may become a candidate.
"""
import collections
import datetime
import hashlib
import inspect
import json
import sys
from pathlib import Path

import build_postprefix_reference as ref
from low_workspace_inverse import SOURCE, ar
sys.path[:0] = [str(SOURCE/'exp/next/a13'), str(SOURCE/'exp/new/a16'),
               str(SOURCE/'exp/new/a10'), str(SOURCE/'exp/new/a07')]
import virtual_norm
import lowclean_norm5log7 as norm5
import logscale7
from lowclean import permutation3
from lowwidth import classical_transpose
from exp.noscratch.kernels import inverse3_noscratch, mul_xor_noscratch
from exp.noscratch.schedules import norm_xor_noscratch


def inverse_product_character6(b, g, coefficient, mask):
    """mask dot(coefficient * inv0(g)), 21T / seven clean; all inputs."""
    to, back, K = ar.tower(6)
    ar.linear_inplace(b, g, to)
    N = b.alloc_qubits(3)
    norm_xor_noscratch(b, g, N, K)
    inv = inverse3_noscratch(b, N)
    anc = b.alloc_qubits(1)[0]
    F = ar.field(6)
    def parity(h):
        for j in range(6):
            for k in ar.bits(F.mul(h, 1 << j)):
                b.emit('CX', [coefficient[j], anc], mask[k])
    b.cx(g[3:], g[:3])
    for segment in (0, 1):
        a = g[3*segment:3*segment+3]
        for m, v in ar.tensor(3):
            h = ar.apply(back, v << (3*segment))
            indices = list(ar.bits(m)); pivot = indices[0]
            parity(h)
            for j in indices[1:]:
                b.cx(a[j], a[pivot]); b.cx(inv[j], inv[pivot])
            b.ccz(a[pivot], inv[pivot], anc)
            for j in reversed(indices[1:]):
                b.cx(inv[j], inv[pivot]); b.cx(a[j], a[pivot])
            parity(h)
    b.cx(g[3:], g[:3]); b.free(anc)
    ar.erase_inverse(b, N, inv); b.free(inv)
    ar._erase_norm(b, g, N, K); b.free(N)
    ar.linear_inplace(b, g, back)


def phase_zero6_three_clean(b, x, mask):
    """Four T, exact including all private MBU outcomes."""
    b.x(x)
    p, a, c = b.alloc_qubits(3)
    b.init_and(x[0], x[1], p)
    b.init_and(p, x[2], a)
    b.init_and(x[3], x[4], c)
    b.emit('CCZ', [a, c, x[5]], mask)
    b.del_and(x[3], x[4], c)
    b.del_and(p, x[2], a)
    b.del_and(x[0], x[1], p)
    b.free([p, a, c]); b.x(x)


def consume_prepared_inverse12(b, y, outer, inner, use17=False):
    """E12(y), two valid flags -> inv0(y), both flags zero; 106T."""
    to12, back12, K12 = ar.tower(12)
    to6, back6, K6 = ar.tower(6)
    r, g = y[:6], y[6:]
    rg, logc = g[:3], g[3:]
    permutation3(b, logc, 'log_inverse', True)
    norm5.chart(b, rg, inner, K6)
    norm5.norm_scale3(b, logc, rg, inverse=True)
    norm5.chart(b, rg, inner, K6, True)
    permutation3(b, logc, 'log')
    b.x(rg[0]); b.cx(inner, rg[0])
    b.checkpoint('prepared_inner_inverse')
    logscale7.scale_many(b, [rg], logc)
    permutation3(b, logc, 'log', True)
    b.cswap(inner, rg, logc)
    im = b.alloc_bits(1)[0]; b.hmr(inner, im); b.free(inner)
    b.x(logc); b.emit('CCZ', logc, im); b.x(logc)
    ar.linear_inplace(b, g, back6)
    with virtual_norm.encoded_norm6(b, r, K12) as apply:
        apply([g], True)
    b.x(r[0]); b.cx(outer, r[0])
    out = b.alloc_qubits(6)
    mul_xor_noscratch(b, r, g, out)
    rm = b.alloc_bits(6); b.hmr(r, rm)
    b.swap(r, out); b.free(out)
    if use17:
        from virtual_inverse_product_phase6 import inverse_product_character17
        inverse_product_character17(b, g, r, rm)
    else:
        inverse_product_character6(b, g, r, rm)
    F6 = ar.field(6)
    ar.linear_inplace(b, r, tuple(F6.mul(F6.invert(K12), 1 << j) for j in range(6)))
    b.cswap(outer, r, g)
    ar.linear_inplace(b, r, tuple(F6.mul(K12, 1 << j) for j in range(6)))
    om = b.alloc_bits(1)[0]; b.hmr(outer, om); b.free(outer)
    phase_zero6_three_clean(b, g, om)
    ar.linear_inplace(b, y, back12)
    b.checkpoint('prepared_source_consumed_into_inverse')


def fused_postprefix(b, frame):
    # Reuse the proved v3 schedule with exactly its first consuming inverse
    # removed. Its two retained norm bits are absent, so the next inverse
    # rebuilds its full norm (three additional T).
    original = inspect.getsource(ref.postprefix)
    start = original.index('    if b.optimized:')
    end = original.index('    rm=scale_defer', start)
    source = original[:start] + ('    first=b.alloc_bits(12); b.bit_store(first,False)\n'
                                '    saved=None\n') + original[end:]
    scope = dict(ref.__dict__)
    def traced(function):
        def wrapped(builder,*args):
            record=dict(function=function.__name__,start=len(builder.lines),args=args,
                        clean=list(builder.available),classical_start=builder.nbits)
            result=function(builder,*args)
            record.update(end=len(builder.lines),result=result)
            builder.extra_records.append(record)
            return result
        return wrapped
    b.extra_records=[]
    for name in ('scale_defer','mul_xor_noscratch','scalar_zero_phase'):
        scope[name]=traced(scope[name])
    exec(compile(source, __file__ + ':adapted_postprefix', 'exec'), scope)
    scope['postprefix'](b, frame)


def main():
    gid=int(sys.argv[sys.argv.index('--group')+1]) if '--group' in sys.argv else 2
    W = ref.W / f'g{gid:02d}'
    frame = json.loads((W/'interface.json').read_text())
    cut = json.loads((W/'prepared_source_probe.json').read_text())['hits'][0]
    assert cut['frame'] == 'default'
    outer,inner = [row[0] for row in cut['flag_mapping']]
    assert not outer['complement'] and not inner['complement']
    original = (W/'core.kmx').read_text().splitlines()
    b = ref.Builder([], optimized=True, leaves=True)
    b.lines = original[:cut['after_prefix_line']]
    q = lambda ids: [f'q{i}' for i in ids]
    D, A, R, H = q(frame['input_U']['q']), q(frame['input_A']), q(frame['input_R']['q']), q(frame['head0'])
    b.checkpoint('native_prepared_cut')
    mul_xor_noscratch(b, D[:12], A[12:], A[:12])
    b.cx(H[:12], A[12:])
    F12 = ar.field(12)
    for j in range(12):
        for k in ar.bits(F12.mul(frame['gamma_low'], 1 << j)):
            b.cx(H[j+12], A[k+12])
    b.hmr(A[12:], [f'b{i}' for i in frame['outgoing_low_b']])
    b.swap(A[12:], R[:12]); b.free(R[:12])
    use17 = '--v2' in sys.argv
    consume_prepared_inverse12(b, D[12:], f"q{outer['q']}", f"q{inner['q']}", use17)
    prefix_lines = len(b.lines)
    b.checkpoint('new_prefix_complete')
    fused_postprefix(b, frame)
    raw = '\n'.join(b.lines) + '\n'
    dest = W/('prefix_fused_v2' if use17 else 'prefix_fused_v1'); dest.mkdir(exist_ok=True)
    (dest/'core.kmx').write_text(raw)
    (dest/'prefix.kmx').write_text('\n'.join(b.lines[:prefix_lines])+'\n')
    (dest/'postprefix.kmx').write_text('\n'.join(b.lines[prefix_lines:])+'\n')
    counts = collections.Counter(s.split()[0] for s in b.lines)
    total = sum(counts[o] for o in ('CCX', 'CCZ', 'CSWAP'))
    row = dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               status='EMITTED_UNPROVED_RESEARCH', group_id=gid,
               core_sha256=hashlib.sha256(raw.encode()).hexdigest(), native_core_T=frame['core_T'],
               new_core_T=total, saving=frame['core_T']-total, peak_Q=b.peak,
               native_cut=cut, prefix_lines=prefix_lines, clean_at_return=b.available,
               private_classical_end=b.nbits, unit_records=b.unit_records,
               extra_records=b.extra_records,
               milestones=b.milestones, ops=counts)
    (dest/'manifest.json').write_text(json.dumps(row,indent=2)+'\n')
    (dest/'builder_snapshot.py').write_text(Path(__file__).read_text())
    print(json.dumps({k:row[k] for k in ('status','new_core_T','saving','peak_Q','core_sha256')}))


if __name__ == '__main__': main()
