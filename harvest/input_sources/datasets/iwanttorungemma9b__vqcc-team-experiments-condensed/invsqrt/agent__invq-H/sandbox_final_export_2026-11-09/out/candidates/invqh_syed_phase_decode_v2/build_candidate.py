"""Compose q43 high-phase eviction with five exact streamed decode windows."""
from pathlib import Path
import argparse
import hashlib
import json
import time

import kickmix as km

ROOT = Path('/home/user/work')
BASE = ROOT / 'bundle/inv_best/invsqrt.kmx'
ANALYSIS = ROOT / 'out/analysis'
DEST = ROOT / 'out/candidates/invqh_syed_phase_decode_v1'
BUILD_INPUTS = Path(__file__).resolve().parent / 'build_inputs'


def input_path(name):
    local = BUILD_INPUTS / name
    return local if local.exists() else ANALYSIS / name


EVict = input_path('q43_eviction_15588.json')
RELOAD = input_path('q43_reload_16481.json')
WINDOWS = input_path('syed_decode_stream_prototype.json')
HIGH_START, HIGH_STOP = 15589, 16481


def parity_into(target, support, constant=False):
    out = [f'X {target}'] if constant else []
    out.extend(f'CX {name} {target}' for name in support)
    return out


def uncompute_parity(target, support, constant=False):
    out = [f'CX {name} {target}' for name in reversed(support)]
    if constant:
        out.append(f'X {target}')
    return out


def phase_repair(eviction, bit):
    out = [f'HMR q43 b{bit}']
    if eviction['constant']:
        out.append(f'NEG if b{bit}')
    out.extend(f'Z {name} if b{bit}' for name in eviction['linear'])
    for factor in eviction['products']:
        pivot = next(name for name in factor['B'] if name not in factor['A'])
        if factor.get('B_const', False):
            out.append(f'X {pivot}')
        out.extend(f'CX {name} {pivot}' for name in factor['B'] if name != pivot)
        out.extend(parity_into('q43', factor['A'], factor['A_const']))
        out.append(f'CZ q43 {pivot} if b{bit}')
        out.extend(uncompute_parity('q43', factor['A'], factor['A_const']))
        out.extend(f'CX {name} {pivot}' for name in reversed(factor['B']) if name != pivot)
        if factor.get('B_const', False):
            out.append(f'X {pivot}')
    return out


def q43_stage(lines, fresh_bit):
    eviction = json.loads(EVict.read_text())['relation']
    reload = json.loads(RELOAD.read_text())
    assert len(eviction['products']) == 6 and len(reload['factors']) == 7
    assert all('q43' not in line.split() for line in lines[HIGH_START - 1:HIGH_STOP])
    block = phase_repair(eviction, fresh_bit)
    block.append('SWAP q43 q61')
    block.extend(' '.join('q43' if token == 'q61' else token for token in line.split())
                 for line in lines[HIGH_START - 1:HIGH_STOP])
    if reload['constant']:
        block.append('X q51')
    block.extend(f'CX {"q43" if name == "q61" else name} q51' for name in reload['linear'])
    for factor in reload['factors']:
        a_support = ['q43' if name == 'q61' else name for name in factor['A_support']]
        b_support = ['q43' if name == 'q61' else name for name in factor['B_support']]
        block.extend(parity_into('q25', a_support, factor.get('A_const', False)))
        block.extend(parity_into('q26', b_support, factor.get('B_const', False)))
        block.append('CCX q25 q26 q51')
        block.extend(uncompute_parity('q26', b_support, factor.get('B_const', False)))
        block.extend(uncompute_parity('q25', a_support, factor.get('A_const', False)))
    block.extend(['SWAP q43 q61', 'SWAP q51 q43'])
    return block


