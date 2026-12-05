#!/usr/bin/env python3
"""Compile 15 exact arbitrary-payload ANGLE XOR loaders from a word archive.

The current verified angle table uses a saved low-Toffoli decomposition family.
For any other table, this compiler falls back to an exact mixed-ANF factorization:
each nonconstant z monomial coefficient that changes with y becomes a single
clean product term.  The trusted 128-qubit emitter still checks every address,
the arbitrary payload action, phase correction, selection restoration, and
workspace cleanup before writing each KMB.

This is an exact upper-bound compiler for J=5, brot<=8 (and any J,brot whose
payload plus the fixed 77-qubit workspace fits in 128 qubits).  For nearby
5x8 tables it preserves the known-good factorization and factors only the
XOR correction; for unrelated tables it uses the full mixed-ANF fallback.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path('/home/user/work')
EMITTER_DIR = ROOT / 'out/tools/dfmc_cap8'
OPTIMIZED = ROOT / 'out/candidates/isabe_relaxed_affine_v1'
sys.path.insert(0, str(EMITTER_DIR))
sys.path.insert(0, str(ROOT / 'out/tools'))
import emit_cap8s as emitter  # noqa: E402
from loader_spec import L, Y, check_products  # noqa: E402


def _angle_hash(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def _delta(words: np.ndarray, k: int, j: int, brot: int) -> np.ndarray:
    now = words[:, k * j:(k + 1) * j].astype(np.int64)
    prev = np.zeros_like(now)
    if k:
        prev = words[:, (k - 1) * j:k * j].astype(np.int64)
    d = now ^ prev
    return ((d[:, :, None] >> np.arange(brot)) & 1).reshape(words.shape[0], j * brot).astype(np.uint8)


def _independent_rows_gf2(matrix: np.ndarray) -> list[int]:
    """Indices of a row basis, selected deterministically over GF(2)."""
    basis: dict[int, np.ndarray] = {}
    selected: list[int] = []
    for i, row in enumerate(np.asarray(matrix, dtype=np.uint8) & 1):
        v = row.copy()
        for p in sorted(basis):
            if v[p]:
                v ^= basis[p]
        nz = np.flatnonzero(v)
        if len(nz):
            p = int(nz[0])
            basis[p] = v
            selected.append(i)
    return selected


def _inverse_gf2(matrix: np.ndarray) -> np.ndarray:
    """Invert a nonsingular square GF(2) matrix."""
    a = np.asarray(matrix, dtype=np.uint8) & 1
    n, m = a.shape
    if n != m:
        raise ValueError(f'expected square matrix, got {a.shape}')
    work = np.concatenate((a.copy(), np.eye(n, dtype=np.uint8)), axis=1)
    for col in range(n):
        candidates = np.flatnonzero(work[col:, col])
        if not len(candidates):
            raise ValueError('singular GF(2) matrix')
        pivot = col + int(candidates[0])
        if pivot != col:
            work[[col, pivot]] = work[[pivot, col]]
        rows = np.flatnonzero(work[:, col])
        rows = rows[rows != col]
        if len(rows):
            work[rows] ^= work[col]
    if not np.array_equal(work[:, :n], np.eye(n, dtype=np.uint8)):
        raise AssertionError('GF(2) inversion failed')
    return work[:, n:]


def _rank_factor_gf2(matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return A,B with M=A@B over GF(2), using rank(M) inner products."""
    m = np.asarray(matrix, dtype=np.uint8) & 1
    if m.ndim != 2:
        raise ValueError(f'expected a matrix, got {m.shape}')
    row_idx = _independent_rows_gf2(m)
    rank = len(row_idx)
    if rank == 0:
        return np.zeros((m.shape[0], 0), dtype=np.uint8), np.zeros((0, m.shape[1]), dtype=np.uint8)
    b = m[row_idx].copy()
    col_idx = _independent_rows_gf2(b.T)
    if len(col_idx) != rank:
        raise AssertionError(f'row basis has rank {rank}, but column basis has rank {len(col_idx)}')
    inverse = _inverse_gf2(b[:, col_idx])
    a = ((m[:, col_idx].astype(np.uint16) @ inverse.astype(np.uint16)) & 1).astype(np.uint8)
    if not np.array_equal((a.astype(np.uint16) @ b.astype(np.uint16)) & 1, m):
        raise AssertionError('GF(2) rank factorization does not reconstruct its matrix')
    return a, b


