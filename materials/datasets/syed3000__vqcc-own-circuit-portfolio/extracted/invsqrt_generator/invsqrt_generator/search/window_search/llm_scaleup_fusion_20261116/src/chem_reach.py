# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Reachable-state scan of the chemistry ANGLE_k loaders.

The official check runs loader k forward with the word registers holding batch k-1 (zero for
k = 0) and in reverse with them holding batch k, for every address a in [0, num_vectors).
So loader k has exactly 2 * num_vectors reachable entry states. Its only classically
conditioned operations are phase gates (checked below), so every wire value is a function of
the entry state alone and enumeration of the entry states is exhaustive.

Per Toffoli we test, on all reachable states: product always 0 (inert); product equal to an
XOR of wires present at that point (replace by CX); one control constant; target equal to the
product before the gate (measurement uncompute).
"""
from __future__ import annotations

import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_kmx, META  # noqa: E402
from bitsim import BitSim  # noqa: E402

PHASE_ONLY = {'CZ', 'Z', 'NEG', 'CCZ', 'Z_POW'}


def entry_states(words, k, nsel, word_qubits):
    """words: (num_vectors, J) int array of batch k; prev: batch k-1 or zeros."""
    raise NotImplementedError


def packed_to_int(row, n):
    return int.from_bytes(row.tobytes(), 'little') & ((1 << n) - 1)


def run_loader(ops, nq, nb, sel_q, word_q, addr, words_in):
    n = len(addr)
    sim = BitSim(n, nq, nb, seed=0)
    sim.write_int_register(sel_q, addr.astype(np.uint64))
    for j, wq in enumerate(word_q):
        sim.write_int_register(wq, words_in[:, j].astype(np.uint64))
    return sim


def layout(path_kmx):
    ops = parse_kmx(path_kmx)
    regs = {}
    names = {}
    for op in ops:
        if op.name == 'APPEND_TO_REGISTER':
            regs.setdefault(op.regs[0], []).append(op.qs[0])
        if op.name == 'REGISTER' and op.text:
            names[op.regs[0]] = op.text.strip('"')
    by = {names[r]: regs.get(r, []) for r in names}
    sel = by['selection']
    words = [by['word_%d' % j] for j in range(len(by) - 1)]
    nq = 1 + max(q for op in ops for q in op.qs)
    nb = 1 + max([b for op in ops for b in op.bs] + [op.cond for op in ops if op.cond is not None])
    return ops, nq, nb, sel, words


def scan_loader(k, kmx_dir, angle_words, J=5):
    ops, nq, nb, sel, words = layout(f'{kmx_dir}/angle_k_{k}.kmx')
    nv = angle_words.shape[0]
    # conditioned ops must be phase-only
    depth = 0
    for op in ops:
        if op.name == 'PUSH_CONDITION':
            depth += 1
        elif op.name == 'POP_CONDITION':
            depth -= 1
        elif (depth > 0 or op.cond is not None) and op.name not in PHASE_ONLY and op.name not in META:
            raise AssertionError('state-changing conditioned op: ' + op.line)
    cur = angle_words[:, J * k: J * k + J]
    prev = angle_words[:, J * (k - 1): J * k] if k > 0 else np.zeros_like(cur)
    addr = np.concatenate([np.arange(nv), np.arange(nv)])
    win = np.concatenate([prev, cur])
    n = len(addr)
    sim = run_loader(ops, nq, nb, sel, words, addr, win)
    hits = []
    full = (1 << n) - 1
    for i, op in enumerate(ops):
        if op.name == 'CCX':
            a, b, t = op.qs
            vals = [packed_to_int(sim.q[q], n) for q in range(nq)]
            A, B, T = vals[a], vals[b], vals[t]
            P = A & B
            inv = []
            if P == 0:
                inv.append('product always 0')
            if A == full or B == full:
                inv.append('a control always 1')
            if A == B:
                inv.append('controls equal')
            if T == P:
                inv.append('target equals product before (uncompute)')
            # linear: P in span of wire values (excluding t) and the all-ones vector
            basis = {}
            names = {}
            for q in range(nq):
                if q == t:
                    continue
                v = vals[q]
                c = 1 << q
                while v:
                    p = v.bit_length() - 1
                    if p in basis:
                        v ^= basis[p][0]
                        c ^= basis[p][1]
                    else:
                        basis[p] = (v, c)
                        break
            v = full
            c = 1 << nq
            while v:
                p = v.bit_length() - 1
                if p in basis:
                    v ^= basis[p][0]
                    c ^= basis[p][1]
                else:
                    basis[p] = (v, c)
                    break
            v = P
            c = 0
            while v:
                p = v.bit_length() - 1
                if p not in basis:
                    break
                v ^= basis[p][0]
                c ^= basis[p][1]
            if v == 0:
                combo = ['q%d' % q for q in range(nq + 1) if c >> q & 1]
                combo = [x if x != 'q%d' % nq else 'ONE' for x in combo]
                inv.append('product = XOR of ' + ' '.join(combo))
            if inv:
                hits.append({'line': i + 1, 'op': op.line, 'invariants': inv})
        sim.step(op)
    out_words = np.stack([np.array([sum(int(b) << j for j, b in enumerate(bits)) for bits in
                                    np.stack([sim.read_bits(sim.q[q]) for q in wq]).T])
                          for wq in words], axis=1)
    expect = np.concatenate([cur, prev])
    ok = bool(np.array_equal(out_words, expect))
    work = [q for q in range(nq) if q not in set(sel) | {x for w in words for x in w}]
    clean = all(not np.any(sim.q[q] & sim.valid) for q in work)
    sign_ok = not np.any(sim.sign & sim.valid)
    return {'k': k, 'states': n, 'words_ok_fwd_and_rev': ok, 'workspace_clean': clean,
            'sign_clean_this_seed': sign_ok, 'ccx': sum(op.name == 'CCX' for op in ops), 'hits': hits}


if __name__ == '__main__':
    kmx_dir = sys.argv[1]
    npz = np.load(sys.argv[2])
    aw = npz['angle_words']
    res = []
    for k in range(int(sys.argv[3]), int(sys.argv[4])):
        r = scan_loader(k, kmx_dir, aw)
        print(json.dumps({x: r[x] for x in r if x != 'hits'}), 'hits', len(r['hits']))
        for h in r['hits']:
            print('   ', json.dumps(h))
        res.append(r)
    if len(sys.argv) > 5:
        json.dump(res, open(sys.argv[5], 'w'), indent=1)
