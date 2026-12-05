"""Optimized inverse-square-root phasing circuit for Benchmark I.

Same Newton structure as verifiers/invsqrt/nr_reference_circuit.py, with:
  * 8-interval minimax cubic initial guess (coefficients fitted in fit8.py),
    selected by (scaled, sub-high, sub-low) case bits; coefficient load is a
    Clifford XOR network over the 8 monomials of the case bits.
  * result precision wp=28 (model-checked exhaustively: max rel error
    2^-24.92 vs tolerance 2^-24) with one headroom bit in the p register so
    p = 2 + eps at M = 1 cannot wrap; the phase scaling uses F = wp+11.
  * stage-ordered allocation: c3 is unloaded after the Horner stage and the
    selectors are cleaned before the Newton stages, so square / z / y1 reuse
    their qubits; per-stage scratch widths.
"""
from __future__ import annotations

import math
from fractions import Fraction

import kickmix as km
import numpy as np

import sys
sys.path.insert(0, 'verifiers')
from invsqrt.nr_reference_circuit import (
    _add_row, _and, _flag_zero_pair, _normalize, _square, _multiply_m,
    _correct, _denormalize,
)

N_P = 10
WC = 17            # coefficient / y0 bits
D_BITS = 13        # delta bits (weights 2^-2 .. 2^-13)
WSQ = 28           # square bits
WZ = 28            # product bits
WP = 28            # result fractional bits
WIDTH = 2 * N_P + 2

TABLE8 = [
    [0.9999971019040788, 0.49933720858012526, 0.36046784154928435, 0.20907124566419447],
    [0.8944260687964882, 0.35750874526602294, 0.2089537572543799, 0.10321169978500283],
    [0.8164960690574019, 0.27204395228376604, 0.1334465829975059, 0.057402385393393415],
    [0.7559286842416783, 0.21591661517767644, 0.09119882710034714, 0.034743617260076416],
    [0.7071047319232691, 0.17654236314288402, 0.06372231378979422, 0.018479461945033807],
    [0.6324547385160223, 0.1263984290555494, 0.03693815467724494, 0.009122711601970703],
    [0.5773499072426485, 0.09618206172032026, 0.02359024594092746, 0.005073701995994014],
    [0.5345222987207151, 0.07633805138149061, 0.016121827269728734, 0.003070930920943751],
]


def quantized_table(wc: int = WC) -> np.ndarray:
    """(8, 4) integer coefficient magnitudes at 2**wc, c0 clamped below 2**wc."""
    table = np.round(np.array(TABLE8) * (2 ** wc)).astype(np.int64)
    table[:, 0] = np.minimum(table[:, 0], 2 ** wc - 1)
    return table


def _mobius_values(table: np.ndarray) -> list[list[int]]:
    """vals[j][mask] with coef_j(case) = XOR of vals[j][mask] over mask subset of case."""
    vals = []
    for j in range(4):
        v = [0] * 8
        for mask in range(8):
            acc = 0
            for case in range(8):
                if (case & mask) == case:
                    acc ^= int(table[case, j])
            v[mask] = acc
        vals.append(v)
    return vals


VALS = _mobius_values(quantized_table())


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


def _select_cases(builder, inverse: bool, x: km.array, sel: km.array) -> None:
    """sel = (u, v, e2): case = 4*s + 2*u + v with s = top bit of x_norm.

    u = s ? x[WIDTH-2] : x[WIDTH-3]; v = s ? x[WIDTH-3] : x[WIDTH-4];
    e2 = s & x[WIDTH-4] (the 2^-2 delta bit, present only when scaled).
    """
    u, v, e2 = sel
    s = x[WIDTH - 1]
    w1, wh, wq = x[WIDTH - 2], x[WIDTH - 3], x[WIDTH - 4]
    temp = builder.alloc_qubits(1)[0]
    if inverse:
        _and(builder, True, s, wq, e2)
        _mux_inv(builder, v, s, wh, wq, temp)
        _mux_inv(builder, u, s, w1, wh, temp)
    else:
        _mux_fwd(builder, u, s, w1, wh, temp)
        _mux_fwd(builder, v, s, wh, wq, temp)
        _and(builder, False, s, wq, e2)
    builder.free(temp)


def _load8(builder, x: km.array, sel: km.array, coefs: list[km.array],
           only_j: int | None = None) -> None:
    """XOR-loads (or unloads, same op) the case coefficients into coefs.

    With only_j set, only coefficient register j is (un)loaded and the
    product selectors are still derived internally.
    """
    u, v, _e2 = sel
    s = x[WIDTH - 1]
    prods = builder.alloc_qubits(4)
    su, sv, uv, suv = prods
    builder.init_and(s, u, su)
    builder.init_and(s, v, sv)
    builder.init_and(u, v, uv)
    builder.init_and(su, v, suv)
    controls = [(True, 0), (v, 1), (u, 2), (uv, 3), (s, 4), (sv, 5), (su, 6), (suv, 7)]
    js = [only_j] if only_j is not None else range(4)
    for j in js:
        reg = coefs[j]
        for ctrl, mask in controls:
            val = VALS[j][mask]
            if val:
                builder.gf2_iadd(val, target=reg, control=ctrl)
    builder.del_and(su, v, suv)
    builder.del_and(u, v, uv)
    builder.del_and(s, v, sv)
    builder.del_and(s, u, su)
    builder.free(prods)


