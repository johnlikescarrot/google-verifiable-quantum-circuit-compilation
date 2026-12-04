"""Compile and exercise the signed root11 product on the consuming loader's wires."""
import json
from pathlib import Path
import sys

import numpy as np

from root11_native_cost import HERE, PROJECT, keep_local
from root11_validate import product, chart

sys.addaudithook(keep_local)
sys.path.insert(0, str(PROJECT/'fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion'))
import precision_sensitivity as ps

variant, _, _ = ps.ra.load_everything()
native = variant.install()['lifecycle'].baseline
km = native.km
from branch_prover import generated_text
from fourier_resource_expectation import exact_expectation


def compile_product(cap):
    layout = json.loads((HERE.parent/'q43_frontend/root11_loader/q42_c-1/component.json').read_text())
    b = km.CircuitBuilder()
    b.set_max_qubits(cap)
    wires = list(b.alloc_qubits(41))
    coeff = [wires[j] for j in layout['C']]
    word = wires[35:41] + wires[:11]
    dirty = [wires[j] for j in layout['address'] + layout['k']]
    ar = native.product_ar

    def rounding(i, sign, value=None):
        shift = 8 - i
        if shift < 0:
            return False
        erase = value is not None
        if not erase:
            value = b.alloc_qubits(1)[0]
        parity = coeff[8]
        if shift:
            hi, lo = coeff[shift], coeff[shift - 1]
            if erase:
                b.cx(hi, value)
            b.cx(hi, lo)
            b.cx(parity, sign)
            b.x(sign)
            if erase:
                b.del_and(lo, sign, value)
            else:
                b.ccx(lo, sign, value)
            b.x(sign)
            b.cx(parity, sign)
            b.cx(hi, lo)
            if not erase:
                b.cx(hi, value)
        else:
            b.cx(parity, sign)
            if erase:
                b.del_and(coeff[0], sign, value)
            else:
                b.ccx(coeff[0], sign, value)
            b.cx(parity, sign)
        if erase:
            b.free(value)
        return value

    def disposable(source, target, carry, i, sign):
        aa, bb, preserve = ar._inputs(source, target, carry, False)
        incoming = carry
        paid = {}
        for pos, (x, y) in enumerate(zip(aa[:-2], bb[:-2])):
            frame = ar._compute_carry(b, x, y, incoming, preserve=preserve)
            ar._sum_keep_carry(b, frame)
            if pos == 0:
                rounding(i, sign, incoming)
            else:
                m = b.alloc_bits(1)[0]
                b.hmr(incoming, m)
                b.free(incoming)
                paid[pos] = m
            incoming = frame.outgoing
        ar._finish_top(b, aa, bb, incoming, preserve)
        m = b.alloc_bits(1)[0]
        b.hmr(incoming, m)
        b.free(incoming)
        paid[len(bb)-2] = m
        return ar.CarryDebt(paid, len(bb))

    tokens = {}
    for reverse in (False, True):
        b.x(word[-1])
        for i in (range(10, -1, -1) if reverse else range(11)):
            sign = word[6+i]
            # The last row adds 2*C. Its low target bit is untouched.
            skip = max(0, i-9)
            target = word[skip:6+i]
            source = coeff[max(0,9-i):]
            for q in target:
                b.cx(sign, q)
            carry = rounding(i, sign)
            if not reverse:
                tokens[i] = (disposable(source, target, carry, i, sign) if i <= 8
                             else ar.forward_add(b, source, target))
            else:
                lifecycle = ((lambda t: rounding(i, sign, t)),
                             (lambda: rounding(i, sign))) if i <= 8 else None
                released = ar.inverse_add(b, source, target, tokens[i], carry_in=carry,
                                          dirty_wires=dirty+word[6:], carry_lifecycle=lifecycle)
                if i <= 8 and not released:
                    rounding(i, sign, carry)
                assert tokens[i].consumed and not tokens[i].measurements
            for q in target:
                b.cx(sign, q)
        b.x(word[-1])
        if not reverse:
            forward = generated_text(b.finish_circuit())
    both = generated_text(b.finish_circuit())
    assert both.startswith(forward) and b.num_allocated_qubits == 41
    return layout, forward, both[len(forward):]


def check(layout, forward, inverse, cap):
    tbl = np.load(HERE/'root11_64_chart.npz')
    rng = np.random.default_rng(197741)
    n = np.r_[rng.integers(1<<20, 1<<22, 16000), [1<<20, (1<<22)-1]]
    v, h, _ = chart(n)
    c = tbl['coefficients'][v]
    s = tbl['seed'][v]
    before = np.zeros((cap, len(n)), bool)
    def write(data, where, values):
        for i, q in enumerate(where):
            data[q] = ((values >> i) & 1).astype(bool)
    seed = list(range(35, 41))
    write(before, layout['C'], c)
    write(before, layout['address'], v>>5)
    write(before, layout['h'], h)
    write(before, layout['k'], rng.integers(0, 11, len(n)))
    write(before, seed, s)
    mid = before.copy()
    write(mid, seed+layout['h'], product(c,s,h))
    wires = [km.q(i) for i in range(cap)]
    f, inv = km.Circuit(forward), km.Circuit(inverse)
    for salt in (1122903, 1593188):
        sim = km.Simulator(len(n), seed=salt)
        sim.write_across_shots(wires, before)
        sim.do(f)
        states = sim.read_across_shots(wires)
        if not np.array_equal(states, mid):
            raise ValueError(('product', int(np.any(states != mid, axis=0).sum()),
                              np.flatnonzero(np.any(states != mid, axis=1)).tolist()))
        sim.do(inv)
        assert np.array_equal(sim.read_across_shots(wires), before)
        assert sim.read_phase_flipped_across_shots(out=int) == 0
    return 2*len(n)


def main(cap):
    layout, forward, inverse = compile_product(cap)
    trips = check(layout, forward, inverse, cap)
    out = HERE/f'root11_product_q{cap}'
    out.mkdir(exist_ok=True)
    stats = {}
    for tag, s in [('forward',forward), ('inverse',inverse)]:
        circuit = km.Circuit(s)
        circuit.to_file(str(out/f'{tag}.kmb'), format='kmb')
        (out/f'{tag}.kmx').write_text(s)
        stats[tag] = exact_expectation(s)['mean_numeric']['toffoli_like']
    info = dict(width=max(km.Circuit(t).num_qubits for t in (forward,inverse)),
                owners=41, checked_HMR_trajectories=trips, roundtrip_phase_errors=0,
                forward_word_errors=0, scratch_or_input_errors=0, mean_toffolis=stats,
                complete_circuit=False)
    (out/'component.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info, flush=True)


if __name__ == '__main__':
    main(int(sys.argv[1]))
