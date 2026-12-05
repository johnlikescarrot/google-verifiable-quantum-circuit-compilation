"""Build our research team's full-XOR chemistry submission from its frozen plans: the 15 angle circuits, written as
OUTPUT/angle_k_K.kmb, and the factorization file, copied to OUTPUT/submission.npz.

SPDX-License-Identifier: Apache-2.0
Usage: python -B build.py OUTPUT, with Kickmix importable. The official verifier's dfthcsos package is taken from
beside Kickmix, for its register layout, state check and submission digest. data/submission.npz holds the
factorization (R = 8, B = 143, C = 60) and its angle words; data/BUILD.json holds each circuit's plan and schedule, as
the team froze them on 28 October 2026. Circuit k XORs into the five word registers, whatever they hold, the XOR of
the row's batches k and k - 1 of five words. Each circuit must come out with the SHA-256 the team recorded and must do
that XOR on random words, and the circuits must load exactly the submitted words.
"""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sys
import time

import kickmix as km
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(Path(km.__file__).resolve().parents[1] / 'verifiers'), str(HERE / 'playbook/exp')]
from staged_b154 import planio  # noqa: E402
from staged_b154.validation_helpers import assert_independent  # noqa: E402
from dfthcsos.scoreinfra.circuits import (_check_state, recover_words_from_circuits, register_layout,  # noqa: E402
                                          submission_sha256)

_spec = importlib.util.spec_from_file_location('full_xor_emitter', HERE / 'exp/full_xor/emitter.py')
emitter = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(emitter)

DIGEST = '07dfbd32f1019ea6e12d60c2b5aa0410ba1591538214667cd9974fd92b813724'
SHOTS = 64  # random target words per address in the XOR check


def xor_check(c, delta, seed):
    """Run c on every address, SHOTS times, each shot with its own random words z in the five word registers: the
    words must become z XOR delta[a], with the selection unchanged, the workspace clean and no phase flipped. A second
    run must give back z."""
    n = len(delta)
    layout = register_layout([c])
    address = np.tile(np.arange(n, dtype=np.int64), SHOTS)
    abits = ((address[None, :] >> np.arange(len(layout.selection))[:, None]) & 1).astype(bool)
    z = np.random.default_rng(seed).integers(0, 256, size=(n * SHOTS, 5), dtype=np.int64)
    sim = km.Simulator(batch_size=n * SHOTS, debug_print=False, seed=seed)
    sim.use_same_registers_as(c)
    sim.write_across_shots(layout.selection, abits)
    for j, w in enumerate(layout.words):
        sim.write_across_shots(w, ((z[:, j][None, :] >> np.arange(8)[:, None]) & 1).astype(bool))
    for label, want in (('forward', z ^ np.tile(delta, (SHOTS, 1))), ('back', z)):
        sim.do(c)
        _check_state(sim, c, layout, abits, label)
        got = np.stack([(np.int64(1) << np.arange(8)) @ sim.read_across_shots(w).astype(np.int64)
                        for w in layout.words], axis=1)
        assert np.array_equal(got, want), f'{label}: the words are not z XOR delta'


def main(out):
    start = time.time()
    out.mkdir(parents=True, exist_ok=True)
    frozen = json.loads((HERE / 'data/BUILD.json').read_text())
    shutil.copyfile(HERE / 'data/submission.npz', out / 'submission.npz')
    z = dict(np.load(out / 'submission.npz', allow_pickle=False))
    words, brot = np.asarray(z['angle_words'], np.int64), int(z['brot'])
    assert brot == 8 and words.shape[1] == 75
    batches = words.reshape(len(words), 15, 5)
    deltas = batches.copy()
    deltas[:, 1:] ^= batches[:, :-1]
    circuits, rows = [], []
    for k, r in enumerate(frozen['batches']):
        assert r['batch'] == k and hashlib.sha256(deltas[:, k].tobytes()).hexdigest() == r['delta_sha256']
        plan = planio.plan_from_dict(r['plan'])
        assert_independent(plan, deltas[:, k])
        c, m = emitter.build_staged(plan, r['schedule'])
        stream = io.BytesIO()
        c.to_file(stream, format='kmb')
        blob = stream.getvalue()
        assert hashlib.sha256(blob).hexdigest() == r['circuit_sha256'], f'angle_k_{k}: not the frozen circuit'
        assert m == r['metadata'] and m['Q'] <= 128
        xor_check(c, deltas[:, k], seed=20261028 + k)
        (out / f'angle_k_{k}.kmb').write_bytes(blob)
        circuits.append(c)
        rows.append(dict(batch=k, T=m['T'], Q=m['Q'], sha256=r['circuit_sha256']))
    recovered, _, _ = recover_words_from_circuits(circuits, num_vectors=len(words), num_angles=75,
                                                  shots_per_address=1, seed=1901728)
    assert np.array_equal(recovered, words), 'the circuits must load exactly the submitted angle words'
    digest = submission_sha256(circuits, z, z['tree_edges'])
    assert digest == DIGEST, f'submission digest {digest}, not the one the verifier passed'
    total = sum(r['T'] for r in rows)
    record = dict(submission_sha256=digest, circuits=rows, T_both_passes=2 * total, Q_max=max(r['Q'] for r in rows),
                  xor_check=f'{SHOTS} random target words per address, forward and back, on every circuit',
                  seconds=round(time.time() - start, 1),
                  summary=f'{len(rows)} angle circuits, {total:,} Toffolis per pass, at most {max(r["Q"] for r in rows)}'
                          f' qubits, each an XOR on random words; submission digest {digest[:12]}..., the one the'
                          f' verifier passed')
    out.with_suffix('.build.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record), flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