def _horner8(builder, inverse: bool, x: km.array, sel: km.array,
             coefs: list[km.array], scratch: km.array) -> None:
    """c2 -= T(c3 delta), c1 -= T(c2 delta), c0 -= T(c1 delta); y0 ends in c0."""
    _u, _v, e2 = sel
    delta = [(e2, 2)] + [(x[WIDTH - 2 - m], m) for m in range(3, min(D_BITS, WIDTH - 2) + 1)]
    c0, c1, c2, c3 = coefs
    steps = ((c2, c3), (c1, c2), (c0, c1))
    for acc, mult in (reversed(steps) if inverse else steps):
        for control, m in delta:
            _add_row(builder, inverse, control,
                     [(mult[i], i - m) for i in range(m, WC)], acc, scratch,
                     subtract=True)


def _multiply_y0_wp(builder, inverse: bool, y0: km.array, z: km.array,
                    p: km.array, scratch: km.array) -> None:
    """p := T(y0 * z) at WP fractional bits; p has WP + 2 register bits."""
    wz = len(z) - 2
    for k in range(1, WC + 1):
        e = WP - wz - k
        _add_row(builder, inverse, y0[WC - k],
                 [(z[j], j + e) for j in range(max(0, -e), wz + 2)], p, scratch)


def _phase(builder, y1: km.array) -> None:
    """Phases by y1 / 2^(WP + N_P + 1) turns; the top register bit is the
    headroom bit (weight 1 turn once shifted, always phased as identity)."""
    f = WP + N_P + 1
    for j in range(len(y1)):
        if j < f:
            builder.z_pow(y1[j], Fraction(2) ** (j - f + 1))


def build_variant_circuit() -> km.Circuit:
    builder = km.CircuitBuilder()
    x = builder.create_quantum_register(WIDTH, name='x')
    flags = builder.alloc_qubits(N_P)
    sel = builder.alloc_qubits(3)
    coefs = [builder.alloc_qubits(WC) for _ in range(4)]
    scratch_h = builder.alloc_qubits(WC)

    # Forward: normalize -> select -> load -> Horner.
    _normalize(builder, False, x, flags)
    _select_cases(builder, False, x, sel)
    _load8(builder, x, sel, coefs)
    _horner8(builder, False, x, sel, coefs, scratch_h)

    # Clean c3 (still the loaded coefficient) and selectors; reuse qubits.
    _load8(builder, x, sel, coefs, only_j=3)
    builder.free(coefs[3])
    _select_cases(builder, True, x, sel)
    builder.free(sel)
    builder.free(scratch_h)

    square = builder.alloc_qubits(WSQ)
    z = builder.alloc_qubits(WZ + 2)
    scratch = builder.alloc_qubits(max(WSQ, WZ + 2, WP + 2))
    y0 = coefs[0]
    p_holder = builder.alloc_qubits(WP + 2 + N_P)  # y1 register, p in low bits
    y1 = p_holder
    p = y1[:WP + 2]

    _square(builder, False, y0, square, scratch)
    _multiply_m(builder, False, x, square, z, scratch)
    _correct(builder, False, z)
    _multiply_y0_wp(builder, False, y0, z, p, scratch)
    _denormalize(builder, False, flags, y1)
    _phase(builder, y1)

    # Reverse: erase y1 and restore x, cleaning every scratch register.
    _denormalize(builder, True, flags, y1)
    _multiply_y0_wp(builder, True, y0, z, p, scratch)
    _correct(builder, True, z)
    _multiply_m(builder, True, x, square, z, scratch)
    _square(builder, True, y0, square, scratch)
    builder.free(p_holder)
    builder.free(scratch)
    builder.free(z)
    builder.free(square)

    # Rebuild c3 + selectors, undo Horner / load / select / normalize.
    coefs[3] = builder.alloc_qubits(WC)
    sel = builder.alloc_qubits(3)
    scratch_h = builder.alloc_qubits(WC)
    _select_cases(builder, False, x, sel)
    _load8(builder, x, sel, coefs, only_j=3)
    _horner8(builder, True, x, sel, coefs, scratch_h)
    _load8(builder, x, sel, coefs)
    _select_cases(builder, True, x, sel)
    _normalize(builder, True, x, flags)

    builder.free(scratch_h)
    builder.free(sel)
    for reg in coefs:
        builder.free(reg)
    builder.free(flags)
    return builder.finish_circuit()


def main() -> None:
    circuit = build_variant_circuit()
    circuit.to_file('submission/invsqrt.kmb', format='kmb')
    st = circuit.operation_statistics()
    print(f"qubits={circuit.num_qubits} len={len(circuit)} {st}")


if __name__ == '__main__':
    main()