def _mixed_anf_decomposition(delta: np.ndarray) -> dict[str, np.ndarray]:
    """Exact mixed-ANF decomposition with per-monomial GF(2) rank sharing.

    For each z monomial, factor its y-by-output coefficient matrix as A@B.
    Every inner product becomes one clean product of an arbitrary y function
    and the z monomial, fanned out to the corresponding output mask.
    """
    nout = delta.shape[1]
    full = np.zeros((Y, 16, nout), dtype=np.uint8)
    full.reshape(Y * 16, nout)[:delta.shape[0]] = delta
    # Padding is a don't-care.  Extend it by the y=0 row so absent y blocks
    # contribute no mixed y/z coefficients.
    length = delta.shape[0]
    if length < 16:
        full[0, length:] = full[0, 0]
    row0 = full[0].copy()
    flat = full.reshape(Y * 16, nout)
    if length < Y * 16:
        flat[length:] = row0[np.arange(length, Y * 16) % 16]
    # Mobius transform over the low four address bits, independently per y/output.
    anf = full.copy()
    for bit in range(4):
        for z in range(16):
            if z & (1 << bit):
                anf[:, z, :] ^= anf[:, z ^ (1 << bit), :]
    raw_factors: list[tuple[int, np.ndarray, np.ndarray]] = []
    for mask in range(1, 16):
        coeff = anf[1:, mask, :] ^ anf[0, mask, :]
        left, right = _rank_factor_gf2(coeff)
        for term in range(left.shape[1]):
            if right[term].any():
                raw_factors.append((mask, left[:, term].copy(), right[term].copy()))
    # Distributivity lets equal y/output factors share one product whose z
    # control is the XOR of several monomials.  Keep each merged control's
    # dependency closure within the eight clean z-cache slots.
    grouped: dict[tuple[bytes, bytes], tuple[np.ndarray, np.ndarray, set[int]]] = {}
    for mask, yfunc, fan in raw_factors:
        key = (yfunc.tobytes(), fan.tobytes())
        if key not in grouped:
            grouped[key] = (yfunc, fan, set())
        # XOR parity keeps this grouping exact even if a future factorizer
        # returns the same rank-one factor more than once for one monomial.
        masks = grouped[key][2]
        if mask in masks:
            masks.remove(mask)
        else:
            masks.add(mask)
    factors: list[tuple[list[int], np.ndarray, np.ndarray]] = []
    for yfunc, fan, masks in grouped.values():
        bins: list[list[int]] = []
        for mask in sorted(masks, key=lambda x: (x.bit_count(), x)):
            choices = []
            for bi, bin_masks in enumerate(bins):
                closure = emitter.need_closure(set(bin_masks) | {mask})
                if len(closure) <= 8:
                    choices.append((len(closure), len(bin_masks), bi))
            if choices:
                _, _, bi = min(choices)
                bins[bi].append(mask)
            else:
                bins.append([mask])
        for bin_masks in bins:
            factors.append((bin_masks, yfunc.copy(), fan.copy()))
    t = len(factors)
    Ay = np.zeros((t, Y), dtype=np.uint8)
    az = np.zeros((t, 16), dtype=np.uint8)
    By = np.zeros((t, Y), dtype=np.uint8)
    bz = np.zeros((t, 16), dtype=np.uint8)
    c = np.zeros((t, nout), dtype=np.uint8)
    zgrid = np.arange(16)
    for i, (masks, yfunc, fan) in enumerate(factors):
        Ay[i, 1:] = yfunc
        for zmask in masks:
            bz[i] ^= ((zgrid & zmask) == zmask).astype(np.uint8)
        c[i] = fan
    return {'Ay': Ay, 'az': az, 'By': By, 'bz': bz, 'c': c}


def _combined_decomposition(base_path: Path, correction: np.ndarray) -> dict[str, np.ndarray]:
    """Preserve a known exact factorization and append an exact table correction."""
    base = np.load(base_path, allow_pickle=False)
    corr = _mixed_anf_decomposition(correction)
    return {name: np.concatenate([base[name].astype(np.uint8), corr[name]], axis=0)
            for name in ('Ay', 'az', 'By', 'bz', 'c')}


