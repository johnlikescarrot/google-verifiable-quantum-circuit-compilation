# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Paired DQI verification (own driver around the Rust kickmix-engine verifier API, which the
coordinator allows as the fast verifier). An explicit seed fixes the drawn inputs and the
simulator seeds, so two circuits on the same seed see the same shots. Per draw: status,
value/phase error counts, mean Toffolis, score and the failing (batch, shots) list.
Usage: dqi_paired.py OUT.jsonl KMB DRAW... ; DRAW = seed:N | default (the file's own seed)."""
import json
import sys
import time

sys.path.insert(0, '/Users/asad.ali/Quantum-Kaggle/tools/kickmix_engine/site')
from kickmix_engine import dqi  # noqa: E402
from kickmix_engine.cache import ProgramCache  # noqa: E402


def main(out_path, kmb, draws):
    task = dqi.DQITask(kmb, cache=ProgramCache(enabled=True))
    with open(out_path, 'a') as out:
        for draw in draws:
            t0 = time.time()
            if draw == 'default':
                res = task.verify(threads=2)
            else:
                res = task.verify(seed=int(draw.split(':')[1]), threads=2)
            fails = [(r['index'], r['val_shots'], r['phase_shots']) for r in task.per_batch
                     if r['val'] or r['phase']]
            row = {'circuit': kmb.split('/')[-1], 'circuit_sha256': res['circuit_sha256'], 'draw': draw,
                   'status': res.get('status'), 'value_errors': res['value_errors'],
                   'phase_errors': res['phase_errors'], 'mean_T': res['toffoli_count'],
                   'max_T': res.get('max_toffoli_count'), 'num_qubits': res.get('num_qubits'),
                   'score': res['score'], 'fails': fails, 'seconds': round(time.time() - t0, 1)}
            out.write(json.dumps(row) + '\n')
            out.flush()
            print(json.dumps({k: row[k] for k in ('circuit', 'draw', 'status', 'value_errors', 'phase_errors',
                                                  'mean_T', 'score', 'fails', 'seconds')}), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
