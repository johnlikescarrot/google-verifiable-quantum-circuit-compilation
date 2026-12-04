# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Collect the bounded chemistry-agent phase37 divider screen without reruns."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOTICE = Path(__file__).read_text().splitlines()[0][2:]


def main():
    cases = [f'from{start}' for start in range(28, 36)]
    cases += ['restore35', 'restore34_35', 'restore33_35', 'restore32_35',
              'from27_freeglobal', 'from27_up25_26']
    late_counts = json.loads((HERE / 'precision/root12_half_late_restore_counts.json').read_text())
    restores = {f'restore{r["first_restored"]}_35' if r['first_restored'] != 35 else 'restore35':
                r['difference_T_vs_selective27'] for r in late_counts}
    restores.update(from28=7.0, from29=9.5)
    rows = []
    for case in cases:
        path = HERE / 'search' / f'chem_half37_{case}_phase.json'
        result = json.loads(path.read_text())
        assert result['full_domain_inputs'] == 3133452
        assert all(result[key] == 0 for key in
                   ('physical_closed_form_mismatches', 'top_retirement_failures',
                    'seed_overflows', 'seed_LSB_identity_failures'))
        assert result['rounding_mask'] == 0 and result['last_zero']
        row = {'case': case, 'report': str(path),
               'report_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
               'extra_start': result['extra_start'], 'k_overrides': result['k_overrides'],
               'up_rows': result.get('up_rows', []), 'free_global': result['free_global'],
               'refit': result['refit'], 'LP_converged': result['LP_converged'],
               'active_subset_margin_upper_bound_units37': result['history'][-1]['LP_margin_units37'],
               'stopped_on_negative_upper_bound': result.get('stopped_on_negative_upper_bound', False),
               'generic_rotations': result['generic_rotations'],
               'rotation_charge': result['rotation_charge'],
               'physical_product_invariants_pass': True, 'seconds': result['seconds']}
        if case in restores:
            row.update(native_raw_restoration_cost=restores[case],
                       native_raw_saving_vs_raw_bank=34.0-restores[case])
        if case == 'from27_freeglobal':
            row['conditional_raw_arithmetic_saving_before_added_rotation'] = 34.0
        assert result['refit']['failures'] > 0 and result['rotation_charge'] is None
        rows.append(row)
    report = {'copyright': NOTICE,
              'status': 'CLOSED_BOUNDED_PHASE37_SCHEDULE_SCREEN_NO_ACCURACY_PASS',
              'cases': len(rows), 'inputs_per_case': 3133452,
              'shared_product': {'rounding_mask': 0, 'last_zero': True, 'seed_mode': 'floor'},
              'raw_bank': {'mean_toffoli': 1490.5703125, 'T_gates': 4, 'generic_rotations': 33},
              'selected_bank': {'mean_toffoli': 1483.5703125, 'T_gates': 1, 'generic_rotations': 33,
                                'rotation_charge': 242.10660476852465},
              'gross_half_from27_raw_arithmetic_saving': 34.0,
              'finishing_reduction_not_assumed_proven_for_new_circuits': {'mean_toffoli': 7, 'T_gates': 3},
              'conditional_net_saving_formula_if_same_finishing_is_proved':
                  '34 - restored_raw_T + 242.10660476852465 - fitted_rotation_charge',
              'all_full_domain_integer_screens_fail': True,
              'native_whole_circuit_claim': False, 'salt_panels_or_submissions': 0,
              'scope': 'Fourteen specified phase37 schedules, fixed half-product and the local unwrapped linear phase-fit model. Negative LP upper bounds are numerical optimization evidence. This does not exclude a different seed, arithmetic rounding, phase38 endpoint, or a different modular phase-fitting branch.',
              'rows': rows}
    target = HERE / 'search/chem_half37_schedule_summary.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    lines = [NOTICE, '', '# Bounded phase37 half-numerator schedule screen', '',
             '**Result: no accuracy pass in fourteen specified cases. All jobs are complete.**', '',
             'Every case uses the floor half seed, rounding mask zero and last_zero=True. Each exact integer screen covers all 3,133,452 inputs. Product closed-form agreement, top-bit retirement, seed bounds and the seed-LSB identity pass in every case. These results establish arithmetic-model accuracy outcomes; no native whole-circuit, HMR, resource or final-candidate proof is claimed.', '',
             '| Case | Exact fitted failures | Minimum margin, units64 | Last subset-LP upper bound, units37 |',
             '|---|---:|---:|---:|']
    for row in rows:
        lines.append(f'| {row["case"]} | {row["refit"]["failures"]} | {row["refit"]["minimum_margin_units64"]} | {row["active_subset_margin_upper_bound_units37"]:.9f} |')
    lines += ['', 'The free-global case and final two late-restore cases stopped at the first negative subset-LP bound. Their reported fitted failure counts are exact full-domain outcomes for those angles; they are not claimed to be the optimal full-domain failure counts. The other prefix and first two late-restore LPs converged under their recorded tolerance. A negative subset optimum is already an upper bound on the full-domain max-margin LP in this unwrapped fitting branch.', '',
              '## Cost comparison', '',
              'The raw bank has 1490.5703125 mean Toffolis, 4 T gates and 33 generic rotations. The selected final bank has 1483.5703125, 1 T gate and 33 rotations, with rotation charge 242.10660476852465. The half-numerator from27 arithmetic saves 34 mean Toffolis against the raw bank. Fusion measured restoration costs +7 for from28, +9.5 for from29, and +2/+4/+6/+8 for restoring late suffixes beginning at rows35/34/33/32. Thus the tested late schedules retain 32/30/28/26 raw Toffolis before rotation-charge changes. The same finishing reduction on new circuits remains a separate proof obligation. No failed accuracy result receives a modelled feasible full cost.', '',
              '## Reproduce', '', 'Run from /workspace/scratch/394c5ff892d3/recovered/candidate32:', '', '```bash',
              'PYTHONPATH=/workspace/scratch/394c5ff892d3/recovered/candidate32/runtime_deps OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /usr/bin/python3.13 -u research/fusion/refit_half_selective_chem.py --extra-k 1 --extra-start 28 --rounding-mask 0 --last-zero --out research/fusion/search/chem_half37_from28_phase.json',
              "PYTHONPATH=/workspace/scratch/394c5ff892d3/recovered/candidate32/runtime_deps OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /usr/bin/python3.13 -u research/fusion/refit_half_selective_chem.py --extra-k 1 --extra-start 27 --k-overrides '{\"32\":6,\"33\":7,\"34\":8,\"35\":9}' --rounding-mask 0 --last-zero --negative-upper-stop --out research/fusion/search/chem_half37_restore32_35_phase.json",
              'PYTHONPATH=/workspace/scratch/394c5ff892d3/recovered/candidate32/runtime_deps OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /usr/bin/python3.13 -u research/fusion/refit_half_selective_chem.py --extra-k 1 --extra-start 27 --rounding-mask 0 --last-zero --free-global --negative-upper-stop --out research/fusion/search/chem_half37_from27_freeglobal_phase.json',
              '/usr/bin/python3.13 research/fusion/record_half_selective_chem.py', '```', '',
              'Prefix starts28 through35 use the first command with the corresponding start/output. Other late-restore cases use the absolute k overrides in their JSON. The carry-rounding case adds --up-rows 25,26. Source snapshots are beside the later reports; the initial prefix version is search/chem_half37_fitter_v1.py. The complete per-case reports contain all fitted angles, word/phase hashes, source hashes, LP histories and invariant results.', '',
              'The screen closes these specified schedules with this fixed product and fitter. It does not exclude changed seed bits, other arithmetic rounding, phase38 or another modular angle-fitting branch. Root owns the independent phase38 and seed-affine research; no further schedule jobs are active.', '']
    (HERE / 'CHEM_HALF37_SCREEN.md').write_text('\n'.join(lines))
    print(json.dumps({'summary': str(target), 'cases': len(rows), 'all_failed': True}))


if __name__ == '__main__':
    main()
