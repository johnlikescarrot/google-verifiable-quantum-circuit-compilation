#!/usr/bin/env python3
"""Emit and self-check one affine-conjugated, genuine XOR loader.

The input map is z_old = M z_new XOR b.  The generated circuit conjugates its
core by z_new = M^{-1}(z_physical XOR b), preserving the physical address and
arbitrary payload while allowing the decomposed core's z-cache needs to
change.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path('/home/user/work')
LOCAL_CODE = Path(__file__).resolve().parent
CODE = LOCAL_CODE if (LOCAL_CODE / 'emit_cap8s.py').exists() else ROOT / 'out/candidates/public_clean_target_cap8s_v3/code'
sys.path.insert(0, str(CODE))
import emit_cap8s as emitter  # noqa: E402


def matrix_from_rows(rows: list[int]) -> np.ndarray:
    M = np.zeros((4, 4), dtype=np.uint8)
    for i, mask in enumerate(rows):
        for j in range(4):
            M[i, j] = (int(mask) >> j) & 1
    return M


def inv_gf2(A: np.ndarray) -> np.ndarray:
    aug = np.concatenate([A.copy() & 1, np.eye(4, dtype=np.uint8)], axis=1)
    for col in range(4):
        pivots = np.flatnonzero(aug[col:, col])
        if len(pivots) == 0:
            raise ValueError('matrix is singular over GF(2)')
        p = col + int(pivots[0])
        aug[[col, p]] = aug[[p, col]]
        for r in range(4):
            if r != col and aug[r, col]:
                aug[r] ^= aug[col]
    return aug[:, 4:]


def row_masks(A: np.ndarray) -> list[int]:
    return [sum(int(A[i, j]) << j for j in range(4)) for i in range(4)]


def cnot_network(A: np.ndarray) -> list[tuple[int, int]]:
    """Return (control,target) gates whose net map is A*x over GF(2)."""
    work = A.copy() & 1
    reduce_ops: list[tuple[int, int]] = []

    def add(control: int, target: int) -> None:
        work[target] ^= work[control]
        reduce_ops.append((control, target))

    for col in range(4):
        pivots = np.flatnonzero(work[col:, col])
        if len(pivots) == 0:
            raise ValueError('matrix is singular over GF(2)')
        piv = col + int(pivots[0])
        if piv != col:
            # Three CNOTs implement a row swap, with matching bit-line CNOTs.
            add(piv, col)
            add(col, piv)
            add(piv, col)
        for r in range(4):
            if r != col and work[r, col]:
                add(col, r)
    if not np.array_equal(work, np.eye(4, dtype=np.uint8)):
        raise AssertionError('GF(2) elimination did not reach identity')
    return list(reversed(reduce_ops))


def apply_affine(builder, selection, A: np.ndarray, offset: int) -> None:
    for control, target in cnot_network(A):
        builder.cx(selection[control], selection[target])
    for bit in range(4):
        if (offset >> bit) & 1:
            builder.x(selection[bit])


def make_affine_builder(A: np.ndarray, c: int, M: np.ndarray, b: int):
    original = emitter.km.CircuitBuilder

    class AffineBuilder:
        def __init__(self, *args, **kwargs):
            self.inner = original(*args, **kwargs)
            self.selection = None

        def create_quantum_register(self, n, name):
            reg = self.inner.create_quantum_register(n, name)
            if name == 'selection':
                self.selection = reg
                apply_affine(self.inner, reg, A, c)
            return reg

        def finish_circuit(self):
            if self.selection is None:
                raise AssertionError('selection register was not created')
            apply_affine(self.inner, self.selection, M, b)
            return self.inner.finish_circuit()

        def __getattr__(self, name):
            return getattr(self.inner, name)

    return original, AffineBuilder


def emit(k: int, decomp_path: Path, words_path: Path, out_path: Path,
         rows: list[int], offset: int, decomp_out: Path | None = None) -> dict:
    M = matrix_from_rows(rows)
    Minv = inv_gf2(M)
    bvec = np.array([(offset >> i) & 1 for i in range(4)], dtype=np.uint8)
    pre_offset = sum(int(x) << i for i, x in enumerate((Minv @ bvec) & 1))
    z = np.arange(16, dtype=np.uint8)
    oldz = np.zeros(16, dtype=np.uint8)
    for i in range(4):
        parity = np.zeros(16, dtype=np.uint8)
        for j in range(4):
            if M[i, j]:
                parity ^= ((z >> j) & 1).astype(np.uint8)
        oldz |= parity << i
    perm = oldz ^ np.uint8(offset)

    words = np.load(words_path, allow_pickle=False)['angle_words'].astype(np.int64)
    delta_old = emitter.delta_bits(words, k)
    d = np.load(decomp_path, allow_pickle=False)
    Ay = d['Ay'].astype(np.uint8)
    az = d['az'].astype(np.uint8)[:, perm]
    By = d['By'].astype(np.uint8)
    bz = d['bz'].astype(np.uint8)[:, perm]
    cfan = d['c'].astype(np.uint8)

    decomp_out = decomp_out or out_path.with_suffix('.decomp.npz')
    decomp_out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(decomp_out, Ay=Ay, az=az, By=By, bz=bz, c=cfan,
                        affine_rows=np.asarray(rows, dtype=np.uint8),
                        affine_offset=np.asarray([offset], dtype=np.uint8))

    # Recover the exact full-grid extension of the old table as product output
    # plus its free F(y) XOR G(z) residual, then compose it with the affine map.
    P = emitter.product_table(Ay, d['az'].astype(np.uint8), By,
                              d['bz'].astype(np.uint8))[:, :]
    prod_old = ((P.T.astype(np.int64) @ cfan.astype(np.int64)) & 1).astype(np.uint8)
    resid_valid = delta_old ^ prod_old[:1220]
    F = resid_valid[16 * np.arange(77)]
    G = resid_valid[:16] ^ resid_valid[0]
    ygrid = np.arange(1232) >> 4
    zgrid = np.arange(1232) & 15
    resid_full = F[ygrid] ^ G[zgrid]
    old_full = prod_old ^ resid_full
    transformed_full = old_full.reshape(77, 16, 40)[:, perm, :].reshape(1232, 40)
    delta_new = transformed_full[:1220].copy()
    if not emitter.check_products(delta_new, Ay, az, By, bz, cfan):
        raise ValueError('affine-composed decomposition does not cover transformed full-grid extension')

    Ay, az, By, bz, cfan, freeconst, cleanup_stats = emitter.cleanup(Ay, az, By, bz, cfan)
    original, patched = make_affine_builder(Minv, pre_offset, M, offset)
    emitter.km.CircuitBuilder = patched
    try:
        circ, stats = emitter.build_circuit(delta_new, Ay, az, By, bz, cfan, freeconst)
    finally:
        emitter.km.CircuitBuilder = original
    verified = emitter.verify_emitted(circ, delta_old)
    if verified['n_ccx'] != stats['n_ccx'] or verified['qubits'] > 128:
        raise AssertionError((verified, stats))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    circ.to_file(str(out_path), format='kmb')
    stats.update({'k': k, 'cleanup': cleanup_stats, 'out': str(out_path),
                  'decomposition': str(decomp_out),
                  'affine_rows': [int(x) for x in rows], 'affine_offset': int(offset),
                  'pre_rows': row_masks(Minv), 'pre_offset': int(pre_offset),
                  'cnot_count_each_direction': len(cnot_network(Minv)),
                  'verified_physical_delta': True})
    import os
    if os.environ.get('PLAN_OUT'):
        stats['plan_path'] = os.environ['PLAN_OUT']
    return stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--k', type=int, required=True)
    ap.add_argument('--decomp', type=Path, required=True)
    ap.add_argument('--words', type=Path, default=ROOT / 'out/candidates/public_clean_target_cap8s_v3/submission.npz')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--decomp-out', type=Path, default=None)
    ap.add_argument('--rows', type=int, nargs=4, required=True)
    ap.add_argument('--offset', type=int, default=0)
    args = ap.parse_args()
    result = emit(args.k, args.decomp, args.words, args.out,
                  args.rows, args.offset, args.decomp_out)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