def _heuristic_phase_plan(delta: np.ndarray, decomp: dict[str, np.ndarray], cap: int = 8) -> dict:
    """Pack exact per-product cache closures into safe, dependency-closed phases."""
    Ay, az, By, bz, c, _, _ = emitter.cleanup(
        decomp['Ay'], decomp['az'], decomp['By'], decomp['bz'], decomp['c'])
    product = emitter.product_table(Ay, az, By, bz)[:, :delta.shape[0]]
    pc = ((product.T.astype(np.int64) @ c.astype(np.int64)) & 1).astype(np.uint8)
    residual = delta ^ pc
    gmonos: set[int] = set()
    for bit in range(delta.shape[1]):
        gmonos |= emitter.zsupport(residual[:16, bit] ^ residual[0, bit]) - emitter.LIN - {0}
    needs = {frozenset(emitter.needed_monos(az[i], bz[i])) for i in range(len(Ay))}
    needs |= {frozenset({m}) for m in gmonos}
    needs.discard(frozenset())
    items = []
    for need in needs:
        closure = frozenset(emitter.need_closure(set(need)))
        if len(closure) > cap:
            raise ValueError(f'one product needs {len(closure)} caches, exceeds cap {cap}: {sorted(need)}')
        items.append((need, closure))
    items.sort(key=lambda item: (-len(item[1]), -len(item[0]), tuple(sorted(item[0]))))
    phases: list[set[int]] = []
    for _, closure in items:
        choices = [i for i, live in enumerate(phases) if len(live | set(closure)) <= cap]
        if choices:
            i = min(choices, key=lambda n: (len(phases[n] | set(closure)) - len(phases[n]),
                                            len(phases[n]), n))
            phases[i] |= set(closure)
        else:
            phases.append(set(closure))
    phases = [p for p in phases if p]
    if len(phases) <= 9:
        phase_dicts = [{'live': tuple(sorted(s)), 'idxs': []} for s in phases]
        phases, _, _, reuse = emitter._best_phase_reuse_order(phase_dicts)
        z_cache_computes = int(reuse['z_cache_computes'])
        phases = [set(x['live']) for x in phases]
    if not phases:
        phases = [set()]
        z_cache_computes = 0
    elif len(phases) > 9:
        z_cache_computes = int(sum(len(p) for p in phases))
    for need, _ in items:
        if not any(set(need) <= phase for phase in phases):
            raise AssertionError(f'phase planner missed need {sorted(need)}')
    return {'phases': [sorted(int(m) for m in phase) for phase in phases],
            'phase_count': len(phases), 'max_live': max(map(len, phases)),
            'distinct_needs': len(items), 'z_cache_computes': z_cache_computes}


def _write_submission(words_path: Path, out: Path) -> tuple[np.ndarray, dict]:
    src = np.load(words_path, allow_pickle=False)
    arrays = {k: src[k].copy() for k in src.files}
    if 'angle_words' not in arrays or 'tree_edges' not in arrays or 'brot' not in arrays:
        raise ValueError('input archive must contain angle_words, tree_edges, and brot')
    words = np.asarray(arrays['angle_words'], dtype=np.int64)
    brot = int(np.asarray(arrays['brot']).reshape(-1)[0])
    if words.ndim != 2 or not 1 <= words.shape[0] <= L or words.shape[1] % 15:
        raise ValueError(f'expected angle_words shape (n, 15*J), 1 <= n <= {L}; got {words.shape}')
    j = words.shape[1] // 15
    if words.min() < 0 or words.max() >= (1 << brot):
        raise ValueError('angle_words contain values outside the declared brot width')
    if np.asarray(arrays['tree_edges']).shape != (words.shape[1], 2):
        raise ValueError('tree_edges must have one (parent,child) row per angle column')
    if 11 + j * brot + 69 + 8 > 128:
        raise ValueError(f'J={j}, brot={brot} does not leave the required 77 clean workspace qubits')
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / 'submission.npz', **arrays)
    return words, {'J': j, 'brot': brot, 'K': 15, 'addresses': int(words.shape[0]),
                   'angle_words_sha256': _angle_hash(words)}


