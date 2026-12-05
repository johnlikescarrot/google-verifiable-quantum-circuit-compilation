"""Improved inverse-square-root phasing circuit for Benchmark I (v2).

Direct piecewise-cubic evaluation of 1/sqrt(M) (no Newton iteration):
  * M in [1, 4) is split into 128 semi-log intervals (64 per octave,
    case = 6 muxed mantissa bits + the octave bit of x_norm).
  * Per interval, y = c0 - c1 d + c2 d^2 - c3 d^3 with d = M - interval_base,
    fitted by reweighted NNLS (magnitudes, alternating signs).
  * Coefficients are loaded with kickmix init_lookup / del_lookup
    (measurement-based erase, so the reverse load is nearly free).
  * Mixed-precision Horner: register widths (c0/y, c1, c2, c3) =
    (29, 23, 18, 12); early-step errors are damped by powers of d <= 1/16.
  * Exhaustive classical model (work/model_direct.py): max relative
    error 2^-24.60 over all 3,133,452 inputs (tolerance 2^-24).
"""
from __future__ import annotations

import math
from fractions import Fraction

import kickmix as km
import numpy as np
from scipy.optimize import nnls

import sys
sys.path.insert(0, 'verifiers')
from invsqrt.nr_reference_circuit import _add_row, _and, _normalize, _denormalize

N_P = 10
WIDTH = 2 * N_P + 2
T = 6                      # mantissa bits per octave -> 128 intervals
NCASE = 2 * (2 ** T)
WY, WR2, WR1, WC3 = 29, 23, 18, 12   # widths of c0/y, c1/r2, c2/r1, c3


def fit_table(t: int = T, deg: int = 3, n: int = 1024, iters: int = 9) -> np.ndarray:
    """(128, 4) float coefficient magnitudes; case = octave * 64 + index."""
    cases = []
    for e in [0, 1]:
        for i in range(2 ** t):
            a = (1 + i / 2 ** t) * 2 ** e
            w = 2 ** e / 2 ** t
            d = np.linspace(0, w, n, endpoint=False) + w / (2 * n)
            y = 1 / np.sqrt(a + d)
            A = np.stack([(-d) ** j for j in range(deg + 1)], axis=1)
            wt = np.sqrt(a + d)
            c = None
            for _ in range(iters):
                c, _ = nnls(A * wt[:, None], y * wt)
                err = np.abs(A @ c - y) * np.sqrt(a + d)
                wt = np.sqrt(a + d) * (1.0 + 24.0 * (err / err.max()) ** 4)
            cases.append(c)
    return np.array(cases)


def quantized_table() -> np.ndarray:
    """(128, 4) integer coefficients at scales (WY, WR2, WR1, WC3)."""
    scales = np.array([WY, WR2, WR1, WC3])
    tab = np.round(fit_table() * (2 ** scales)).astype(np.int64)
    tab[:, 0] = np.minimum(tab[:, 0], 2 ** WY - 1)
    return tab


QTAB = quantized_table()


def _mobius_values() -> list[list[int]]:
    """vals[j][mask]: coef_j(case) = XOR of vals[j][mask] over mask subset of case.

    Case bits are (sel[0..5], scaled) as bits 0..6 of the case index.
    """
    vals = []
    for j in range(4):
        v = [0] * NCASE
        for mask in range(NCASE):
            acc = 0
            for case in range(NCASE):
                if (case & mask) == case:
                    acc ^= int(QTAB[case, j])
            v[mask] = acc
        vals.append(v)
    return vals


VALS = _mobius_values()


# --- mux helpers: target := s ? a : b (target and temp start at |0>) ---

def _mux_fwd(builder, target, s, a, b, temp) -> None:
    builder.init_and(s, a, target)
    builder.x(s)
    builder.init_and(s, b, temp)
    builder.x(s)
    builder.cx(temp, target)
    builder.x(s)
    builder.del_and(s, b, temp)
    builder.x(s)


def _mux_inv(builder, target, s, a, b, temp) -> None:
    builder.x(s)
    builder.init_and(s, b, temp)
    builder.x(s)
    builder.cx(temp, target)
    builder.del_and(s, a, target)
    builder.x(s)
    builder.del_and(s, b, temp)
    builder.x(s)


