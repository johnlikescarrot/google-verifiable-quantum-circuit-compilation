#!/usr/bin/env python3
"""Compare exact sequence-planner cost for identity and lowest-incidence GL(4,2) maps."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path('/workspaces/vqcc/df_pipe')
sys.path.insert(0, '/workspaces/vqcc/bundle/df_mc_tools/tools')
sys.path.insert(0, '/workspaces/vqcc/bundle/df_compiler/dfcx_decomp')
sys.path.insert(0, str(ROOT / 'out/tools'))

from search_z_affine_full import gl4_affine_permutations, anf_table, DECOMP, NL
from seq_zplan import solve_seq
from emit_cap8s import load_decomp, cleanup, product_table, anf16, needed_monos
from loader_spec import load_words, delta_bits

WORDS = '/workspaces/vqcc/bundle/df_compiler/candidate_late/submission.npz'
OUT = ROOT / 'out/candidates/dontcare_output_basis'


def compose_bits(tt: np.ndarray, p: np.ndarray) -> np.ndarray:
    return np.asarray(tt, dtype=np.uint8)[p]


def residual_free(delta, Ay, az, By, bz, c):
    P = product_table(Ay, az, By, bz)[:, :1220]
    Pc = ((P.T.astype(np.int64) @ c.astype(np.int64)) & 1).astype(np.uint8)
    R = delta ^ Pc
    Fy = np.zeros((40, 77), np.uint8)
    Gz = np.zeros((40, 16), np.uint8)
    for j in range(40):
        col = R[:, j]
        Fy[j] = np.asarray([col[16 * y] for y in range(77)], np.uint8)
        Gz[j] = col[:16] ^ col[0]
        chk = np.array([Fy[j, y] ^ Gz[j, z] for y in range(77) for z in range(16)], np.uint8)[:1220]
        if not np.array_equal(chk, col):
            raise ValueError(f'original residual not separable at bit {j}')
    return Fy, Gz


def exact_plan(needs_all, phases):
    ans = []
    for P in phases:
        r = solve_seq(needs_all, P, cap=8, time_limit=10.0, verbose=False)
        if r is not None:
            ans.append({'P': P, 'computes': int(r['computes']), 'status': str(r['status']),
                        'bound': None if r.get('bound') is None else float(r['bound']),
                        'n_uniq': int(r['n_uniq']), 'phases': r['phases']})
    return ans


def evaluate(loader, d, words, map_index, perms, phases):
    delta = delta_bits(words, loader)
    Ay, az, By, bz, c = load_decomp(d)
    Ay, az, By, bz, c, freeconst, cleanup_stats = cleanup(Ay, az, By, bz, c)
    Fy, Gz = residual_free(delta, Ay, az, By, bz, c)
    p = perms[map_index].astype(np.int64)
    azp = np.stack([compose_bits(row, p) for row in az])
    bzp = np.stack([compose_bits(row, p) for row in bz])
    Gzp = np.stack([compose_bits(row, p) for row in Gz])
    need_list = [needed_monos(azp[i], bzp[i]) for i in range(len(Ay))]
    gmonos = set()
    for row in Gzp:
        gmonos |= (set(int(m) for m in np.nonzero(anf16(row))[0]) - {0, 1, 2, 4, 8})
    needs_all = need_list + [{m} for m in sorted(gmonos)]
    seq = exact_plan(needs_all, phases)
    # Exact functional check of the coordinate substitution on every valid address.
    base_prod = product_table(Ay, az, By, bz)
    mapped_prod = product_table(Ay, azp, By, bzp)
    for a in range(1220):
        y, z = a >> 4, a & 15
        zp = next(q for q in range(16) if int(perms[map_index, q]) == z)
        if not np.array_equal(base_prod[:, a], mapped_prod[:, 16 * y + zp]):
            raise AssertionError(f'product coordinate mismatch loader {loader}, a={a}')
    base_need = [needed_monos(az[i], bz[i]) for i in range(len(Ay))]
    baseline_incidence = sum(map(len, base_need))
    transformed_incidence = sum(map(len, need_list))
    return {'loader': loader, 'map_index': int(map_index), 'products': len(Ay),
            'baseline_product_need_incidence': int(baseline_incidence),
            'transformed_product_need_incidence': int(transformed_incidence),
            'gmonos': sorted(gmonos), 'cleanup': cleanup_stats,
            'planner': seq}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('loaders', type=int, nargs='*', default=[2, 8])
    ap.add_argument('--tag', default='')
    ap.add_argument('--phases', type=int, nargs='+', default=[3, 4, 5])
    args = ap.parse_args()
    perms, labels = gl4_affine_permutations()
    words = load_words(WORDS)
    suffix = f'_{args.tag}' if args.tag else ''
    status_path = OUT / f'z_affine_plans{suffix}_status.json'
    status = {'state': 'running', 'start_utc': datetime.now(timezone.utc).isoformat(),
              'loaders_requested': args.loaders, 'completed_loaders': [], 'current_loader': None}
    status_path.write_text(json.dumps(status, indent=2) + '\n')
    for loader in args.loaders:
        status['current_loader'] = loader
        status_path.write_text(json.dumps(status, indent=2) + '\n')
        d = DECOMP / (('public_decomp' if loader < 4 else 'public_lower') + f'{loader}.npz')
        stat = json.load(open(OUT / f'k{loader}_z_affine_full.json'))
        target_coverage = '54' if '54' in stat['minimum_need_map_by_coverage'] else '55'
        best_idx = int(stat['minimum_need_map_by_coverage'][target_coverage])
        records = [evaluate(loader, d, words, 0, perms, tuple(args.phases)),
                   evaluate(loader, d, words, best_idx, perms, tuple(args.phases))]
        for record in records:
            rows, b = labels[record['map_index']]
            record['map'] = {'rows': list(rows), 'translation': int(b)}
        obj = {'loader': loader, 'target_pair_coverage': target_coverage,
               'identity_vs_candidate_map': records}
        path = OUT / f'k{loader}_z_affine_plans{suffix}.json'
        path.write_text(json.dumps(obj, indent=2) + '\n')
        concise = []
        for record in records:
            concise.append({'index': record['map_index'], 'incidence': record['transformed_product_need_incidence'],
                            'plans': [{'P': p['P'], 'computes': p['computes'], 'status': p['status']} for p in record['planner']]})
        print(json.dumps({'loader': loader, 'identity_vs_best': concise}, sort_keys=True), flush=True)
        status['completed_loaders'].append(loader)
        status['current_loader'] = None
        status['last_result'] = concise
        status_path.write_text(json.dumps(status, indent=2) + '\n')
    status.update({'state': 'complete', 'finish_utc': datetime.now(timezone.utc).isoformat()})
    status_path.write_text(json.dumps(status, indent=2) + '\n')


if __name__ == '__main__':
    main()
