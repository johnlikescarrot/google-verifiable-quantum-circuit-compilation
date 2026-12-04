# Copyright 2026 Syed Asad Ali. SPDX-License-Identifier: Apache-2.0
# Credits: Opus and Astra.
"""Agent loader2: for each loader output X (A0..A12, Hlow0..2), how few products express X as an affine function of
the fixed chart bits plus the OTHER outputs, plus k products of affine forms of them (exact C++ search ps4g)?
A cheap X can be the LAST output of a loader (like the 1-AND A12 finish) instead of a 4-5 product synthesized step.
Usage: last_formula.py MODE(second_framed|first_raw) SECONDS KMAX
"""
import subprocess
import sys
from pathlib import Path

LS = Path('/Users/asad.ali/codex quantum/fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion/runtime/agents/loader/ls')
sys.path.insert(0, str(LS))
from bank_frontier import checked_model, raw_functions, cb  # noqa: E402

HERE = Path(__file__).resolve().parent


def search(book, targets, k, seconds, seed=1):
    text = f'{len(book)} {len(targets)} {k} {10**15} {seed} {seconds}\n'
    text += '\n'.join(hex(v) for v in book) + '\n' + '\n'.join(hex(v) for v in targets) + '\n65536\n0\n'
    out = subprocess.run([str(HERE / 'ps4g128.bin')], input=text, text=True, capture_output=True, timeout=seconds + 10).stdout.split()
    return out[0] if out else 'EMPTY', out[1] if len(out) > 1 else ''


def main():
    mode, seconds, kmax = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
    model = checked_model()
    original = raw_functions(False)
    physical = list(original)
    if mode == 'second_framed':
        physical[3] = original[3] ^ original[2] ^ (original[1] & (original[2] ^ original[5]))
        fixed = [physical[i] for i in (3, 5, 6)]
    else:
        fixed = [physical[i] for i in range(7)]
    outputs = cb.word_functions(model['A'], 13) + cb.word_functions(model['stored_slope'], 3)
    names = [f'A{i}' for i in range(13)] + [f'H{i}' for i in range(3)]
    for x in range(16):
        book = fixed + [outputs[j] for j in range(16) if j != x]
        res = []
        for k in range(1, kmax + 1):
            status, trials = search(book, [outputs[x]], k, seconds, seed=x * 10 + k)
            res.append((k, status, trials))
            if status == 'FOUND':
                break
        print(names[x], res, flush=True)


if __name__ == '__main__':
    main()