def _select6(builder, inverse: bool, x: km.array, sel: km.array) -> None:
    """sel[0..5] = interval index bits (bit k), sel[6] = e2 = scaled & x[14].

    Index bit k comes from x[15+k] when scaled (M in [2,4)) else x[14+k];
    e2 is the top delta bit (weight 2^-6), present only when scaled.
    """
    s = x[WIDTH - 1]
    temp = builder.alloc_qubits(1)[0]
    if inverse:
        _and(builder, True, s, x[14], sel[6])
        for k in reversed(range(6)):
            _mux_inv(builder, sel[k], s, x[15 + k], x[14 + k], temp)
    else:
        for k in range(6):
            _mux_fwd(builder, sel[k], s, x[15 + k], x[14 + k], temp)
        _and(builder, False, s, x[14], sel[6])
    builder.free(temp)


def _load(builder, x, sel, coefs) -> None:
    """XOR-load (or unload; same op) all case coefficients into coefs.

    Clifford gf2_iadd network over the monomials of the 7 case bits
    (sel[0..5], scaled). Size-2 monomials share an AND ladder; larger
    monomials are built per mask from a ladder pair times the rest.
    """
    vars_ = [sel[k] for k in range(6)] + [x[WIDTH - 1]]
    targets = [coefs[0][:WY], coefs[1], coefs[2], coefs[3]]

    def bits_of(mask: int) -> list[int]:
        return [b for b in range(7) if (mask >> b) & 1]

    needed = [m for m in range(NCASE) if any(VALS[j][m] for j in range(4))]
    ladder = {}
    pair_masks = sorted({m for m in needed if bin(m).count('1') == 2} |
                        {((1 << bs[0]) | (1 << bs[1])) for m in needed
                         for bs in [bits_of(m)[:2]] if len(bs) == 2})
    if pair_masks:
        qs = builder.alloc_qubits(len(pair_masks))
        for q, m in zip(qs, pair_masks):
            bs = bits_of(m)
            builder.init_and(vars_[bs[0]], vars_[bs[1]], q)
            ladder[m] = q

    def product(mask: int):
        """Returns (control qubit, [(c1, c2, temp), ...] to del in reverse)."""
        bs = bits_of(mask)
        if len(bs) == 1:
            return vars_[bs[0]], []
        if len(bs) == 2:
            return ladder[mask], []
        pair = (1 << bs[0]) | (1 << bs[1])
        rest = mask ^ pair
        sub_q, temps = product(rest)
        temp = builder.alloc_qubits(1)[0]
        builder.init_and(ladder[pair], sub_q, temp)
        return temp, temps + [(ladder[pair], sub_q, temp)]

    for mask in sorted(needed, key=lambda m: (bin(m).count('1'), m)):
        if mask == 0:
            for j in range(4):
                if VALS[j][0]:
                    builder.gf2_iadd(VALS[j][0], target=targets[j], control=True)
            continue
        ctl, temps = product(mask)
        for j in range(4):
            if VALS[j][mask]:
                builder.gf2_iadd(VALS[j][mask], target=targets[j], control=ctl)
        for c1, c2, temp in reversed(temps):
            builder.del_and(c1, c2, temp)
            builder.free(temp)

    for m in pair_masks:
        bs = bits_of(m)
        builder.del_and(vars_[bs[0]], vars_[bs[1]], ladder[m])
    if pair_masks:
        builder.free(km.array([ladder[m] for m in pair_masks]))


def _hornerD(builder, inverse: bool, x: km.array, sel: km.array,
             coefs: list, scratch: km.array) -> None:
    """c2 -= T(c3 d), c1 -= T(c2 d), c0 -= T(c1 d); y ends in coefs[0][:WY]."""
    delta = [(sel[6], T)] + [(x[13 - k], T + 1 + k) for k in range(14)]
    accs = [coefs[0][:WY], coefs[1], coefs[2]]
    steps = ((accs[2], coefs[3]), (accs[1], coefs[2]), (accs[0], coefs[1]))
    for acc, mult in (reversed(steps) if inverse else steps):
        Wa, Wm = len(acc), len(mult)
        for ctl, m in delta:
            e = Wa - Wm - m
            terms = [(mult[i], i + e) for i in range(max(0, -e), Wm) if i + e < Wa]
            if terms:
                _add_row(builder, inverse, ctl, terms, acc, scratch, subtract=True)


