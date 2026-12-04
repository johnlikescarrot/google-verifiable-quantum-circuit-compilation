"""Forecast exact DF state-preparation T/Q with measured-compliant loader anchors.

This is a planning model, not a candidate ranking: the loader address slope is
calibrated from a measured public R8->R7 crop, and J anchors are measured
compliant builds at R8x143x44/brot8. New shape words need fresh fits and builds.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, '/home/user/verifiers/dfthcsos')
from verify import heuristic_costs

ROOT = Path('/home/user/work')
OUT = ROOT / 'out'
# Exact measured compliant loader anchors at the reference 1,220 addresses.
# J5 uses the current best Jacobi/refit family; other J values use measured
# earlier compliant families, with only partial official-shot evidence for J4/J6.
J_ANCHORS = {
    3: {'toffoli_per_pass': 5960.0, 'evidence': 'three-salt official PASS; arbitrary-payload XOR PASS'},
    4: {'toffoli_per_pass': 9150.0, 'evidence': 'exact metrics + XOR PASS; 1,220-shot official screen'},
    5: {'toffoli_per_pass': 4246.0, 'evidence': 'three-salt official PASS; arbitrary-payload XOR PASS; current best'},
    6: {'toffoli_per_pass': 9074.0, 'evidence': 'exact metrics + XOR PASS; 1,220-shot official screen'},
}
REFERENCE_ADDRESSES = 1220
# Public-clean measured crop: 4,453 at 1,220 addresses -> 4,374 at 1,077.
ADDRESS_SLOPE = (4453.0 - 4374.0) / (1220 - 1077)
LAMBDA = 46.85
rows = []
for R in range(6, 9):
    for B in range(129, 144):
        addresses = 76 + R * B
        for C in range(30, 49):
            for brot in (7, 8):
                for J, anchor in J_ANCHORS.items():
                    h = heuristic_costs(76, R, B, C, brot)
                    Q = h['persistent_qubits'] + J * brot + max(h['temporary_qubits'], 303)
                    loader_b8 = anchor['toffoli_per_pass'] + ADDRESS_SLOPE * (REFERENCE_ADDRESSES - addresses)
                    if brot == 8:
                        loader_point = loader_b8
                        loader_low = loader_high = loader_b8
                    else:
                        # 7-bit words have no measured build. Bound between
                        # output-linear scaling and no saving; rank at midpoint.
                        loader_low = 0.875 * loader_b8
                        loader_high = loader_b8
                        loader_point = (loader_low + loader_high) / 2
                    score = LAMBDA * (h['toffoli'] + 2 * loader_point) * Q
                    rows.append({
                        'R': R, 'B': B, 'C': C, 'brot': brot, 'J': J,
                        'addresses': addresses,
                        'rank_product_RC': R * C,
                        'rank_floor_proxy_pass': R * C >= 290,
                        'stateprep_and_givens_T_exact': h['toffoli'],
                        'persistent_Q_exact': h['persistent_qubits'],
                        'temporary_Q_exact': h['temporary_qubits'],
                        'Q_total_exact': Q,
                        'lambda_assumed': LAMBDA,
                        'loader_toffoli_per_pass_estimate': round(loader_point, 3),
                        'loader_estimate_range': [round(loader_low, 3), round(loader_high, 3)],
                        'loader_anchor_J_evidence': anchor['evidence'],
                        'predicted_score': round(score, 3),
                        'accuracy_status': 'not certified for this shape/word set',
                    })
rows.sort(key=lambda x: x['predicted_score'])
for i, r in enumerate(rows, 1):
    r['rank_all'] = i
rankable = [r for r in rows if r['rank_floor_proxy_pass']]
for i, r in enumerate(rankable, 1):
    r['rank_if_rank_floor_applied'] = i
best_by_family = {}
for r in rankable:
    key = (r['R'], r['C'], r['brot'], r['J'])
    if key not in best_by_family or r['predicted_score'] < best_by_family[key]['predicted_score']:
        best_by_family[key] = r.copy()
family_rows = sorted(best_by_family.values(), key=lambda x: x['predicted_score'])
for i, r in enumerate(family_rows, 1):
    r['rank_family'] = i

out = {
    'status': 'forecast_complete_no_new_candidate',
    'source': '/home/user/verifiers/dfthcsos/verify.py: heuristic_costs',
    'scope': {'R': [6, 7, 8], 'B': [129, 143], 'C': [30, 48], 'brot': [7, 8], 'J': [3, 4, 5, 6]},
    'combinations': len(rows),
    'loader_model': {
        'method': 'Measured compliant J anchor at R8x143x44/brot8, adjusted by empirical Toffoli/address slope from public_clean R8x143 to R7x143 crop; brot7 estimate ranges from output-bit-linear saving to no saving.',
        'reference_addresses': REFERENCE_ADDRESSES,
        'address_slope_toffoli_per_address': ADDRESS_SLOPE,
        'address_calibration': {'R8x143': 4453, 'R7x143_crop': 4374, 'addresses': [1220, 1077]},
        'J_anchors': J_ANCHORS,
        'limitations': ['Only the address slope is shared across loader families.', 'J4/J6 anchors are older compliant builds with only a 1,220-shot official screen.', 'Brot7 is an unbuilt extrapolation.', 'New shape words can change loader cost and must be synthesized and XOR-checked.'],
    },
    'eligibility': 'Forecasts only. No row is an official candidate until a shape-specific factorization passes both exact 20 mHa gates, has compliant loaders, and passes XOR plus three-salt official verification.',
    'best_all': rows[0],
    'best_rank_floor_proxy': rankable[0] if rankable else None,
    'top_40_all': rows[:40],
    'top_40_rank_floor_proxy': rankable[:40],
    'shape_families_best_B': len(family_rows),
    'top_40_families_best_B': family_rows[:40],
    'all_rows': rows,
}
(OUT / 'shape_frontier.json').write_text(json.dumps(out, indent=2) + '\n')
print('combinations', len(rows), 'best_all', rows[0])
print('best_rank_floor_proxy', rankable[0])
print('top rank-floor rows')
for r in rankable[:15]:
    print(r['rank_if_rank_floor_applied'], r['R'], r['B'], r['C'], r['brot'], r['J'], r['predicted_score'], r['loader_toffoli_per_pass_estimate'], r['rank_product_RC'])
