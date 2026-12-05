"""A pair's span run from arbitrary contents: whether CCX(a,b,.) at i and CCX(a',b',.) at j
compute one product as a function of the state at i alone, whatever that state is.

The span [i, j] is run in qc/bitsim from uniformly random contents of every wire and of every classical bit the
span reads before writing, and the two products are compared shot by shot. Equal on every shot: the span's own
instructions restore the product from any state (a local identity; a window proof can exist). Different: the pair
is equal only on states the circuit reaches (it rests on what the wires hold at i: an invariant of the circuit,
such as a word being another's inverse), which no local algebra of the span can show.

--prove makes that exact for the span's class: the span is executed on FORMS. A wire holds
an XOR of atoms, each with a coefficient that is a Boolean function of the span's classical bits, kept as a reduced
ordered decision diagram (so a condition is idempotent, k k = k, and a chain of conditioned swaps stays small).
Atoms: the wires as they stand at the first gate, the constant 1, and one atom per product, keyed by its operands'
forms (equal forms are equal functions; unequal forms prove nothing). A CX, X or SWAP under a condition k writes k
times what it would write; a CCX or CSWAP adds its product's atom (times k); HMR and R reset a wire, an HMR's
outcome a fresh classical variable (under a condition: reset and fresh where it holds, kept where it fails); a
classical bit read before the span writes it is a variable; BIT_STORE and
BIT_INVERT follow their algebra under conditions; phase-only instructions are skipped (the pair's rewrite changes
no phase but its own fix-up). The pair is PROVEN when the two controls at the second gate hold exactly the forms
of the two controls at the first: then the product is the same function of the state at the first gate for every
value of every classical bit. Any other instruction on a wire makes the span unsupported.

    python analysis/dqi/pair_window.py CIRCUIT.kmb --assign FILE [--nshots N]     pairs (i, j, a, b, ...) as the
                                                                             measure-out pass's assignment files
    python analysis/dqi/pair_window.py CIRCUIT.kmb --assign FILE --prove [--abstract] [--cap NODES] [--save FILE.jsonl] [--apply OUT.kmb]
                              (short spans first; a pair whose decision diagrams pass the cap is undecided; --save
                              appends each pair's result as it comes)
                              --apply: the proven pairs (i, j, a, b, t, w) rewritten by the measure-out pass's
                              apply (the product held on w), each only if w is exactly clean at i (its last touch
                              an HMR or R under no condition) and untouched over the span; the rest are left
    python analysis/dqi/pair_window.py CIRCUIT.kmb --assign FILE --wires      each pair's wire w: clean at i, untouched to j
    python analysis/dqi/pair_window.py --plant
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from qc import bitsim, ir  # noqa: E402


class BDD:
    """Reduced ordered decision diagrams over integer variables (smaller first): 0 and 1 the constants."""

    def __init__(self):
        self.nodes, self.uniq, self.memo = [None, None], {}, {}

    def var(self, v):
        return self.mk(v, 0, 1)

    def mk(self, v, lo, hi):
        if lo == hi:
            return lo
        n = self.uniq.get((v, lo, hi))
        if n is None:
            n = len(self.nodes)
            self.nodes.append((v, lo, hi))
            self.uniq[(v, lo, hi)] = n
        return n

    def ite(self, f, g, h):
        if f == 1:
            return g
        if f == 0:
            return h
        if g == h:
            return g
        if g == 1 and h == 0:
            return f
        r = self.memo.get((f, g, h))
        if r is None:
            N = self.nodes
            v = min(N[x][0] for x in (f, g, h) if x > 1)
            c0, c1 = [], []
            for x in (f, g, h):
                if x > 1 and N[x][0] == v:
                    c0.append(N[x][1])
                    c1.append(N[x][2])
                else:
                    c0.append(x)
                    c1.append(x)
            r = self.mk(v, self.ite(*c0), self.ite(*c1))
            self.memo[(f, g, h)] = r
        return r

    def xor(self, f, g):
        return self.ite(f, self.ite(g, 0, 1), g)

    def compact(self, roots) -> dict:
        """Keep only the nodes the given diagrams reach: {old id: new id}. The table and the memo start again."""
        old, memo = self.nodes, {0: 0, 1: 1}
        self.nodes, self.uniq, self.memo = [None, None], {}, {}
        for r in roots:
            todo = [r]
            while todo:
                x = todo[-1]
                if x in memo:
                    todo.pop()
                    continue
                v, lo, hi = old[x]
                if lo in memo and hi in memo:
                    memo[x] = self.mk(v, memo[lo], memo[hi])
                    todo.pop()
                else:
                    todo.extend(y for y in (lo, hi) if y not in memo)
        return memo

    def and_(self, f, g):
        return self.ite(f, g, 0)


ONE = -1                                                  # the constant's atom
PHASE = {'Z', 'CZ', 'CCZ', 'Z_POW', 'NEG', 'S', 'S_DAG', 'T', 'T_DAG', 'INFO_TAG', 'DEBUG_PRINT_EMPTY',
         'DEBUG_PRINT_C', 'DEBUG_PRINT_Q'}


def reach(ops, wires) -> list:
    """For each instruction of the span, whether it can change what `wires` hold at the span's end: one backward
    pass over the wires needed (a write into a needed wire needs its sources; a reset ends the need). An
    instruction outside this cone is skipped by the prover, which keeps its decision diagrams to the wires that
    matter (11-17: without it a 46,083-instruction span of dqi's scan passed 6 GB and was stopped)."""
    need, out = set(wires), [False] * len(ops)
    for x in range(len(ops) - 1, -1, -1):
        _, nm, qs, _, _ = ops[x]
        base = nm[:-3] if nm.endswith('_IF') else nm
        qs = [int(q) & 0x7FFFFFFF for q in qs]
        if base == 'X':
            out[x] = qs[0] in need
        elif base in ('CX', 'CCX'):
            if qs[-1] in need:
                need.update(qs[:-1])
                out[x] = True
        elif base == 'SWAP':
            if qs[0] in need or qs[1] in need:
                need.update(qs)
                out[x] = True
        elif base == 'CSWAP':
            if qs[1] in need or qs[2] in need:
                need.update(qs)
                out[x] = True
        elif base in ('HMR', 'R'):
            if qs[0] in need:
                need.discard(qs[0])
                out[x] = True
        elif qs and base not in PHASE:
            out[x] = any(q in need for q in qs)            # an instruction the prover does not know: it will say so
    return out


def prove(ops, nq: int, cap: int = 4_000_000, abstract: bool = False):
    """(proven, note, statistics) for the span `ops` (decoded instructions from the first gate to the second,
    both included), by the module's --prove rules. proven is None when the decision diagrams pass `cap` nodes
    (undecided at that size, not a refutation). abstract: every classical bit is a free variable, a new one each
    time the bit is written, instead of the function of the outcomes it is. Sound: each real run of the span gives
    those variables some values, so an identity that holds for all of their values holds for the real ones; it only
    proves less (a bit computed twice from the same outcomes is two variables). It keeps the diagrams to the
    conditions themselves, where the bits' own algebra made the long spans of dqi's scan pass the cap."""
    B = BDD()
    form, bit, stack, atoms = {}, {}, [], {}
    nvar = [0]

    def fresh():
        nvar[0] += 1
        return B.var(nvar[0])

    def get(q):
        f = form.get(q)
        if f is None:
            f = form[q] = {q: 1}
        return f

    ver, gc_at, live = {}, [1_000_000], [0]

    def rd(b):
        kb = (b, ver.get(b, 0)) if abstract else b
        if kb not in bit:
            bit[kb] = fresh()
        return bit[kb]

    def add(q, src, k):                                   # form[q] ^= k * src
        f = get(q)
        for at, co in src.items():
            v = B.xor(f.get(at, 0), B.and_(k, co) if k != 1 else co)
            if v:
                f[at] = v
            else:
                f.pop(at, None)

    def key(f):
        return tuple(sorted(f.items()))

    def product(x, y):
        if not x or not y:
            return None
        kk = tuple(sorted((key(x), key(y))))
        if kk not in atoms:
            atoms[kk] = nq + len(atoms)
        return atoms[kk]

    (_, n1, q1, _, _), (_, n2, q2, _, _) = ops[0], ops[-1]
    q1, q2 = ([int(x) & 0x7FFFFFFF for x in q] for q in (q1, q2))
    want = sorted((key({q1[0]: 1}), key({q1[1]: 1})))
    matters = reach(ops[:-1], q2[:2])
    for x, (ix, nm, qs, tb, cb) in enumerate(ops[:-1]):
        qs = [int(q) & 0x7FFFFFFF for q in qs]
        if abstract and tb is not None and not qs:           # a classical write: a new free variable from here on
            ver[int(tb)] = ver.get(int(tb), 0) + 1
            continue
        if qs and not matters[x]:
            if nm.startswith('HMR') and abstract:
                ver[int(tb)] = ver.get(int(tb), 0) + 1
            elif nm.startswith('HMR'):                       # its outcome is still a fresh classical variable
                kk = 1
                for y in stack + ([rd(int(cb))] if nm.endswith('_IF') else []):
                    kk = B.and_(kk, y)
                bit[int(tb)] = fresh() if kk == 1 else B.ite(kk, fresh(), rd(int(tb)))
            continue
        if len(B.nodes) > gc_at[0]:                          # dead diagrams dropped: only what the state holds stays
            keys = [kk for pair in atoms for kk in pair]
            roots = ({co for f in form.values() for co in f.values()} | set(bit.values()) | set(stack)
                     | {co for kk in keys for _, co in kk})
            m = B.compact(roots)
            for f in form.values():
                for at in f:
                    f[at] = m[f[at]]
            for b in bit:
                bit[b] = m[bit[b]]
            stack[:] = [m[y] for y in stack]
            renamed = {tuple(sorted(tuple((at, m[co]) for at, co in kk) for kk in pair)): v for pair, v in atoms.items()}
            atoms.clear()
            atoms.update(renamed)
            live[0] = max(live[0], len(B.nodes))
            gc_at[0] = max(2 * len(B.nodes), 1_000_000)
            if len(B.nodes) > cap:
                return None, f'undecided: {len(B.nodes):,} live decision nodes (cap {cap:,}) at instruction {ix}', {}
        if nm == 'PUSH_CONDITION':
            stack.append(rd(int(cb)))
            continue
        if nm == 'POP_CONDITION':
            stack.pop()
            continue
        base = nm[:-3] if nm.endswith('_IF') else nm
        k = 1
        for x in stack + ([rd(int(cb))] if nm.endswith('_IF') else []):
            k = B.and_(k, x)
        if base in PHASE or k == 0:
            continue
        if base == 'X':
            add(qs[0], {ONE: 1}, k)
        elif base == 'CX':
            add(qs[1], dict(get(qs[0])), k)
        elif base == 'SWAP':
            fa, fb = get(qs[0]), get(qs[1])
            na, nb = {}, {}
            for at in set(fa) | set(fb):
                ca, cb_ = fa.get(at, 0), fb.get(at, 0)
                x, y = B.ite(k, cb_, ca), B.ite(k, ca, cb_)
                if x:
                    na[at] = x
                if y:
                    nb[at] = y
            form[qs[0]], form[qs[1]] = na, nb
        elif base == 'CCX':
            at = product(get(qs[0]), get(qs[1]))
            if at is not None:
                add(qs[2], {at: 1}, k)
        elif base == 'CSWAP':
            d = dict(get(qs[1]))
            for at, co in get(qs[2]).items():
                v = B.xor(d.get(at, 0), co)
                if v:
                    d[at] = v
                else:
                    d.pop(at, None)
            at = product(get(qs[0]), d)
            if at is not None:
                add(qs[1], {at: 1}, k)
                add(qs[2], {at: 1}, k)
        elif base in ('HMR', 'R'):
            if k == 1:
                form[qs[0]] = {}
            else:                                            # under a condition: reset where it holds, kept elsewhere
                nk = B.ite(k, 0, 1)
                form[qs[0]] = {at: v for at, co in get(qs[0]).items() if (v := B.and_(co, nk))}
            if base == 'HMR' and abstract:
                ver[int(tb)] = ver.get(int(tb), 0) + 1
            elif base == 'HMR':
                bit[int(tb)] = fresh() if k == 1 else B.ite(k, fresh(), rd(int(tb)))
        elif base in ('BIT_STORE0', 'BIT_STORE1'):
            bit[int(tb)] = B.ite(k, 1 if base == 'BIT_STORE1' else 0, rd(int(tb)) if k != 1 else 0)
        elif base == 'BIT_INVERT':
            bit[int(tb)] = B.xor(rd(int(tb)), k)
        else:
            return False, f'unsupported: {nm} at {ix}', {}
    got = sorted((key(get(q2[0])), key(get(q2[1]))))
    stats = {'decision nodes': len(B.nodes) - 2, 'classical variables': nvar[0], 'product atoms': len(atoms),
             'largest form': max((len(f) for f in form.values()), default=0),
             'instructions in the cone': sum(matters), 'of': len(ops) - 1, 'most live nodes at a compaction': live[0]}
    if got == want:
        return True, 'the controls at the second gate hold the forms of the controls at the first', stats
    sizes = [len(get(q)) for q in q2]
    return False, f'the controls at the second gate hold other forms ({sizes[0]} and {sizes[1]} atoms)', stats


def plant() -> bool:
    """--prove on three spans with answers by hand: (1) a control swapped away under a bit, written, swapped back
    and unwritten once plainly and once under the bit (the measure-out pass's lin plant): proven; (2) a control
    swapped under k, then XORed from the other swapped wire under k, then both undone in the order that needs
    k k = k: proven here, where a field product would not see it; (3) the first with its last write under another
    bit: not proven. Each is also run by value from random contents: (1) and (2) equal, (3) different."""
    def span(mid):
        return [('CCX', (2, 1, 3), ())] + mid + [('CCX', (2, 1, 3), ())]

    P, Q = ('PUSH_CONDITION', (), (0,)), ('POP_CONDITION', (), ())
    P1 = ('PUSH_CONDITION', (), (1,))
    lin = [P, ('SWAP', (2, 0), ()), Q, ('CX', (4, 2), ()), P, ('SWAP', (2, 0), ()), Q, ('CX', (4, 2), ()),
           P, ('CX', (4, 2), ()), Q]
    idem = [P, ('SWAP', (2, 0), ()), Q, P, ('CX', (0, 2), ()), Q, P, ('CX', (2, 0), ()), Q, P, ('CX', (0, 2), ()), Q,
            P, ('SWAP', (2, 0), ()), Q, P, ('SWAP', (2, 0), ()), Q, P, ('CX', (0, 2), ()), Q, P, ('CX', (2, 0), ()), Q,
            P, ('CX', (0, 2), ()), Q, P, ('SWAP', (2, 0), ()), Q]
    other = lin[:-3] + [P1, ('CX', (4, 2), ()), Q]
    # a measurement under a condition, in the cone: wire 0 measured under the bit BEFORE it is swapped in (the control
    # is restored whatever wire 0 holds: proven), and AFTER the control was swapped onto it (the control's value is
    # measured away where the bit holds: not proven, different by value)
    M = [P, ('HMR', (0,), (2,)), Q]
    S2 = [P, ('SWAP', (2, 0), ()), Q]
    before = M + lin
    mine = S2 + [P, ('HMR', (2,), (2,)), Q] + S2          # the control's own wire measured while the control is away
    lost = S2 + M + S2                                    # the wire that holds the control measured: lost where the bit holds
    ok = True
    for name, mid, want in (('linear', lin, True), ('idempotent', idem, True), ('another bit', other, False),
                            ('measured under the bit, before', before, True),
                            ('its own wire measured while it is away', mine, True),
                            ('measured away under the bit', lost, False)):
        c = ir.Circuit.from_ops(span(mid))
        ops = c.decode(0, c.num_ops)
        proven, note, _ = prove(ops, c.num_qubits)
        pa, _, _ = prove(ops, c.num_qubits, abstract=True)
        ok &= pa == want                                     # the abstraction agrees on every planted span
        ns, g = 512, np.random.default_rng(2)
        rnd = lambda: g.integers(0, 2, ns).astype(bool)  # noqa: E731
        st = {'q': [bitsim.pack(rnd()) for _ in range(c.num_qubits)], 'b': {0: bitsim.pack(rnd()), 1: bitsim.pack(rnd())},
              'stack': [], 'nshots': ns}
        p0 = (st['q'][2] & st['q'][1]).copy()
        st = bitsim.run(c, {}, ns, start=0, stop=c.num_ops - 1, state=st)
        same = not bitsim.unpack(p0 ^ (st['q'][2] & st['q'][1]), ns).any()
        ok &= proven == want and same == want
        print(f'  plant {name}: proven {proven} (want {want}), equal by value {same} (want {want}); {note}')
    print(f'pair_window plant: {"PASS" if ok else "FAIL"}')
    return ok


_STREAMS = {}


def _stream(c):
    """Once a circuit: its types, the condition depth after each instruction, and the instruction index of every
    3-, 2- and 1-qubit operand slot (kept as int32: a wire check then allocates little)."""
    got = _STREAMS.get(id(c))
    if got is None:
        t = np.asarray(c.types)
        depth = np.cumsum((t == 0x81).astype(np.int8) - (t == 0x01).astype(np.int8), dtype=np.int32)
        idx = {n: np.flatnonzero(lut[t]).astype(np.int32) for n, lut in ((3, ir.L3Q), (2, ir.L2Q), (1, ir.L1Q))}
        got = _STREAMS[id(c)] = (t, depth, idx)
    return got


def wire_free(c, w: int, i: int, j: int):
    """(clean at i, touches in [i, j]): the wire holds 0 whenever the instruction at i runs, and nothing names it
    from i to j. Clean, exactly: the wire's last instruction before i is an HMR or R that runs whenever i runs (it
    stands under no condition, or inside the same condition blocks as i); or that HMR or R stands directly in
    another block (not deeper inside it) and the wire is clean where that block begins, so it is 0 whether the
    block ran or not. Anything else reads as not clean."""
    t, depth, idx = _stream(c)
    pos = []
    for n, names in ((3, ('qqq0', 'qqq1', 'qqq2')), (2, ('qq0', 'qq1')), (1, ('q0',))):
        for nm in names:
            arr = np.asarray(getattr(c, nm))
            for lo in range(0, len(arr), 1 << 22):         # in pieces: a whole-array mask of a dqi file is 100s of MB
                k = np.flatnonzero((arr[lo:lo + (1 << 22)] & 0x7FFFFFFF) == w)
                if len(k):
                    pos.append(idx[n][lo + k])
    pos = np.unique(np.concatenate(pos)) if pos else np.zeros(0, np.int32)
    touched = int(((pos >= i) & (pos <= j)).sum())

    def opens(x):                                           # the starts of the blocks open before instruction x
        d = int(depth[x - 1]) if x else 0
        out = []
        for lev in range(1, d + 1):
            hi, start = x, 0
            while hi > 0:                                   # the last instruction before x that left depth below lev
                lo = max(0, hi - (1 << 20))
                below = np.flatnonzero(depth[lo:hi] <= lev - 1)
                if len(below):
                    start = lo + int(below[-1]) + 1
                    break
                hi = lo
            out.append(start)
        return out

    def clean_at(x, hops=0):
        k = np.searchsorted(pos, x)
        if k == 0:
            registers = {int(q) & 0x7FFFFFFF for _, ids in c.registers for q in ids if int(q) >> 31}
            return w not in registers
        last = int(pos[k - 1])
        if ir.name(int(t[last])) not in ('HMR', 'R') or hops > 8:
            return False
        bp, bx = opens(last), opens(x)
        if bp == bx[:len(bp)]:
            return True                                     # it runs whenever x runs
        lev = next(n for n in range(len(bp)) if n >= len(bx) or bp[n] != bx[n])
        if len(bp) != lev + 1:
            return False                                    # deeper inside the other block: not read
        return clean_at(bp[lev], hops + 1)

    return clean_at(i), touched


def wires_plant() -> bool:
    """wire_free's clean rule on five small circuits, answers by hand (wire 5; the gate is the last instruction)."""
    P, Q, G = ('PUSH_CONDITION', (), (0,)), ('POP_CONDITION', (), ()), ('CCX', (0, 1, 2), ())
    M, X = ('HMR', (5,), (1,)), ('X', (5,), ())
    cases = (('measured under no condition', [X, M, G], True),
             ('written and measured inside another block, clean before it', [M, P, X, M, Q, G], True),
             ('measured only inside another block, dirty before it', [X, P, M, Q, G], False),
             ("measured inside the gate's own block", [X, P, M, G], True),
             ('last written, not measured', [M, X, G], False))
    ok = True
    for name, ops, want in cases:
        c = ir.Circuit.from_ops(ops)
        clean, _ = wire_free(c, 5, c.num_ops - 1, c.num_ops - 1)
        ok &= clean == want
        print(f'  wires plant {name}: clean {clean} (want {want})')
    return ok


def main():
    a = sys.argv[1:]
    if '--plant' in a:
        sys.exit(0 if plant() and wires_plant() else 1)
    c = ir.Circuit.read(a[0])
    pairs = [tuple(x) for x in json.loads(Path(a[a.index('--assign') + 1]).read_text())]
    ns = int(a[a.index('--nshots') + 1]) if '--nshots' in a else 4096
    if '--wires' in a:                                       # the other half of a pair's exactness: its wire
        good = 0
        for i, j, *rest in pairs:
            clean, touched = wire_free(c, rest[3], i, j)
            good += clean and not touched
            if not (clean and not touched):
                print(f'  {i}..{j}: wire {rest[3]} clean at the first gate {clean}, touched in the span {touched}')
        print(f'RESULT pair_window --wires: {good} of {len(pairs)} pairs have their wire clean at the first gate (it holds 0 '
              f'whenever that gate runs, by the rule of wire_free) and untouched over the span')
        sys.exit(0)
    if '--prove' in a:
        done, take, undecided = 0, [], 0
        pairs = sorted(pairs, key=lambda x: x[1] - x[0])       # short spans first
        save = a[a.index('--save') + 1] if '--save' in a else None
        cap = int(a[a.index('--cap') + 1]) if '--cap' in a else 4_000_000
        _, depth, _ = _stream(c)                              # the condition depth after each instruction
        for i, j, *rest in pairs:
            d0 = int(depth[i - 1]) if i else 0
            if int(depth[j - 1]) != d0 or int(depth[i - 1:j].min()) < d0:
                print(f'  {i}..{j}: not proven: the two gates stand in different condition blocks', flush=True)
                continue
            proven, note, stats = prove(c.decode(i, j + 1), c.num_qubits, cap, '--abstract' in a)
            note += f' (both gates inside one condition block, {d0} deep)' if d0 else ''
            done += proven is True
            undecided += proven is None
            if save:                                           # written as it comes: a stopped run keeps its pairs
                with open(save, 'a', encoding='utf-8') as f:
                    f.write(json.dumps({'i': i, 'j': j, 'proven': proven, 'note': note, 'stats': stats}) + '\n')
            line = f'  {i}..{j}: {"PROVEN" if proven else "undecided" if proven is None else "not proven"}: {note}; {stats}'
            if proven and '--apply' in a:
                (_, _, q1, _, _), (_, _, q2, _, _) = c.decode(i, i + 1)[0], c.decode(j, j + 1)[0]
                q1, q2 = ([int(x) & 0x7FFFFFFF for x in q] for q in (q1, q2))
                w = rest[3]
                clean, touched = wire_free(c, w, i, j)
                line += f'; wire {w} clean at the first gate {clean}, touched in the span {touched}'
                if clean and not touched:
                    take.append((i, j, q1[0], q1[1], q1[2], w, q2[0], q2[1], q2[2]))
            print(line, flush=True)
        if '--apply' in a:
            from qc.passes import measure_out as MO
            out = a[a.index('--apply') + 1]
            new = MO.apply(c, take, allow_open=True)
            new.write(out)
            print(f'  applied {len(take)} proven pairs: {c.toffoli_like():,} -> {new.toffoli_like():,} static Toffoli-likes, '
                  f'{new.num_qubits} qubits; sha256 {new.sha256()[:8]} -> {out}')
        print(f'RESULT pair_window --prove: {done} of {len(pairs)} pairs proven exactly over their spans, {undecided} undecided '
              f'at the cap of {cap:,} nodes'
              + (f'; {len(take)} applied' if '--apply' in a else ''))
        sys.exit(0)
    g = np.random.default_rng(1)
    nw = bitsim.words(ns)
    local = 0
    for i, j, *rest in pairs:
        ops = c.decode(i, j + 1)
        (_, n1, q1, _, _), (_, n2, q2, _, _) = ops[0], ops[-1]
        q1, q2 = ([int(x) & 0x7FFFFFFF for x in q] for q in (q1, q2))
        assert n1 == 'CCX' and n2 == 'CCX', (i, j, n1, n2)
        bits = {int(x) for _, _, _, tb, cb in ops for x in (tb, cb) if x is not None}
        rnd = lambda: g.integers(0, 1 << 63, nw, dtype=np.uint64) ^ (g.integers(0, 2, nw, dtype=np.uint64) << np.uint64(63))  # noqa: E731
        state = {'q': [rnd() for _ in range(c.num_qubits)], 'b': {b: rnd() for b in bits}, 'stack': [], 'nshots': ns}
        p0 = (state['q'][q1[0]] & state['q'][q1[1]]).copy()
        state = bitsim.run(c, {}, ns, start=i, stop=j, state=state)
        p1 = state['q'][q2[0]] & state['q'][q2[1]]
        diff = int(bitsim.unpack(p0 ^ p1, ns).sum())
        local += diff == 0
        print(f'  {i}..{j} CCX({q1[0]}, {q1[1]}, .) / CCX({q2[0]}, {q2[1]}, .): the product differs on {diff} of {ns} '
              f'shots from arbitrary contents')
    print(f'RESULT pair_window: {local} of {len(pairs)} pairs hold one product from any state at their first gate')


if __name__ == '__main__':
    main()