def _compute_sbits(builder, flags: km.array, sbits: km.array) -> None:
    """sbits = binary bits of s = popcount of the thermometer `flags`.

    Clifford (CNOT parities); its own inverse. bit0 = XOR of all flags,
    bit1 = XOR of odd flags, bit2 = XOR of flags 3, 7, bit3 = flag 7.
    """
    groups = [range(10), range(1, 10, 2), (3, 7), (7,)]
    for bit, group in zip(sbits, groups):
        for k in group:
            builder.cx(flags[k], bit)


def _clear_flags(builder, flags: km.array, sbits: km.array) -> None:
    """Clears thermometer flags given sbits = s (flag_k = [s > k])."""
    for k in range(len(flags)):
        builder.x(flags[k])
        builder.flip_if_less_than(sbits, k + 1, target=flags[k])


def _restore_flags(builder, flags: km.array, sbits: km.array) -> None:
    """Sets zeroed flags to the thermometer of s: flag_k = [s > k]."""
    for k in range(len(flags)):
        builder.flip_if_less_than(sbits, k + 1, target=flags[k])
        builder.x(flags[k])


def _denorm_bin(builder, inverse: bool, sbits: km.array, y1: km.array) -> None:
    """y1 := y1 * 2^s via binary barrel stages 1, 2, 4, 8 (cyclic rotates;
    the wrapped top bits are provably zero because y1 < 2^(30 + s))."""
    stages = [(sbits[0], 1), (sbits[1], 2), (sbits[2], 4), (sbits[3], 8)]
    for bit, k in (reversed(stages) if inverse else stages):
        if inverse:
            builder.right_rotate(y1, k, control=bit)
        else:
            builder.left_rotate(y1, k, control=bit)


def _phase(builder, y1: km.array) -> None:
    f = WY + N_P
    for j in range(len(y1)):
        if j < f:
            builder.z_pow(y1[j], Fraction(2) ** (j - f + 1))


def build_circuit() -> km.Circuit:
    builder = km.CircuitBuilder()
    x = builder.create_quantum_register(WIDTH, name='x')
    flags = builder.alloc_qubits(N_P)
    sel = builder.alloc_qubits(7)
    coefs = [builder.alloc_qubits(WY), builder.alloc_qubits(WR2),
             builder.alloc_qubits(WR1), builder.alloc_qubits(WC3)]

    _normalize(builder, False, x, flags)
    sbits = builder.alloc_qubits(4)
    _compute_sbits(builder, flags, sbits)
    _clear_flags(builder, flags, sbits)
    builder.free(flags)

    _select6(builder, False, x, sel)
    _load(builder, x, sel, coefs)
    scratch = builder.alloc_qubits(WY)
    _hornerD(builder, False, x, sel, coefs, scratch)
    builder.free(scratch)

    extra = builder.alloc_qubits(N_P)
    y1 = km.array(list(coefs[0]) + list(extra))
    _denorm_bin(builder, False, sbits, y1)
    _phase(builder, y1)
    _denorm_bin(builder, True, sbits, y1)
    builder.free(extra)

    scratch = builder.alloc_qubits(WY)
    _hornerD(builder, True, x, sel, coefs, scratch)
    builder.free(scratch)
    _load(builder, x, sel, coefs)
    for reg in coefs:
        builder.free(reg)

    flags = builder.alloc_qubits(N_P)
    _restore_flags(builder, flags, sbits)
    _compute_sbits(builder, flags, sbits)
    builder.free(sbits)
    _select6(builder, True, x, sel)
    builder.free(sel)
    _normalize(builder, True, x, flags)
    builder.free(flags)
    return builder.finish_circuit()


def main() -> None:
    circuit = build_circuit()
    circuit.to_file('submission/invsqrt.kmb', format='kmb')
    st = circuit.operation_statistics()
    print(f"qubits={circuit.num_qubits} len={len(circuit)} {st}")


if __name__ == '__main__':
    main()
