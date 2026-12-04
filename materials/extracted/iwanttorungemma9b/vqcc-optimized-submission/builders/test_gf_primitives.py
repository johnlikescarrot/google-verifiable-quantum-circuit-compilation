"""Focused tests for the GF tower inverse and Karatsuba multiply primitives.

Run: ./work/py.sh work/test_gf_primitives.py
Checks classical term/tower generation exhaustively, quantum value/phase
behaviour in the kickmix simulator, and the Toffoli counts the DQI score
depends on.
"""
import sys

sys.path.insert(0, 'work')

import numpy as np

import kickmix as km

from gf_inv12 import (GF3, GF6, GF12, init_inv6, del_inv6, init_inv12, del_inv12,
                      free_scaffold, tower_inverse6_classical,
                      tower_inverse_classical)
from gf_mul12 import TERMS, TERMS3, TERMS6, gf12_mul_classical_terms, ixor_gf12_mul


def _stats(build_fn):
    b = km.CircuitBuilder()
    build_fn(b)
    c = b.finish_circuit()
    return c.operation_statistics().num_toffoli_like, c.num_qubits


def _simulate(c, regs_bits, seed=7):
    """regs_bits: list of (register, values array, width). Returns readers."""
    bs = 256
    vals = regs_bits[0][1]
    outs = []
    for s in range(0, len(vals), bs):
        m = min(bs, len(vals) - s)
        sim = km.Simulator(batch_size=bs, counting_operations=False, seed=seed + s)
        sim.use_same_registers_as(c)
        for reg, values, width in regs_bits:
            arr = np.zeros((width, bs), dtype=bool)
            chunk = values[s:s + m]
            for j in range(width):
                arr[j, :m] = (chunk >> j) & 1
            sim.write_across_shots(km.array(list(reg)), arr)
        sim.do(c)
        got = {}
        for reg, _values, width in regs_bits:
            out = sim.read_across_shots(km.array(list(reg)))
            got[id(reg)] = np.array(
                [sum(int(out[j, i]) << j for j in range(width)) for i in range(m)])
        anc = [km.q(k) for k in range(c.num_qubits)
               if all(km.q(k) not in list(reg) for reg, _v, _w in regs_bits)]
        junk = 0
        if anc:
            aout = sim.read_across_shots(km.array(anc))
            junk = int(aout[:, :m].any(axis=0).sum())
        outs.append((got, junk, int(sim.read_phase_flipped_across_shots()[:m].sum())))
    return outs


def test_classical():
    assert all(tower_inverse6_classical(x) == GF6.invert(x) for x in range(64))
    assert all(tower_inverse_classical(x) == GF12.invert(x) for x in range(4096))
    assert len(TERMS) == 54, len(TERMS)
    assert len(TERMS6) == 18, len(TERMS6)
    assert len(TERMS3) == 6, len(TERMS3)
    for a in range(8):
        for b in range(8):
            out = 0
            for (ma, mb), bits in TERMS3:
                if (bin(ma & a).count('1') & 1) & (bin(mb & b).count('1') & 1):
                    for bit in bits:
                        out ^= 1 << bit
            assert out == GF3.mul(a, b)
    rng = np.random.default_rng(0)
    for _ in range(2000):
        a, b = int(rng.integers(64)), int(rng.integers(64))
        out = 0
        for (ma, mb), bits in TERMS6:
            if (bin(ma & a).count('1') & 1) & (bin(mb & b).count('1') & 1):
                for bit in bits:
                    out ^= 1 << bit
        assert out == GF6.mul(a, b)
    for _ in range(2000):
        a, b = int(rng.integers(4096)), int(rng.integers(4096))
        assert gf12_mul_classical_terms(a, b) == GF12.mul(a, b)
    print('classical tower/term generation: OK (54 mul terms)')