def compile_family(words_path: Path, out: Path, optimized_source: bool = True,
                   generic_only: bool = False, seq_phases: str = '3,4',
                   seq_tl: float = 60.0, mip_plan: bool = False) -> dict:
    words, meta = _write_submission(words_path, out)
    j, brot = meta['J'], meta['brot']
    if j != 5:
        # The table dimensions are inferred, but the saved low-level module's
        # candidate architecture and contract data are currently five rotations
        # per loader.  Generic emission supports a different J as well.
        pass
    addresses = meta['addresses']
    emitter.configure_output_shape(j, brot, addresses)
    stats = []
    if optimized_source and not generic_only and addresses == L and brot == 8 and j == 5 and \
            meta['angle_words_sha256'] == _angle_hash(np.load(OPTIMIZED / 'submission.npz')['angle_words']):
        saved = json.loads((OPTIMIZED / 'build_stats.json').read_text())
        for k in range(15):
            shutil.copy2(OPTIMIZED / f'angle_k_{k}.kmb', out / f'angle_k_{k}.kmb')
            row = dict(saved[k])
            row['k'] = k
            row['out'] = str(out / f'angle_k_{k}.kmb')
            row['compiler_path'] = 'exact-hash-matched verified relaxed-affine decomposition'
            stats.append(row)
    else:
        os.environ['SEQ_P'] = seq_phases
        os.environ['SEQ_TL'] = str(seq_tl)
        base_words = np.load(OPTIMIZED / 'submission.npz', allow_pickle=False)['angle_words'].astype(np.int64)
        for k in range(15):
            delta = _delta(words, k, j, brot)
            correction_terms = 0
            direct = _mixed_anf_decomposition(delta)
            direct_clean = emitter.cleanup(direct['Ay'], direct['az'], direct['By'], direct['bz'], direct['c'])
            direct_rows = len(direct_clean[0])
            if not generic_only and addresses == L and j == 5 and brot == 8:
                base_delta = _delta(base_words, k, j, brot)
                correction = delta ^ base_delta
                source_name = f'source_public_lower{k}.npz' if k >= 11 else f'source_public_decomp{k}.npz'
                base_path = OPTIMIZED / 'decompositions' / source_name
                hybrid = _combined_decomposition(base_path, correction)
                hybrid_clean = emitter.cleanup(hybrid['Ay'], hybrid['az'], hybrid['By'], hybrid['bz'], hybrid['c'])
                if len(hybrid_clean[0]) <= direct_rows:
                    decomp = hybrid
                    correction_terms = int(len(decomp['c']) - len(np.load(base_path, allow_pickle=False)['c']))
                    compiler_path = 'verified relaxed-affine family + exact mixed-ANF XOR correction'
                else:
                    decomp = direct
                    compiler_path = 'exact mixed-ANF fallback (lower product count than base correction)'
            else:
                decomp = direct
                compiler_path = 'exact mixed-ANF fallback'
            if not check_products(delta, decomp['Ay'], decomp['az'], decomp['By'], decomp['bz'], decomp['c']):
                raise AssertionError(f'k={k}: mixed-ANF decomposition failed exact free-residual check')
            dpath = out / 'decompositions' / f'decomp_k{k}.npz'
            dpath.parent.mkdir(exist_ok=True)
            np.savez_compressed(dpath, **decomp)
            if mip_plan:
                plan = None
                os.environ.pop('PLAN_IN', None)
            else:
                plan = _heuristic_phase_plan(delta, decomp)
                ppath = out / 'plans' / f'heuristic_plan_k{k}.json'
                ppath.parent.mkdir(exist_ok=True)
                ppath.write_text(json.dumps(plan, indent=2) + '\n')
                os.environ['PLAN_IN'] = str(ppath)
            row = emitter.emit_delta(k, dpath, out / f'angle_k_{k}.kmb', delta,
                                     nj=j, brot=brot, addresses=addresses, verbose=True)
            row['compiler_path'] = compiler_path
            row['correction_product_terms'] = correction_terms
            row['generic_product_terms'] = int(len(decomp['c'])) if 'mixed-ANF fallback' in compiler_path else None
            row['phase_planner'] = plan
            stats.append(row)
    summary = {
        **meta,
        'input_npz_sha256': hashlib.sha256(words_path.read_bytes()).hexdigest(),
        'compiler': 'compile_xor_loaders.py',
        'loader_count': 15,
        'per_loader': stats,
        'toffoli_per_pass': int(sum(x['n_ccx'] for x in stats)),
        'qubits_max': int(max(x['qubits'] for x in stats)),
        'xor_contract_pending': True,
        'official_verification_applicable': False,
    }
    (out / 'compile_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('words_npz', type=Path)
    ap.add_argument('out_dir', type=Path)
    ap.add_argument('--generic-only', action='store_true',
                    help='ignore the known-good family and use the full mixed-ANF fallback')
    ap.add_argument('--seq-phases', default='3,4')
    ap.add_argument('--seq-time-limit', type=float, default=60.0,
                    help='time limit per phase-count MILP when --mip-plan is selected')
    ap.add_argument('--mip-plan', action='store_true',
                    help='use the slower sequence MILP instead of the deterministic closure packer')
    args = ap.parse_args()
    result = compile_family(args.words_npz, args.out_dir,
                            optimized_source=True, generic_only=args.generic_only,
                            seq_phases=args.seq_phases, seq_tl=args.seq_time_limit,
                            mip_plan=args.mip_plan)
    print(json.dumps({k: v for k, v in result.items() if k != 'per_loader'}, indent=2))


if __name__ == '__main__':
    main()
