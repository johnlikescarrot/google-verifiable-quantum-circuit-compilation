# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Cross-check the ANF symbolic executor against the official km.Simulator on random circuits.

Each random circuit uses NQ qubits and NB pre-set bits (inputs), random gates from the full
instruction set used by our circuits (X CX CCX SWAP CSWAP Z CZ CCZ NEG Z_POW HMR BIT_INVERT
BIT_STORE0 PUSH/POP with nesting, `if` suffixes). Every HMR writes a fresh bit that is never
overwritten, so the simulator's measurement outcome can be read back and substituted for the
measurement variable. For all 2^(NQ+NB) inputs we compare final qubits, bits and phase.
"""
import random
import sys
from fractions import Fraction

import numpy as np
import kickmix as km

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from kmscan import parse_line, SymState  # noqa: E402

NQ, NB = 5, 2


def rand_circuit(rng, nops=40):
    lines = []
    depth = 0
    next_meas_bit = NB
    for _ in range(nops):
        k = rng.random()
        qs = rng.sample(range(NQ), 3)
        cb = rng.randrange(next_meas_bit)
        suffix = f' if b{cb}' if rng.random() < 0.25 else ''
        if k < 0.06 and depth < 2:
            lines.append(f'PUSH_CONDITION if b{cb}')
            depth += 1
            continue
        if k < 0.10 and depth > 0:
            lines.append('POP_CONDITION')
            depth -= 1
            continue
        g = rng.choice(['X', 'CX', 'CCX', 'SWAP', 'CSWAP', 'Z', 'CZ', 'CCZ', 'NEG', 'ZPOW',
                        'HMR', 'BIT_INVERT', 'BIT_STORE0'])
        if g == 'X':
            lines.append(f'X q{qs[0]}{suffix}')
        elif g in ('CX', 'SWAP', 'CZ'):
            lines.append(f'{g} q{qs[0]} q{qs[1]}{suffix}')
        elif g in ('CCX', 'CSWAP', 'CCZ'):
            lines.append(f'{g} q{qs[0]} q{qs[1]} q{qs[2]}{suffix}')
        elif g == 'Z':
            lines.append(f'Z q{qs[0]}{suffix}')
        elif g == 'NEG':
            lines.append(f'NEG{suffix}')
        elif g == 'ZPOW':
            e = rng.choice(['0.5', '1.5', '0.25', '0.125', '0.0625', '1.0'])
            lines.append(f'Z_POW q{qs[0]} {e}{suffix}')
        elif g == 'HMR':
            if next_meas_bit >= NB + 6:
                continue
            lines.append(f'HMR q{qs[0]} b{next_meas_bit}{suffix}')
            next_meas_bit += 1
        elif g in ('BIT_INVERT', 'BIT_STORE0'):
            # only on input bits b0..b{NB-1}? they would break readback of inputs -> use a
            # scratch bit b20
            lines.append(f'{g} b20{suffix}')
    while depth:
        lines.append('POP_CONDITION')
        depth -= 1
    return lines, next_meas_bit


def evalp(p, assign_mask):
    v = 0
    for m in p:
        if m & ~assign_mask & ~1 == 0:
            v ^= 1
    return v


def main(trials=300, seed=1):
    rng = random.Random(seed)
    nin = NQ + NB
    shots = 1 << nin
    bad = 0
    for t in range(trials):
        lines, nmb = rand_circuit(rng)
        text = '\n'.join(lines)
        circ = km.Circuit(text + '\nCX q0 q0\n' if False else text) if lines else None
        if circ is None:
            continue
        sim = km.Simulator(batch_size=shots, seed=rng.randrange(1 << 30))
        sim.clear_for_shot()
        qarr = km.array([km.q(i) for i in range(NQ)])
        barr = km.array([km.b(i) for i in range(NB)])
        allb = km.array([km.b(i) for i in range(nmb)] + [km.b(20)])
        inp = np.arange(shots, dtype=np.uint64)
        qbits = ((inp[None, :] >> np.arange(NQ, dtype=np.uint64)[:, None]) & 1) == 1
        bbits = ((inp[None, :] >> (NQ + np.arange(NB, dtype=np.uint64))[:, None]) & 1) == 1
        sim.write_across_shots(qarr, qbits)
        sim.write_across_shots(barr, bbits)
        sim.do(circ)
        outq = sim.read_across_shots(qarr)
        outb = sim.read_across_shots(allb)
        phases = [sim.read_shot_phase(i) for i in range(shots)]
        # symbolic
        st = SymState(nvars_start=1, lazy=True)
        for i in range(NQ):
            st.getq(i)
        for i in range(NB):
            st.getb(i)
        st.b[20] = frozenset()
        for i in range(NB, NB + 8):
            st.b[i] = frozenset()
        ops = [parse_line(l) for l in lines]
        for op in ops:
            st.step(op)
        hmr_bits = [op.bs[0] for op in ops if op.name == 'HMR']
        hmr_conds = []
        # variable ids: q0..q{NQ-1} -> 1..NQ ; b -> NQ+1.. ; m vars in order
        mvar_ids = [next(iter(m)).bit_length() - 1 for m in st.mvars]
        sign, zp = st.normalized_phase()
        for s in range(shots):
            mask = 0
            for i in range(NQ):
                if qbits[i, s]:
                    mask |= 1 << (1 + i)
            for i in range(NB):
                if bbits[i, s]:
                    mask |= 1 << (1 + NQ + i)
            # measurement vars: the simulator's result bit (only meaningful if executed;
            # when not executed the var does not influence anything because it is multiplied
            # by the condition)
            for k, vid in enumerate(mvar_ids):
                if outb[hmr_bits[k], s]:
                    mask |= 1 << vid
            ok = True
            for i in range(NQ):
                if evalp(st.q[i], mask) != int(outq[i, s]):
                    ok = False
            for j, bb in enumerate(list(range(nmb)) + [20]):
                if bb < NB:
                    continue
                pb = st.b.get(bb, frozenset())
                if evalp(pb, mask) != int(outb[j, s]):
                    ok = False
            ph = Fraction(evalp(sign, mask))
            for k, v in zp.items():
                if evalp(k, mask):
                    ph += v
            if (ph - Fraction(phases[s])) % 2 != 0:
                ok = False
            if not ok:
                bad += 1
                print('MISMATCH trial', t, 'shot', s)
                print(text)
                return 1
    print(f'semantics check: {trials} random circuits x {shots} inputs, mismatches {bad}')
    return 0


if __name__ == '__main__':
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 300))