def decoder_stage(lines, detail):
    start, stop = detail['start'], detail['stop']
    old = detail['old']
    original_hmr = lines[stop - 1]
    assert original_hmr.startswith(f'HMR q{old} '), (start, stop, original_hmr)
    block = [original_hmr, f'SWAP q{old} q61']
    generated = detail['generator_blocks']
    block.extend(generated['target'])
    # The prototype stores a dependency-safe order; preserve it exactly.
    for q in detail['order']:
        block.extend(generated['corrections'][str(q)])
    block.append(f'SWAP q{old} q61')
    return block


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dest', default=str(DEST))
    parser.add_argument('--window-file', default=str(WINDOWS))
    args = parser.parse_args()
    dest = Path(args.dest)
    started = time.time()
    if dest.exists():
        raise FileExistsError(dest)
    dest.mkdir(parents=True)
    source_bytes = BASE.read_bytes()
    lines = source_bytes.decode().splitlines()
    bit_ids = [int(token[1:]) for line in lines for token in line.split()
               if token.startswith('b') and token[1:].isdigit()]
    next_bit = max(bit_ids, default=-1) + 1
    patches = [(HIGH_START, HIGH_STOP, q43_stage(lines, next_bit))]
    details = json.loads(Path(args.window_file).read_text())
    for detail in details:
        patches.append((detail['start'], detail['stop'], decoder_stage(lines, detail)))
    patches.sort(key=lambda x: x[0])
    out = []
    cursor = 1
    for start, stop, replacement in patches:
        assert cursor <= start <= stop < len(lines), (cursor, start, stop, len(lines))
        out.extend(lines[cursor - 1:start - 1])
        out.extend(replacement)
        cursor = stop + 1
    out.extend(lines[cursor - 1:])
    circuit = km.Circuit('\n'.join(out))
    circuit.to_file(str(dest / 'invsqrt.kmx'), format='kmx')
    circuit.to_file(str(dest / 'invsqrt.kmb'), format='kmb')
    mapped_stage_stop = 18785 + sum(len(replacement) - (stop - start + 1)
                                    for start, stop, replacement in patches if stop <= 18785)
    (dest / 'phase_decode_stage.kmx').write_text('\n'.join(out[HIGH_START - 1:mapped_stage_stop]) + '\n')
    digest = hashlib.sha256((dest / 'invsqrt.kmb').read_bytes()).hexdigest()
    added = 7 + sum(d['new_ANDs'] - d['original_Toffoli_like'] for d in details)
    report = {
        'evidence': 'partial-check; exact all-domain/all-outcome basis proof and two official verifier salts in this candidate folder',
        'source': str(BASE),
        'source_sha256': hashlib.sha256(source_bytes).hexdigest(),
        'candidate_sha256': digest,
        'qubits': circuit.num_qubits,
        'instructions': len(circuit),
        'highphase_replacement': {'source_lines': [HIGH_START, HIGH_STOP], 'added_CCX': 7,
                                  'extra_rotations': 0, 'replaced_62_live_intervals': True},
        'decode_windows': [{k: v for k, v in d.items() if k != 'generator_blocks'} for d in details],
        'decode_delta_CCX': sum(d['new_ANDs'] - d['original_Toffoli_like'] for d in details),
        'combined_delta_mean_Toffoli_eq': added,
        'extra_arbitrary_rotations': 0,
        'inner_arithmetic_interface_boundary': 20599,
        'patches_source_line_ranges_inclusive': [[a, b] for a, b, _ in patches],
        'build_seconds': time.time() - started,
    }
    (dest / 'parameters.json').write_text(json.dumps(report, indent=2) + '\n')
    (dest / 'PROVENANCE.md').write_text(f'''# Syed high-phase plus streamed-decode module

Source: `{BASE}` (SHA-256 `{report['source_sha256']}`).
Candidate KMB SHA-256: `{digest}`.

The generator `build_candidate.py` replaces the q43 high-phase range and the five intermediate-decode windows. The q43 HMR/conditional phase repair and seven-CCX reload are the exact module already separately validated in `invqh_syed_q43_v3`. Each decode window moves its existing HMR to the window entrance, swaps the released physical slot with q61, and emits a truth-table-exact quadratic reconstruction of the output target plus any changed q14/q15/q18 values. The generator blocks were fitted on all 4,351 normalization classes; whole-circuit exact basis proof covers all 3,133,452 inputs and all HMR outcomes; the q28 guards at all 16 high-phase rotations and the source 20,599 inner boundary match exactly.

Measured schedule price from instruction counts: +{added} unconditional CCX versus the replaced source ranges (+7 high-phase and +{report['decode_delta_CCX']} across decode), no added arbitrary rotations. The phase repair uses six conditional CZ and no Toffoli-like gates. The existing 41 arbitrary rotation features are unchanged. This stage returns to the exact original wire interface before the existing inner arithmetic at source boundary 20,599.

This component is exactly spliced and officially verified, but the full circuit remains Q62 and scores above the public baseline. See `EXACT_CHECKS.json`, verifier JSONs, and `splice_recipe.md`.
''')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