def test_costs():
    def inv6(b):
        x, t = b.alloc_qubits(6), b.alloc_qubits(6)
        s = init_inv6(b, x, t)
        del_inv6(b, x, t, s)
        free_scaffold(b, s)

    def inv12(b):
        x, t = b.alloc_qubits(12), b.alloc_qubits(12)
        s = init_inv12(b, x, t)
        del_inv12(b, x, t, s)
        free_scaffold(b, s)

    def mul_plain(b):
        x, y, t = b.alloc_qubits(12), b.alloc_qubits(12), b.alloc_qubits(12)
        ixor_gf12_mul(b, x, y, t)

    def mul_ctrl(b):
        x, y, t = b.alloc_qubits(12), b.alloc_qubits(12), b.alloc_qubits(12)
        ixor_gf12_mul(b, x, y, t, control=b.alloc_qubits(1)[0])

    assert _stats(inv6)[0] == 25
    assert _stats(inv12)[0] == 79
    assert _stats(mul_plain)[0] == 54
    assert _stats(mul_ctrl)[0] == 66
    print('costs: inv6=25 inv12=79 mul=54 ctrl-mul=66 Toffolis: OK')


def test_quantum_inverse():
    for init_fn, del_fn, deg, field in ((init_inv6, del_inv6, 6, GF6),
                                        (init_inv12, del_inv12, 12, GF12)):
        b = km.CircuitBuilder()
        x = b.create_quantum_register(deg, name='X')
        t = b.create_quantum_register(deg, name='T')
        init_fn(b, x, t)
        c = b.finish_circuit()
        vals = np.arange(1 << deg, dtype=np.int64)
        exp = np.array([field.invert(int(v)) for v in vals])
        got_all, phase = [], 0
        for got, _j, p in _simulate(c, [(x, vals, deg), (t, np.zeros_like(vals), deg)]):
            got_all.append(got[id(t)])
            phase += p
        assert np.array_equal(np.concatenate(got_all), exp), 'inverse value wrong'
        assert phase == 0, phase
        # Pair: init+del restores input and cleans every ancilla.
        b = km.CircuitBuilder()
        x = b.create_quantum_register(deg, name='X')
        t = b.alloc_qubits(deg)
        scaf = init_fn(b, x, t)
        del_fn(b, x, t, scaf)
        free_scaffold(b, scaf)
        b.free(t)
        c = b.finish_circuit()
        got_all, junk, phase = [], 0, 0
        for got, j, p in _simulate(c, [(x, vals, deg)]):
            got_all.append(got[id(x)])
            junk += j
            phase += p
        assert np.array_equal(np.concatenate(got_all), vals), 'pair did not restore input'
        assert junk == 0 and phase == 0, (junk, phase)
    print('quantum inverse: values exact, init/del pairs restore+clean, phase clean: OK')


def test_quantum_mul():
    rng = np.random.default_rng(1)
    for controlled in (False, True):
        b = km.CircuitBuilder()
        x = b.create_quantum_register(12, name='X')
        y = b.create_quantum_register(12, name='Y')
        t = b.create_quantum_register(12, name='T')
        regs = [(x, None, 12), (y, None, 12), (t, None, 12)]
        if controlled:
            ctl = b.create_quantum_register(1, name='C')
            ixor_gf12_mul(b, x, y, t, control=ctl[0])
        else:
            ixor_gf12_mul(b, x, y, t)
            ctl = None
        c = b.finish_circuit()
        n = 1024
        xv, yv, tv = (rng.integers(0, 4096, size=n) for _ in range(3))
        cv = rng.integers(0, 2, size=n) if controlled else np.zeros(n, dtype=np.int64)
        use = [(x, xv, 12), (y, yv, 12), (t, tv, 12)] + ([(ctl, cv, 1)] if ctl is not None else [])
        exp = np.array([
            int(tv[i]) ^ (GF12.mul(int(xv[i]), int(yv[i])) if (cv[i] or not controlled) else 0)
            for i in range(n)])
        got_t, junk, phase = [], 0, 0
        for got, j, p in _simulate(c, use):
            got_t.append(got[id(t)])
            junk += j
            phase += p
        assert np.array_equal(np.concatenate(got_t), exp)
        assert junk == 0 and phase == 0, (junk, phase)
    print('quantum mul plain/controlled: values, ancillas, phase OK')


if __name__ == '__main__':
    test_classical()
    test_costs()
    test_quantum_inverse()
    test_quantum_mul()
    print('ALL PASS')
