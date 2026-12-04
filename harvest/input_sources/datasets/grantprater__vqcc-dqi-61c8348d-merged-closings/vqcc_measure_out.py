"""Measure-out (qc/passes; the finder moved here from analysis/passes/same_target.py, which calls it). From the field read 11-14 evening (manwithacat's HW-26 on the 46-qubit invsqrt): CCX(a,b,t) ... CCX(a,b,t)
with t read or acted on between, so the pair does not cancel. With a wire w clean at the first and untouched to the
second, CCX(a,b,w) CX(w,t) ... CX(w,t) HMR(w) CZ(a,b) if m is exact and one Toffoli fewer: w holds ab over the span
because a and b do. Counted per pair: a free wire over the span (clean: its last touch an unconditioned R or HMR, or
never touched and not a register qubit), the pairs served jointly by one greedy assignment of wires (a wire serves
disjoint spans, being reset at each end), and beside them the misses (a control written between, no free wire,
another condition context, t untouched between: the same-target census's plain cancel).


    python -m qc.passes.measure_out plant
    python -m qc.passes.measure_out IN.kmb OUT.kmb [--retain] [--symclean] [--extra K]    find, assign, rewrite, write OUT
    python -m qc.passes.measure_out count IN.kmb [--retain] [--symclean] [--extra K,K,...]   the pairs each number of wires
                                     serves (--symclean: a wire whose symbol is 0 is clean, whatever touched it last;
                                     --condsym: a write under a classical condition is that condition times the write;
                                     --lin, with --condsym: that product linear in the wire, a field element's)
    python -m qc.passes.measure_out free IN.kmb [OUT.kmb]   the unconditioned CCX gates that need no Toffoli and
                                     no wire (the target holds the product, or another wire does, or the gate
                                     leaves the target a copy of another wire), counted and rewritten
    python -m qc.passes.measure_out products IN.kmb --assign FILE [--nshots N] [--random]   pairs given from
                                     outside read by value in qc/bitsim (legal shots, or uniform contents)
    python -m qc.passes.measure_out bisect IN.kmb --task dqi --assign FILE [--out OUT.kmb]   the pairs whose
                                     rewrite fails the verifier's own shots (qc/dqi_contract.kick_errors), kept out
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

if __name__ == "__main__":                       # run as a script (the launcher): the repo root on the path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from qc import ir  # noqa: E402

NAME, KIND, PRESERVES = "measure_out", "schedule", "exact"
DIAGONAL = {"Z", "CZ", "CCZ", "Z_POW", "NEG"}           # change no basis value: a control may sit under them
READS = {"CX": (0,), "CCX": (0, 1), "CSWAP": (0,), "M": (0,)}  # qubit roles read only; every other role is written
XTYPE = {"X": 0, "CX": 1, "CCX": 2}                     # X on the qubit in this role: commutes with a CCX targeting it


MASK64 = (1 << 64) - 1


def _mix(x: int) -> int:
    """splitmix64's finalizer: a fixed random-like map on 64-bit words."""
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9 & MASK64
    x = (x ^ (x >> 27)) * 0x94D049BB133111EB & MASK64
    return x ^ (x >> 31)


SILENT = DIAGONAL | {"INFO_TAG", "DEBUG_PRINT_EMPTY", "DEBUG_PRINT_C", "DEBUG_PRINT_Q", "BIT_STORE0", "BIT_STORE1",
                    "BIT_INVERT"}


def _mixw(x: int, y: int, bits: int) -> int:
    """The symbol of a product of two symbols: 64 bits by splitmix (find's), wider by blake2b."""
    if bits == 64:
        return _mix(_mix(x) ^ y)
    import hashlib
    n = bits // 8
    return int.from_bytes(hashlib.blake2b(x.to_bytes(n, "little") + y.to_bytes(n, "little"), digest_size=n).digest(),
                          "little")


_POLY = {64: (1 << 64) | 0x1B, 128: (1 << 128) | 0x87}       # x^64 + x^4 + x^3 + x + 1; x^128 + x^7 + x^2 + x + 1


def gfmul(a: int, b: int, bits: int = 64) -> int:
    """The product of two symbols as elements of GF(2^bits) (11-17). A classical condition k acts on a wire's
    symbol x by this product: it is linear in x (k (x + y) = k x + k y) and in k, commutative and associative,
    which the hashed product is not, so a write under a condition, linear writes on what it moved, and the write
    back cancel exactly (dqi's scan: swaps under classical bits around unconditioned CX). Sound: the symbols then
    evaluate a module over the polynomials in the condition bits, of which the Boolean functions are an image
    (k k = k is not used, so some equal functions keep unequal symbols; equal symbols are equal functions up to a
    collision). The constant 1 must be the symbol 1 for a condition that always holds to act as the identity."""
    poly, top = _POLY[bits], 1 << bits
    if a.bit_count() < b.bit_count():
        a, b = b, a
    r = 0
    while b:
        if b & 1:
            r ^= a
        b >>= 1
        a <<= 1
        if a & top:
            a ^= poly
    return r


class Spans:
    """Products as indicators (11-16). A product of functions x1 ... xk is 1 exactly where every (1 + xi) vanishes,
    and that common zero set depends only on the GF(2) span of the (1 + xi). So a product's symbol is a hash of
    the reduced basis of that span: AND becomes associative, commutative and idempotent in the symbols, and a zero
    test taken on an invertible linear image of a word is the zero test of the word. A symbol this class made is
    remembered with its basis, so a product of products joins their spans; any other symbol x contributes the one
    vector x + 1. Span 0 is the constant 1, a span holding the constant 1 is the zero function, a span of one
    vector f is the function f + 1 itself. Sound as the hashed products are: equal symbols are equal functions up
    to a collision of the wide symbols; unequal symbols prove nothing."""

    def __init__(self, one: int, bits: int):
        self.one, self.n, self.span = one, bits // 8, {}

    def prod(self, *xs, keep: bool = True) -> int:
        basis = []                                          # fully reduced: each leading bit in one vector only
        for x in xs:
            if not x:
                return 0
            for v in self.span.get(x) or (x ^ self.one,):
                for q in basis:
                    if v ^ q < v:
                        v ^= q
                if v:
                    basis = [q ^ v if q ^ v < q else q for q in basis]
                    basis.append(v)
        r = self.one
        for q in basis:
            if r ^ q < r:
                r ^= q
        if not r:
            return 0
        if not basis:
            return self.one
        if len(basis) == 1:
            return basis[0] ^ self.one
        key = tuple(sorted(basis))
        import hashlib
        h = int.from_bytes(hashlib.blake2b(b"".join(v.to_bytes(self.n, "little") for v in key),
                                           digest_size=self.n).digest(), "little")
        if keep:
            self.span[h] = key
        return h


def step_symbols(fp, base, qs, cond, rnd, one, bits: int = 64, k=None, alg=None, lin: bool = False):
    """One instruction's effect on the wires' symbols (find's docstring; the one owner of that algebra, also used
    by analysis/dqi/unit_census.py at 128 bits): linear writes exactly (CX XORs, X adds a constant, SWAP swaps), a
    CCX adds a symbol keyed by its operands' symbols, a CSWAP adds one to both, a reset is 0, and any write under a
    condition, or by an op not named here, is a fresh unknown. k (11-16): the symbol of the condition an op sits
    under, when the caller tracks the classical bits; then a conditioned X, CX, CCX or SWAP writes the product of
    the condition and what it would write (an X adds k, a CX a symbol keyed by k and its control, and so on; k = 0
    is a condition that never holds), so a write made and unmade under one condition cancels exactly. alg: a Spans
    object; every product is then its symbol (a CSWAP's is its control times the difference of its targets).
    lin (11-17): the condition multiplies what the op would write as a field element (gfmul), linearly in the wire;
    the caller's constant `one` must then be 1."""
    if base in SILENT:
        return
    mul = alg.prod if alg is not None else None
    if cond and k is not None and base in ("X", "CX", "CCX", "SWAP"):
        if not k:
            return
        if lin:
            if base == "X":
                fp[qs[0]] ^= k
            elif base == "CX":
                if fp[qs[0]]:
                    fp[qs[1]] ^= gfmul(k, fp[qs[0]], bits)
            elif base == "CCX":
                x, y = sorted((fp[qs[0]], fp[qs[1]]))
                fp[qs[2]] ^= gfmul(k, _mixw(x, y, bits), bits)
            else:
                d = fp[qs[0]] ^ fp[qs[1]]
                if d:
                    h = gfmul(k, d, bits)
                    fp[qs[0]] ^= h
                    fp[qs[1]] ^= h
            return
        if base == "X":
            fp[qs[0]] ^= k
        elif base == "CX":
            if fp[qs[0]]:
                fp[qs[1]] ^= mul(k, fp[qs[0]], keep=False) if mul else _mixw(*sorted((k, fp[qs[0]])), bits)
        elif base == "CCX":
            if mul:
                fp[qs[2]] ^= mul(k, fp[qs[0]], fp[qs[1]], keep=False)
            else:
                x, y = sorted((fp[qs[0]], fp[qs[1]]))
                fp[qs[2]] ^= _mixw(*sorted((k, _mixw(x, y, bits))), bits)
        else:
            d = fp[qs[0]] ^ fp[qs[1]]
            if d:
                h = mul(k, d, keep=False) if mul else _mixw(*sorted((k, d)), bits)
                fp[qs[0]] ^= h
                fp[qs[1]] ^= h
    elif cond:
        for k_, q in enumerate(qs):
            if k_ not in READS.get(base, ()):
                fp[q] = rnd.getrandbits(bits)
    elif base == "CX":
        fp[qs[1]] ^= fp[qs[0]]
    elif base == "X":
        fp[qs[0]] ^= one
    elif base == "CCX":
        if mul:
            fp[qs[2]] ^= mul(fp[qs[0]], fp[qs[1]])
        else:
            x, y = sorted((fp[qs[0]], fp[qs[1]]))
            fp[qs[2]] ^= _mixw(x, y, bits)
    elif base == "SWAP":
        fp[qs[0]], fp[qs[1]] = fp[qs[1]], fp[qs[0]]
    elif base == "CSWAP":
        if mul:
            d = fp[qs[1]] ^ fp[qs[2]]
            h = mul(fp[qs[0]], d) if d else 0
        else:
            h = _mixw(fp[qs[0]] ^ 0x5DEECE66D, fp[qs[1]] ^ fp[qs[2]], bits)
        fp[qs[1]] ^= h
        fp[qs[2]] ^= h
    elif base in ("R", "HMR"):
        fp[qs[0]] = 0
    else:
        for k_, q in enumerate(qs):
            if k_ not in READS.get(base, ()):
                fp[q] = rnd.getrandbits(bits)


def find(c, chunk: int = 1 << 20, show: int = 0, seed: int = 1, extra: int = 0, retain: bool = False,
         symclean: bool = False, condsym: bool = False, lin: bool = False):
    """The measure-out pairs of a circuit (module docstring). Returns (Counter of classes, examples, pairs,
    assignment), each pair (i, j, a, b, t, free wires over the span, class), the assignment (i, j, a, b, t, w) for
    the unconditioned pairs served jointly. A pair whose controls are written between (a control restored, as at
    the HW-26 site) is kept only if each control's FINGERPRINT at the second gate equals its own at the first: every
    wire carries a 64-bit symbol of the function it holds (register qubits random, others 0; CX XORs, X adds a
    constant, SWAP swaps, a CCX adds a symbol keyed by its operands' symbols, a CSWAP adds one to both by
    x ^= c (x ^ y), a reset is 0, and any write under a condition is a fresh unknown). Equal symbols are equal
    functions on every input up to a 2^-64 collision, so the test is exact where a sample cannot be: 11-14, the dqi
    pairs that agreed on 4,096 sampled shots, uniform or of the verifier's own law, included 83 that change on
    about 1 shot in 2,000, and 548 together failed 380 of 102,400 (a failure costs ~0.7% of cost per 1e-4 there).
    extra: clean wires added for the whole circuit (what k more qubits would serve).
    retain (11-16, the class of the field's 'product retention'): pairs are keyed by the controls' SYMBOLS alone,
    whatever wires hold them and whatever the two targets: CCX(a,b,t1) ... CCX(a',b',t2) with (a, b) at the first
    and (a', b') at the second holding the same two functions is the same product computed twice, so with a wire w
    clean over the span it becomes CCX(a,b,w) CX(w,t1) ... CX(w,t2) HMR(w) CZ(a',b') if m. Unconditioned gates only;
    each gate pairs with the nearest earlier gate of its symbols and a gate is used once. Rows and assignments then
    carry the second gate's (a', b', t2) after the wire.
    symclean (11-16): a wire is also clean when its symbol is 0, whatever touched it last: a wire computed and
    uncomputed by the circuit's own gates holds the zero function exactly (to a 2^-64 collision), where the
    syntactic rule (last touch an unconditioned R or HMR) calls it dirty. The syntactic rule read 0 free wires on
    ccc2ab84, where a public finder holds 37 verified sites at no extra qubit.
    condsym (11-16): the classical bits carry symbols too (a register's input bit and every HMR outcome a fresh
    one, BIT_STORE 0 and the constant, BIT_INVERT its algebra, unconditioned), and an op under a condition gets the
    product of the stacked bits' symbols (step_symbols' k), read when the condition is pushed. Without it every
    conditioned write is an unknown, so a stretch that writes and unwrites a control under conditions (dqi's
    scan between two controlled swaps) reads as a changed function.
    lin (11-17, with condsym): a condition multiplies a wire's symbol as a field element (gfmul) instead of being
    hashed with it, so the product is linear in the wire: a swap under a condition, an unconditioned CX into a
    swapped wire and the swap back then cancel, which the hashed product cannot see. It was written for six pairs
    of a public file that this pass did not pair; they turned out to stand inside a condition block, which the
    retained class does not take (unconditioned gates only), so lin proved none of them. Such pairs are proven by
    vqcc_pair_window.py --prove."""
    import random
    rnd = random.Random(seed)
    reg = {int(x) for _, ids in c.registers for x in (ids[ids >> 31 == 1] & 0x7FFFFFFF)}
    nq = c.num_qubits
    fp = [rnd.getrandbits(64) if q in reg else 0 for q in range(nq)]
    lin = lin and condsym
    one = 1 if lin else rnd.getrandbits(64)             # lin: the constant is the field's identity (gfmul)
    last_touch = np.full(nq, -1, np.int64)              # streaming: a wire is free over [i, j] at j if its last
    clean = np.array([q not in reg for q in range(nq)])  # touch is before i and left it clean (R, HMR; or never)
    last_write, last_nonx, bit_write = {}, {}, {}
    opened = defaultdict(dict)         # t -> {controls: (i, ctx, own, depth, symbols of the controls)}
    opened_r = {}                      # retain: the controls' symbols -> (i, a, b, t) of the last unpaired gate
    ctx = depth = 0
    out, pairs = Counter(), []
    bs = {int(x): rnd.getrandbits(64) for _, ids in c.registers for x in ids[ids >> 31 == 0]} if condsym else {}
    stack = []                         # condsym: the symbols of the pushed conditions

    def cond_symbol(own):
        ks = stack + ([bs.get(own, 0)] if own is not None else [])
        if not all(ks):
            return 0
        k = ks[0]
        for x in ks[1:]:
            k = gfmul(k, x) if lin else _mixw(*sorted((k, x)), 64)
        return k

    def zero_symbols():
        return np.fromiter((x == 0 for x in fp), bool, nq)

    for a0 in range(0, c.num_ops, chunk):
        for i, nm, qs, tb, cb in c.decode(a0, min(a0 + chunk, c.num_ops)):
            if nm in ("PUSH_CONDITION", "POP_CONDITION"):
                ctx += 1
                depth += 1 if nm == "PUSH_CONDITION" else -1
                if condsym:
                    if nm == "PUSH_CONDITION":
                        stack.append(bs.get(cb, 0))
                    elif stack:
                        stack.pop()
                continue
            base = nm[:-3] if nm.endswith("_IF") else nm
            own = cb if nm.endswith("_IF") else None
            if base == "CCX" and retain:
                s0, s1, t = qs
                if depth == 0 and own is None and fp[s0] and fp[s1] and fp[s0] != fp[s1]:
                    symkey = tuple(sorted((fp[s0], fp[s1])))
                    g = opened_r.pop(symkey, None)
                    if g is None:
                        opened_r[symkey] = (i, s0, s1, t)
                    else:      # the first gate's wires were touched at pos; the second's are excluded by hand
                        pos, a0, b0, t0 = g
                        free = (last_touch < pos) & (clean | zero_symbols()) if symclean else (last_touch < pos) & clean
                        free[[s0, s1, t]] = False
                        pairs.append((pos, i, a0, b0, t0, 0, None, True, np.flatnonzero(free).astype(np.int32),
                                      (s0, s1, t)))
            elif base == "CCX":
                s0, s1, t = qs
                key, hit = frozenset((s0, s1)), None
                g = opened[t].pop(key, None)
                if g is not None:
                    pos, gctx, gown, gdep, sym = g
                    written = any(last_write.get(q, -1) > pos for q in key)
                    moved = last_nonx.get(t, -1) > pos
                    plain = gdep == 0 and depth == 0 and gown is None and own is None   # both unconditioned
                    if not plain and (gctx != ctx or gown != own or (own is not None and bit_write.get(own, -1) > pos)):
                        out["miss: another condition context"] += 1
                    elif not moved and not written:
                        out["miss: t untouched between (a plain cancel)"] += 1
                    elif written and sorted((fp[s0], fp[s1])) != sym:
                        out["miss: a control written between, its function changed"] += 1
                    else:     # a, b, t were touched at pos, so they are never among the free wires
                        if written:
                            out["of the pairs, a control written between and restored (equal symbols)"] += 1
                        ws = np.flatnonzero((last_touch < pos) & (clean | zero_symbols()) if symclean
                                            else (last_touch < pos) & clean).astype(np.int32)
                        hit = (pos, i, s0, s1, t, depth, own, moved, ws)
                if hit:
                    pairs.append(hit)
                else:
                    opened[t][key] = (i, ctx, own, depth, sorted((fp[s0], fp[s1])))
            # the symbols: unconditioned writes by their algebra, conditioned ones a fresh unknown
            cond = own is not None or depth > 0
            if condsym:
                if base == "HMR":
                    bs[tb] = rnd.getrandbits(64)
                elif base in ("BIT_STORE0", "BIT_STORE1", "BIT_INVERT"):
                    if not cond:
                        bs[tb] = 0 if base == "BIT_STORE0" else one if base == "BIT_STORE1" else bs.get(tb, 0) ^ one
                    elif base == "BIT_INVERT":
                        bs[tb] = bs.get(tb, 0) ^ cond_symbol(own)
                    else:
                        bs[tb] = rnd.getrandbits(64)
                elif tb is not None:
                    bs[tb] = rnd.getrandbits(64)
                step_symbols(fp, base, qs, cond, rnd, one, k=cond_symbol(own) if cond else None, lin=lin)
            else:
                step_symbols(fp, base, qs, cond, rnd, one)
            cl = base in ("R", "HMR") and own is None and depth == 0
            for k, q in enumerate(qs):
                last_touch[q] = i
                clean[q] = cl
                if base not in DIAGONAL and k not in READS.get(base, ()):
                    last_write[q] = i
                if XTYPE.get(base) != k:       # a read or a non-X op on q: a pair on target q cannot cancel
                    last_nonx[q] = i
            if tb is not None and base in ("HMR", "BIT_STORE0", "BIT_STORE1", "BIT_INVERT"):
                bit_write[tb] = i
    virt = list(range(nq, nq + extra))
    rows = []
    for i, j, s0, s1, t, d, own, moved, ws, *second in pairs:
        ws = virt + ws.tolist()
        cls = "conditioned" if (d or own is not None) else "unconditioned"
        out[f"pair, {cls}, {'a free wire over the span' if ws else 'no free wire over the span'}"] += 1
        rows.append((i, j, s0, s1, t, ws, cls, *second))
    # joint: greedy by span end; a wire serves disjoint spans
    held = defaultdict(lambda: -1)     # w -> end of the last span it serves
    assign = []
    for i, j, s0, s1, t, ws, cls, *second in sorted(rows, key=lambda r: r[1]):
        if cls != "unconditioned":
            continue
        best = [w for w in ws if held[w] < i]
        if best:
            w = max(best, key=lambda x: held[x])
            held[w] = j
            assign.append((i, j, s0, s1, t, w, *second[0]) if second else (i, j, s0, s1, t, w))
    out["unconditioned pairs served jointly (greedy, a lower bound)"] = len(assign)
    return out, rows[:show] if show else [], rows, assign


# the plant's circuit (plant(), apply_plant()): every wire but 9 made dirty first; the cases in plant()'s docstring
PLANT_OPS = [("X", (q,), ()) for q in range(17) if q != 9] + [
           ("CCX", (0, 1, 15), ()), ("CX", (15, 3), ()), ("CCX", (0, 1, 15), ()), ("X", (9,), ()),     # H
           ("R", (4,), ()), ("CCX", (0, 1, 2), ()), ("CX", (2, 3), ()), ("CCX", (0, 1, 2), ()),       # A
           ("X", (4,), ()), ("CCX", (0, 1, 10), ()), ("CX", (10, 3), ()), ("CCX", (0, 1, 10), ()),    # B
           ("R", (4,), ()), ("CCX", (0, 1, 11), ()), ("CX", (11, 3), ()), ("X", (0,), ()),
           ("CCX", (0, 1, 11), ()), ("X", (0,), ()),                                                  # C
           ("CCX", (0, 1, 16), ()), ("X", (0,), ()), ("CX", (16, 3), ()), ("X", (0,), ()),
           ("CCX", (0, 1, 16), ()),                                                                   # C2
           ("CCX", (0, 1, 12), ()), ("CCX", (0, 1, 12), ()),                                          # D
           ("CCX", (0, 1, 13), ()), ("CX", (13, 3), ()), ("CZ", (4, 5), ()), ("CCX", (0, 1, 13), ()), # E
           ("R", (4,), ()), ("CCX", (0, 1, 2), ()), ("CCX", (5, 7, 6), ()), ("CX", (2, 3), ()),
           ("CX", (6, 3), ()), ("CCX", (0, 1, 2), ()), ("CCX", (5, 7, 6), ()),                        # F
           ("HMR", (8,), (0,)), ("PUSH_CONDITION", (), (0,)), ("CCX", (0, 1, 14), ()),
           ("CX", (14, 3), ()), ("CCX", (0, 1, 14), ()), ("POP_CONDITION", (), ())]                   # G


def plant():
    """Each case once, the answers from the rewrite's algebra (a free clean wire over a span where t is read and a, b
    are held): every wire made dirty first by an X; (A) w reset, t read between: free; (B) w dirty: no free wire;
    (C) a control written between: miss; (D) t untouched between: plain cancel; (E) the clean w touched inside the
    span: no free wire; (F) two overlapping pairs, one clean wire: both free alone, one served jointly; (G) a pair
    inside a condition block, w clean: conditioned, free; (C2) a control flipped and flipped back between, t read:
    a pair by value; (H, run first) a never-touched non-register wire is clean
    (qubit 9, made dirty by an X after H). Each case has its own target, so no two cases chain into a pair (a
    case's last gate and the next case's first on one target would be a real plain cancel)."""
    c = ir.Circuit.from_ops(PLANT_OPS)
    out, _, rows, assign = find(c)
    want = {"pair, unconditioned, a free wire over the span": 5, "pair, unconditioned, no free wire over the span": 2,
            "pair, conditioned, a free wire over the span": 1, "miss: a control written between, its function changed": 1,
            "of the pairs, a control written between and restored (equal symbols)": 1,
            "miss: t untouched between (a plain cancel)": 1,
            "unconditioned pairs served jointly (greedy, a lower bound)": 4}
    # the free wires by pair, in order of its first gate: H {9}, A {4}, B none, C2 {4}, E none, F {4} and {4},
    # G {4, 8}; served jointly: H, A, C2 (its span disjoint from A's) and one of F's two
    wires = [tuple(r[5]) for r in sorted(rows)]
    want_w = [(9,), (4,), (), (4,), (), (4,), (4,), (4, 8)]
    bad = [(k, v, out.get(k, 0)) for k, v in want.items() if out.get(k, 0) != v]
    if wires != want_w:
        bad.append(("free wires by pair", want_w, wires))
    print("measure-out plant:", dict(out))
    print("MEASURE-OUT PLANT PASS" if not bad else f"MEASURE-OUT PLANT FAIL (case, want, read): {bad}")
    return not bad




def apply(c, assign, fix=True, allow_open: bool = False):
    """The rewrite of assigned pairs (i, j, a, b, t, w): CCX(a,b,t) at i becomes CCX(a,b,w) CX(w,t); at j it becomes
    CX(w,t) HMR(w -> m) CZ(a,b) if m, m a fresh bit. A retained pair (i, j, a, b, t, w, a2, b2, t2) has its own
    wires at j: CCX(a2,b2,t2) becomes CX(w,t2) HMR(w -> m) CZ(a2,b2) if m. In pieces (ir.Circuit.concat), every
    other instruction as it was. fix=False drops the CZ (the plant's negative control). allow_open (11-17): the
    gates may sit inside a condition block; the caller has shown that both gates of each pair stand in one block
    instance (analysis/dqi/pair_window.py), so the rewrite's instructions run under that block's condition as the
    gates did, and where the condition fails nothing of the pair runs and the wire stays clean."""
    rep, cuts, nb = {}, set(), c.num_bits
    for k, (i, j, a, b, t, w, *second) in enumerate(sorted(assign)):
        a2, b2, t2 = second if second else (a, b, t)
        for x, (ca, cb_, ct) in ((i, (a, b, t)), (j, (a2, b2, t2))):
            (_, nm, qs, _, _), = c.decode(x, x + 1)
            assert nm == "CCX" and set(qs[:2]) == {ca, cb_} and qs[2] == ct, (x, nm, qs)
        m = nb + k
        rep[i] = [("CCX", (a, b, w), ()), ("CX", (w, t), ())]
        rep[j] = [("CX", (w, t2), ()), ("HMR", (w,), (m,))] + ([("CZ_IF", (a2, b2), (m,))] if fix else [])
        cuts.update((i, i + 1, j, j + 1))
    parts = []
    for lo, hi, piece in c.pieces(sorted(cuts), allow_open=allow_open):
        parts.append(ir.Circuit.from_ops(rep[lo], c.registers) if hi == lo + 1 and lo in rep else piece)
    return ir.Circuit.concat(parts)


def apply_plant():
    """apply against the original by kickmix (qc.passes.behaviour: register values, phases, dirty wires on 256
    shots), on a circuit with no random draw of its own (kickmix's R of a 1 draws a phase, which the rewrite's new
    HMRs would shift): a = b = 1, t dirty, three pairs over never-touched wires 5 and 6 (one with a control flipped
    and restored between, two disjoint on wire 5, one overlapping on wire 6). Then the same rewrite with the CZ
    fix-up dropped must differ in phase (ab = 1, so m = 1 flips it on about half the shots): the check sees the
    defect it guards."""
    from qc import passes
    ops = [("X", (0,), ()), ("X", (1,), ()), ("X", (2,), ()), ("X", (3,), ()), ("X", (7,), ()),
           ("CCX", (0, 1, 2), ()), ("CX", (2, 3), ()), ("CCX", (0, 1, 7), ()), ("CX", (7, 3), ()),
           ("CCX", (0, 1, 2), ()), ("CX", (0, 3), ()), ("X", (1,), ()), ("CX", (3, 2), ()), ("X", (1,), ()),
           ("CCX", (0, 1, 7), ()),
           ("CCX", (1, 0, 2), ()), ("CZ", (2, 3), ()), ("CCX", (0, 1, 2), ())]
    c = ir.Circuit.from_ops(ops)
    _, _, _, assign = find(c)
    good, bad = apply(c, assign), apply(c, assign, fix=False)
    noop = lambda sim: None  # noqa: E731
    v0, p0, d0 = passes.behaviour(c, noop, 256)
    v1, p1, d1 = passes.behaviour(good, noop, 256)
    v2, p2, d2 = passes.behaviour(bad, noop, 256)
    same = bool((v0 == v1).all() and (p0 == p1).all() and (d0 == d1).all())
    caught = bool(not (p0 == p2).all())
    saved = c.toffoli_like() - good.toffoli_like()
    ok = same and caught and saved == len(assign) == 3
    print(f"apply plant: {len(assign)} assigned (want 3), {saved} Toffolis fewer, behaviour equal {same}, "
          f"the dropped fix-up caught {caught}: {'PASS' if ok else 'FAIL'}")
    return ok


def retain_plant():
    """The retained class (find(retain=True)) and its rewrite, answers from the rewrite's algebra. Register qubits
    0 and 1 (distinct symbols) set to 1, targets dirty, wires 5 and 6 never touched:
      g1 CCX(0,1,2), g2 CCX(0,1,3): one product, two targets: a pair;
      then q4 := q0 by a CX, g3 CCX(4,1,7), g4 CCX(0,1,2): the same two functions on other wires: a pair;
      g5 CCX(0,1,3) with control 1 flipped around it: another function, no partner;
      g6 CCX(0,1,3): its symbols' earlier gates are used, so it opens and stays single;
      g7, g8 CCX(0,1,2) under one condition: never paired (unconditioned gates only).
    So 2 pairs, both with a free wire, both served; the rewrite saves 2 Toffolis and behaves as the original on
    kickmix (values, phases, dirty wires), and with a fix-up dropped the phases differ."""
    from qc import passes
    reg = [("r0", np.array([0 | 1 << 31, 1 | 1 << 31], dtype=np.uint32))]
    ops = [("X", (0,), ()), ("X", (1,), ()), ("X", (2,), ()), ("X", (3,), ()), ("X", (7,), ()),
           ("CCX", (0, 1, 2), ()), ("CX", (2, 3), ()), ("CCX", (0, 1, 3), ()),
           ("CX", (0, 4), ()), ("CCX", (4, 1, 7), ()), ("CZ", (2, 3), ()), ("CCX", (0, 1, 2), ()),
           ("X", (1,), ()), ("CCX", (0, 1, 3), ()), ("X", (1,), ()),
           ("CCX", (0, 1, 3), ()),
           ("HMR", (8,), (0,)), ("PUSH_CONDITION", (), (0,)), ("CCX", (0, 1, 2), ()), ("CX", (2, 3), ()),
           ("CCX", (0, 1, 2), ()), ("POP_CONDITION", (), ())]
    c = ir.Circuit.from_ops(ops, reg)
    out, _, rows, assign = find(c, retain=True)
    want = {"pair, unconditioned, a free wire over the span": 2,
            "unconditioned pairs served jointly (greedy, a lower bound)": 2}
    bad = [(k, v, out.get(k, 0)) for k, v in want.items() if out.get(k, 0) != v] +           [(k, 0, v) for k, v in out.items() if k not in want and v]
    gates = sorted((r[0], r[1]) for r in rows)
    if gates != [(5, 7), (9, 11)]:
        bad.append(("the pairs' gates", [(5, 7), (9, 11)], gates))
    if [tuple(a[6:]) for a in sorted(assign)] != [(0, 1, 3), (0, 1, 2)]:
        bad.append(("the second gates' wires", [(0, 1, 3), (0, 1, 2)], [tuple(a[6:]) for a in sorted(assign)]))
    good, worse = apply(c, assign), apply(c, assign, fix=False)
    noop = lambda sim: None  # noqa: E731
    v0, p0, d0 = passes.behaviour(c, noop, 256)
    v1, p1, d1 = passes.behaviour(good, noop, 256)
    v2, p2, d2 = passes.behaviour(worse, noop, 256)
    same = bool((v0 == v1).all() and (p0 == p1).all() and (d0 == d1).all())
    caught = bool(not (p0 == p2).all())
    saved = c.toffoli_like() - good.toffoli_like()
    ok = not bad and same and caught and saved == 2
    print(f"retain plant: {dict(out)}; {saved} Toffolis fewer (want 2), behaviour equal {same}, the dropped fix-up "
          f"caught {caught}: {'PASS' if ok else f'FAIL {bad}'}")
    return ok


def free_gates(c, chunk: int = 1 << 20, seed: int = 1, bits: int = 128, spans: bool = True, probe=None):
    """The unconditioned CCX gates that need no Toffoli and no wire, by the symbols (conditions as symbols, bits
    wide; spans: products as indicators, class Spans). For CCX(a,b,t) with product symbol p and the target's
    symbol s before the gate:
      void    p == 0: the product is the zero function: the gate goes;
      zero    s == p: the target holds exactly the product, so the gate clears it: HMR(t -> m), CZ(a,b) if m;
      held    some other wire w holds exactly p (a control itself, when the other control is 1 wherever it is):
              CX(w,t);
      copy    s ^ p equals another wire's symbol: the target becomes a copy of w: HMR(t -> m), CZ(a,b) if m,
              Z(w) if m, CX(w,t).
    Returns (Counter of classes, [(i, class, a, b, t, w or -1)])."""
    import random
    rnd = random.Random(seed)
    reg = {int(x) for _, ids in c.registers for x in (ids[ids >> 31 == 1] & 0x7FFFFFFF)}
    nq = c.num_qubits
    fp = [rnd.getrandbits(bits) if q in reg else 0 for q in range(nq)]
    one = rnd.getrandbits(bits)
    where = defaultdict(set)                                # symbol -> the wires that hold it (nonzero symbols)
    for q, x in enumerate(fp):
        if x:
            where[x].add(q)
    bs = {int(x): rnd.getrandbits(bits) for _, ids in c.registers for x in ids[ids >> 31 == 0]}
    stack, depth = [], 0
    out, rows = Counter(), []
    alg = Spans(one, bits) if spans else None

    def cond_symbol(own):
        ks = stack + ([bs.get(own, 0)] if own is not None else [])
        if not all(ks):
            return 0
        if alg is not None:
            return alg.prod(*ks, keep=False)
        k = ks[0]
        for x in ks[1:]:
            k = _mixw(*sorted((k, x)), bits)
        return k

    for a0 in range(0, c.num_ops, chunk):
        for i, nm, qs, tb, cb in c.decode(a0, min(a0 + chunk, c.num_ops)):
            if nm == "PUSH_CONDITION":
                depth += 1
                stack.append(bs.get(cb, 0))
                continue
            if nm == "POP_CONDITION":
                depth -= 1
                if stack:
                    stack.pop()
                continue
            base = nm[:-3] if nm.endswith("_IF") else nm
            own = cb if nm.endswith("_IF") else None
            cond = own is not None or depth > 0
            if probe and i in probe:                         # a debugging read: probe[i](symbols, algebra, qubits)
                probe[i](fp, alg, qs)
            if base == "CCX" and not cond:
                a, b, t = qs
                if alg is not None:
                    pr = alg.prod(fp[a], fp[b])
                elif fp[a] and fp[b] and fp[a] != fp[b]:
                    pr = _mixw(*sorted((fp[a], fp[b])), bits)
                else:
                    pr = None                               # hashed symbols: not a product of two functions here
                if pr is not None:
                    after = fp[t] ^ pr
                    cls, w = None, -1
                    if pr == 0:
                        cls = "void"
                    elif after == 0:
                        cls = "zero"
                    else:
                        hold = [q for q in where.get(pr, ()) if q != t]
                        copy = [q for q in where.get(after, ()) if q != t]
                        if hold:
                            cls, w = "held", hold[0]
                        elif copy:
                            cls, w = "copy", copy[0]
                    if cls:
                        out[cls] += 1
                        rows.append((i, cls, a, b, t, w))
            if base == "HMR":
                bs[tb] = rnd.getrandbits(bits)
            elif base in ("BIT_STORE0", "BIT_STORE1", "BIT_INVERT"):
                if not cond:
                    bs[tb] = 0 if base == "BIT_STORE0" else one if base == "BIT_STORE1" else bs.get(tb, 0) ^ one
                elif base == "BIT_INVERT":
                    bs[tb] = bs.get(tb, 0) ^ cond_symbol(own)
                else:
                    bs[tb] = rnd.getrandbits(bits)
            elif tb is not None:
                bs[tb] = rnd.getrandbits(bits)
            if base in SILENT:
                continue
            written = [q for k, q in enumerate(qs) if k not in READS.get(base, ())]
            old = [fp[q] for q in written]
            step_symbols(fp, base, qs, cond, rnd, one, bits, k=cond_symbol(own) if cond else None, alg=alg)
            for q, x in zip(written, old):
                if fp[q] != x:
                    if x:
                        where[x].discard(q)
                        if not where[x]:
                            del where[x]
                    if fp[q]:
                        where[fp[q]].add(q)
    return out, rows


def apply_free(c, rows):
    """The rewrite of free_gates' rows, in pieces: zero -> HMR(t -> m), CZ(a,b) if m; held -> CX(w,t); copy ->
    HMR(t -> m), CZ(a,b) if m, Z(w) if m, CX(w,t). m a fresh bit a gate."""
    rep, cuts, nb = {}, set(), c.num_bits
    for k, (i, cls, a, b, t, w) in enumerate(sorted(rows)):
        (_, nm, qs, _, _), = c.decode(i, i + 1)
        assert nm == "CCX" and tuple(qs) == (a, b, t), (i, nm, qs)
        m = nb + k
        if cls == "void":
            rep[i] = []
        elif cls == "zero":
            rep[i] = [("HMR", (t,), (m,)), ("CZ_IF", (a, b), (m,))]
        elif cls == "held":
            rep[i] = [("CX", (w, t), ())]
        else:
            rep[i] = [("HMR", (t,), (m,)), ("CZ_IF", (a, b), (m,)), ("Z_IF", (w,), (m,)), ("CX", (w, t), ())]
        cuts.update((i, i + 1))
    parts = []
    for lo, hi, piece in c.pieces(sorted(cuts)):
        if hi == lo + 1 and lo in rep:
            if rep[lo]:
                parts.append(ir.Circuit.from_ops(rep[lo], c.registers))
        else:
            parts.append(piece)
    return ir.Circuit.concat(parts)


def spans_plant():
    """Products as indicators (class Spans) in free_gates, answers by hand. Register qubits 0, 1, 2 set to 1 and
    6, 7 left 0.
      u = q0 q1 on wire 3; (q0 q1) q2 into wire 4; u cleared (zero under both algebras);
      v = q1 q2 on wire 5; q0 v into wire 4: the same triple product by the other bracketing, so wire 4 is cleared
      (zero under spans only); v cleared (zero under both);
      a flag (1 + q6)(1 + q7) on wire 8; q7 += q6; the flag taken again on the new pair: the zero test of an
      invertible linear image, so wire 8 is cleared (zero under spans only); q7 += q6.
    So zero 4 with spans and 2 with hashed products; the rewrite leaves 4 Toffoli-likes of 8, equal on kickmix."""
    from qc import passes
    reg = [("r0", np.array([0 | 1 << 31, 1 | 1 << 31, 2 | 1 << 31, 6 | 1 << 31, 7 | 1 << 31], dtype=np.uint32))]
    ops = [("X", (0,), ()), ("X", (1,), ()), ("X", (2,), ()),
           ("CCX", (0, 1, 3), ()), ("CCX", (3, 2, 4), ()), ("CCX", (0, 1, 3), ()),
           ("CCX", (1, 2, 5), ()), ("CCX", (0, 5, 4), ()), ("CCX", (1, 2, 5), ()),
           ("X", (6,), ()), ("X", (7,), ()), ("CCX", (6, 7, 8), ()), ("X", (6,), ()), ("X", (7,), ()),
           ("CX", (6, 7), ()),
           ("X", (6,), ()), ("X", (7,), ()), ("CCX", (6, 7, 8), ()), ("X", (6,), ()), ("X", (7,), ()),
           ("CX", (6, 7), ())]
    c = ir.Circuit.from_ops(ops, reg)
    out, rows = free_gates(c)
    out0, _ = free_gates(c, spans=False)
    good = apply_free(c, rows)
    noop = lambda sim: None  # noqa: E731
    v0, p0, d0 = passes.behaviour(c, noop, 256)
    v1, p1, d1 = passes.behaviour(good, noop, 256)
    same = bool((v0 == v1).all() and (p0 == p1).all() and (d0 == d1).all())
    ok = dict(out) == {"zero": 4} and dict(out0) == {"zero": 2} and same and good.toffoli_like() == 4
    print(f"spans plant: with spans {dict(out)} (want zero 4), hashed products {dict(out0)} (want zero 2), "
          f"{good.toffoli_like()} Toffoli-likes left (want 4), behaviour equal {same}: {'PASS' if ok else 'FAIL'}")
    return ok


def free_plant():
    """free_gates and apply_free, answers by hand. Register qubits 0 and 1 set to 1, wires 2 and 3 clean, wires 5
    and 6 flipped to 1.
      CCX(0,1,2)             the first compute: not free (wire 2 now holds the product);
      CX(2,5)                wire 5 holds 1 + product;
      CCX(0,1,3)             the product is held by wire 2 alone: held (CX(2,3));
      CCX(0,1,3)             wire 3 holds exactly the product: zero;
      CCX(0,1,2)             wire 2 holds exactly the product: zero (no wire holds the product alone now);
      CCX(0,1,5)             leaves wire 5 a copy of wire 6: copy.
    So held 1, zero 2, copy 1; the rewrite has 1 Toffoli-like left of 5 and behaves as the original on kickmix."""
    from qc import passes
    reg = [("r0", np.array([0 | 1 << 31, 1 | 1 << 31], dtype=np.uint32))]
    ops = [("X", (0,), ()), ("X", (1,), ()), ("X", (5,), ()), ("X", (6,), ()),
           ("CCX", (0, 1, 2), ()), ("CX", (2, 5), ()), ("CCX", (0, 1, 3), ()),
           ("CCX", (0, 1, 3), ()),
           ("CCX", (0, 1, 2), ()),
           ("CCX", (0, 1, 5), ())]
    c = ir.Circuit.from_ops(ops, reg)
    out, rows = free_gates(c)
    want = {"held": 1, "zero": 2, "copy": 1}
    good = apply_free(c, rows)
    noop = lambda sim: None  # noqa: E731
    v0, p0, d0 = passes.behaviour(c, noop, 256)
    v1, p1, d1 = passes.behaviour(good, noop, 256)
    same = bool((v0 == v1).all() and (p0 == p1).all() and (d0 == d1).all())
    ok = dict(out) == want and same and good.toffoli_like() == 1
    print(f"free plant: {dict(out)} (want {want}), {good.toffoli_like()} Toffoli-likes left (want 1), behaviour equal "
          f"{same}: {'PASS' if ok else 'FAIL'}")
    return ok


def symclean_plant():
    """The zero-symbol rule (find(symclean=True)), answers by hand. Wires 0 to 3 dirty by an X; wire 4 flipped
    twice (the zero function, last touched by an X); wire 5 flipped under a condition (unknown: never clean); wire
    6 measured, then flipped (dirty). One pair CCX(0,1,2) CX(2,3) CCX(0,1,2). Syntactic rule: no free wire.
    Zero-symbol rule: wire 4 alone, the pair served, the rewrite one Toffoli fewer and equal on kickmix."""
    from qc import passes
    ops = [("X", (q,), ()) for q in range(4)] + [
        ("X", (4,), ()), ("X", (4,), ()),
        ("HMR", (6,), (0,)), ("PUSH_CONDITION", (), (0,)), ("X", (5,), ()), ("POP_CONDITION", (), ()), ("X", (6,), ()),
        ("CCX", (0, 1, 2), ()), ("CX", (2, 3), ()), ("CCX", (0, 1, 2), ())]
    c = ir.Circuit.from_ops(ops)
    o0, _, r0, a0 = find(c)
    o1, _, r1, a1 = find(c, symclean=True)
    ok0 = o0.get("pair, unconditioned, no free wire over the span", 0) == 1 and not a0
    ok1 = [tuple(r[5]) for r in r1] == [(4,)] and len(a1) == 1
    good = apply(c, a1)
    noop = lambda sim: None  # noqa: E731
    v0, p0, d0 = passes.behaviour(c, noop, 256)
    v1, p1, d1 = passes.behaviour(good, noop, 256)
    same = bool((v0 == v1).all() and (p0 == p1).all() and (d0 == d1).all())
    ok = ok0 and ok1 and same and c.toffoli_like() - good.toffoli_like() == 1
    print(f"symclean plant: syntactic rule {dict(o0)}; zero-symbol rule free wires {[tuple(r[5]) for r in r1]} (want "
          f"[(4,)]), served {len(a1)} (want 1), behaviour equal {same}: {'PASS' if ok else 'FAIL'}")
    return ok


def condsym_plant():
    """Conditions as symbols (find(condsym=True)), answers by hand. Wires 0 to 4 dirty, wire 5 never touched, two
    outcome bits b0 and b1 from wires 6 and 7. First pair: CCX(2,1,3), its target read, control 2 flipped by q0
    under b0 and flipped back under b0, CCX(2,1,3): the control holds one function at both gates, a pair under
    condsym (served on wire 5, one Toffoli fewer, equal on kickmix) and a changed function without it. Second
    pair, after wire 5 is free again: the same with the flip back under b1: a changed function under both."""
    from qc import passes
    ops = [("X", (q,), ()) for q in range(5)] + [
        ("HMR", (6,), (0,)), ("HMR", (7,), (1,)), ("X", (6,), ()), ("X", (7,), ()),
        ("CCX", (2, 1, 3), ()), ("CX", (3, 4), ()),
        ("PUSH_CONDITION", (), (0,)), ("CX", (0, 2), ()), ("POP_CONDITION", (), ()),
        ("PUSH_CONDITION", (), (0,)), ("CX", (0, 2), ()), ("POP_CONDITION", (), ()),
        ("CCX", (2, 1, 3), ()),
        ("CCX", (2, 1, 4), ()), ("CX", (4, 3), ()),
        ("PUSH_CONDITION", (), (0,)), ("CX", (0, 2), ()), ("POP_CONDITION", (), ()),
        ("PUSH_CONDITION", (), (1,)), ("CX", (0, 2), ()), ("POP_CONDITION", (), ()),
        ("CCX", (2, 1, 4), ())]
    c = ir.Circuit.from_ops(ops)
    o0, _, _, a0 = find(c)
    o1, _, r1, a1 = find(c, condsym=True)
    key = "miss: a control written between, its function changed"
    ok0 = o0.get(key, 0) == 2 and not a0
    ok1 = o1.get(key, 0) == 1 and len(a1) == 1 and a1[0][:2] == (9, 17) and a1[0][5] == 5
    good = apply(c, a1)
    noop = lambda sim: None  # noqa: E731
    v0, p0, d0 = passes.behaviour(c, noop, 256)
    v1, p1, d1 = passes.behaviour(good, noop, 256)
    same = bool((v0 == v1).all() and (p0 == p1).all() and (d0 == d1).all())
    ok = ok0 and ok1 and same and c.toffoli_like() - good.toffoli_like() == 1
    print(f"condsym plant: without {dict(o0)}; with {dict(o1)}, assigned {[x[:2] + (x[5],) for x in a1]} (want "
          f"[(9, 17, 5)]), behaviour equal {same}: {'PASS' if ok else 'FAIL'}")
    return ok


def lin_plant():
    """A condition acting linearly (find(condsym=True, lin=True)), answers by hand. Register wires 0, 1, 2, 4 (four
    independent values z, b, a, y), targets 3 and 8 dirty, wire 5 never touched, outcome bits b0 and b1 from wires 6
    and 7. First pair: CCX(2,1,3), its target read; then control 2 is swapped with wire 0 under b0, wire 4 is XORed
    into it, it is swapped back under b0, and wire 4 is XORed into it once plainly and once under b0: wire 2 holds
    a + k d + y + k (d + y) + y + k y = a again (d = a + z), which the hashed product does not see and the linear
    one does; CCX(2,1,3). So: a changed function under condsym alone, a pair under lin (served on wire 5, one
    Toffoli fewer, equal on kickmix over random register values). Second pair: the same with the last XOR under
    b1: a changed function under both. The field product is checked on its own laws."""
    import kickmix as km
    from qc import passes

    def block(last_bit):
        return [("PUSH_CONDITION", (), (0,)), ("SWAP", (2, 0), ()), ("POP_CONDITION", (), ()),
                ("CX", (4, 2), ()),
                ("PUSH_CONDITION", (), (0,)), ("SWAP", (2, 0), ()), ("POP_CONDITION", (), ()),
                ("CX", (4, 2), ()),
                ("PUSH_CONDITION", (), (last_bit,)), ("CX", (4, 2), ()), ("POP_CONDITION", (), ())]

    regq = (0, 1, 2, 4)
    reg = [("r", np.array([q | 1 << 31 for q in regq], dtype=np.uint32))]
    ops = ([("X", (3,), ()), ("X", (8,), ())]
           + [("HMR", (6,), (0,)), ("HMR", (7,), (1,)), ("X", (6,), ()), ("X", (7,), ())]
           + [("CCX", (2, 1, 3), ()), ("CX", (3, 4), ())] + block(0) + [("CCX", (2, 1, 3), ())]
           + [("CCX", (2, 1, 8), ()), ("CX", (8, 3), ())] + block(1) + [("CCX", (2, 1, 8), ())])
    c = ir.Circuit.from_ops(ops, reg)
    o0, _, _, a0 = find(c, condsym=True)
    o1, _, _, a1 = find(c, condsym=True, lin=True)
    key = "miss: a control written between, its function changed"
    ok0 = o0.get(key, 0) == 2 and not a0
    ok1 = o1.get(key, 0) == 1 and len(a1) == 1 and a1[0][:2] == (6, 19) and a1[0][5] == 5
    good = apply(c, a1)
    vals = np.random.default_rng(3).integers(0, 2, (len(regq), 256)).astype(bool)
    setup = lambda sim: sim.write_across_shots(km.array([km.q(q) for q in regq]), vals)  # noqa: E731
    v0, p0, d0 = passes.behaviour(c, setup, 256)
    v1, p1, d1 = passes.behaviour(good, setup, 256)
    same = bool((v0 == v1).all() and (p0 == p1).all() and (d0 == d1).all())
    import random
    g = random.Random(5)
    xs = [g.getrandbits(64) for _ in range(6)]
    alg = all(gfmul(x, y ^ z) == gfmul(x, y) ^ gfmul(x, z) and gfmul(x, y) == gfmul(y, x) and gfmul(x, 1) == x
              and gfmul(gfmul(x, y), z) == gfmul(x, gfmul(y, z)) for x in xs[:3] for y in xs[3:5] for z in xs[5:])
    ok = ok0 and ok1 and same and alg and c.toffoli_like() - good.toffoli_like() == 1
    print(f"lin plant: condsym alone {dict(o0)}; with lin {dict(o1)}, assigned {[x[:2] + (x[5],) for x in a1]} (want "
          f"[(6, 19, 5)]), behaviour equal {same}, field algebra {alg}: {'PASS' if ok else 'FAIL'}")
    return ok


def bisect(c, assign, errors, log=print) -> list:
    """The assigned pairs whose rewrite fails a check: errors(circuit) -> failing shots (0 = pass). Halves are
    checked as rewrites of c, a half with failures split until single pairs. Returns [(pair, errors alone)]."""
    stack, bad, checks = [list(assign)], [], 0
    while stack:
        s = stack.pop()
        e = errors(apply(c, s))
        checks += 1
        log(f"  {len(s)} pairs: {e} failing shots")
        if not e:
            continue
        if len(s) == 1:
            bad.append((s[0], e))
            continue
        stack += [s[:len(s) // 2], s[len(s) // 2:]]
    log(f"bisect: {len(bad)} failing pairs in {checks} checks")
    return bad


def main():
    if sys.argv[1] == "plant":
        sys.exit(0 if plant() and apply_plant() and retain_plant() and symclean_plant() and condsym_plant() and free_plant()
                 and spans_plant() and lin_plant() else 1)
    arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d  # noqa: E731
    if sys.argv[1] == "diagnose":       # diagnose IN.kmb --assign FILE [--nshots N]: kickmix's values at each pair
        import json
        from qc import dqi_contract as D
        c = ir.Circuit.read(sys.argv[2])
        assign = [tuple(x) for x in json.loads(Path(arg("--assign", "")).read_text())]
        ns = arg("--nshots", 2048)
        reads = defaultdict(list)
        for i, j, a, b, t, w in assign:
            reads[i] += [a, b, w]
            reads[j] += [a, b, w]
        vals, wts = D.kick_values(c, dict(reads), ns, 1)
        fail, _ = D.kick_errors(apply(c, assign), ns, 1, masks=True)
        print(f"{len(assign)} pairs, {ns} shots; the rewrite fails {int(fail.sum())} shots, of weights "
              f"{sorted(Counter(int(x) for x in wts[fail]).items())}; all shots' weights 0-5: "
              f"{[int((wts == k).sum()) for k in range(6)]}")
        pos = defaultdict(int)
        prod_bad, w_bad, union = 0, 0, np.zeros(ns, bool)
        for i, j, a, b, t, w in assign:
            k_i, k_j = pos[i], pos[j]
            ai, bi, wi = vals[i][k_i:k_i + 3]
            aj, bj, wj = vals[j][k_j:k_j + 3]
            pos[i] += 3
            pos[j] += 3
            dp, dw = (ai & bi) ^ (aj & bj), wi | wj
            prod_bad += bool(dp.any())
            w_bad += bool(dw.any())
            union |= dp | dw
            if dp.any() or dw.any():
                print(f"  {i}..{j} CCX({a}, {b}, {t}) w {w}: product changed on {int(dp.sum())} shots (weights "
                      f"{sorted(set(int(x) for x in wts[dp]))}), w nonzero on {int(dw.sum())}, of the failing "
                      f"{int((fail & (dp | dw)).sum())}")
        print(f"pairs with the product changed {prod_bad}, with w not clean {w_bad}; the shots they explain "
              f"{int(union.sum())}, of the rewrite's failing {int((fail & union).sum())} of {int(fail.sum())}")
        if "--bitsim" in sys.argv:     # the same shots in qc/bitsim.py: does its value test see what kickmix does?
            from qc import bitsim
            ends = {x for p in assign for x in p[:2]}
            got = {}

            def hook(ix, nm, qs, mask, q):
                if ix in ends:
                    got[ix] = (q[qs[0]] & q[qs[1]] & mask).copy()

            qin, bin_ = D.legal_inputs(c, ns, 1)
            bitsim.run(c, qin, ns, hook=hook, seed=1, bits=bin_)
            agree = disagree = 0
            pos = defaultdict(int)
            for i, j, a, b, t, w in assign:
                k_i, k_j = pos[i], pos[j]
                pos[i] += 3
                pos[j] += 3
                dk = (vals[i][k_i] & vals[i][k_i + 1]) ^ (vals[j][k_j] & vals[j][k_j + 1])
                db = bitsim.unpack(got[i] ^ got[j], ns)
                same = bool((dk == db).all())
                agree += same
                disagree += not same
                if not same and disagree <= 5:
                    pk = bitsim.unpack(got[i], ns)
                    print(f"  bitsim against kickmix at {i}..{j}: kickmix changed on {np.flatnonzero(dk)[:6]}, "
                          f"bitsim on {np.flatnonzero(db)[:6]}; ab at i, kickmix {(vals[i][k_i] & vals[i][k_i + 1]).sum()}"
                          f" shots, bitsim {pk.sum()}")
            print(f"bitsim on the same shots: the change in ab agrees with kickmix on {agree} pairs, not on {disagree}")
        return
    if sys.argv[1] == "free":           # free IN.kmb [OUT.kmb]: the gates that need no Toffoli and no wire
        c = ir.Circuit.read(sys.argv[2])
        out, rows = free_gates(c)
        print(f"{sys.argv[2]}: sha {c.sha256()[:12]}, Toffoli-likes {c.toffoli_like():,}; free gates by class: {dict(out)}")
        for r in rows[:12]:
            print(f"  {r[0]}: {r[1]} CCX({r[2]}, {r[3]}, {r[4]})" + (f" via wire {r[5]}" if r[5] >= 0 else ""))
        if len(sys.argv) > 3 and sys.argv[3].endswith(".kmb") and rows:
            new = apply_free(c, rows)
            assert new.toffoli_like() == c.toffoli_like() - len(rows) and new.num_qubits == c.num_qubits
            new.write(sys.argv[3])
            print(f"{len(rows)} gates rewritten -> {sys.argv[3]}: sha {new.sha256()[:12]}, Toffoli-likes "
                  f"{new.toffoli_like():,}, qubits {new.num_qubits}")
        print(f"RESULT free: {len(rows)} unconditioned CCX gates need no Toffoli and no wire ({dict(out)})")
        return
    if sys.argv[1] == "products":       # products IN.kmb --assign FILE [--nshots N] [--random]
        # Pairs given from outside (i, j, a, b, t, w), read by value in qc/bitsim on the verifier's own shots, or
        # with --random on uniform register contents and masks (inputs no decoder contract covers: a pair equal
        # there is equal as a function, up to what a sample sees; a pair equal only on legal inputs changes there).
        # Per pair: the shots on which the two gates do not both run, on which the controls' product differs
        # between them, and on which the wire w is not zero at the first. A read on a sample, never a proof.
        import json
        from qc import bitsim, dqi_contract as D
        c = ir.Circuit.read(sys.argv[2])
        assign = [tuple(x) for x in json.loads(Path(arg("--assign", "")).read_text())]
        ns = arg("--nshots", 2048)
        if "--random" in sys.argv:
            g = np.random.default_rng(1)
            qin = {int(x) & 0x7FFFFFFF: g.integers(0, 2, ns).astype(bool)
                   for _, ids in c.registers for x in ids[ids >> 31 == 1]}
            bin_ = {int(x): g.integers(0, 2, ns).astype(bool) for _, ids in c.registers for x in ids[ids >> 31 == 0]}
        else:
            qin, bin_ = D.legal_inputs(c, ns, 1)
        want, got = defaultdict(list), {}
        for k, (i, j, *_) in enumerate(assign):
            want[i].append((k, 0))
            want[j].append((k, 1))

        def hook(ix, nm, qs, mask, q):
            for k, end in want.get(ix, ()):
                a, b, w = assign[k][2], assign[k][3], assign[k][5]
                got[(k, end)] = ((q[a] & q[b] & mask).copy(), mask.copy(), q[w].copy())

        bitsim.run(c, qin, ns, hook=hook, seed=1, bits=bin_, stop=max(x[1] for x in assign) + 1)
        nchanged = ndirty = nmask = 0
        for k, (i, j, a, b, t, w, *_) in enumerate(assign):
            (p0, m0, w0), (p1, m1, _) = got[(k, 0)], got[(k, 1)]
            dm = int(bitsim.unpack(m0 ^ m1, ns).sum())
            dp = int(bitsim.unpack(p0 ^ p1, ns).sum())
            dw = int(bitsim.unpack(w0, ns).sum())
            nchanged, ndirty, nmask = nchanged + bool(dp), ndirty + bool(dw), nmask + bool(dm)
            if dp or dw or dm:
                print(f"  {i}..{j} CCX({a}, {b}, {t}) w {w}: run on different shots {dm}, product differs on {dp}, "
                      f"w not zero on {dw}, of {ns}")
        print(f"RESULT products ({'uniform register contents' if '--random' in sys.argv else 'the verifier shots'}, "
              f"{ns} shots): {len(assign)} pairs; the product differs between the gates on {nchanged}, the wire is "
              f"not zero on {ndirty}, the gates run on different shots on {nmask}")
        return
    if sys.argv[1] == "bisect":         # bisect IN.kmb --task dqi --assign FILE [--nshots N] [--out OUT.kmb]
        import json
        from qc import dqi_contract
        c = ir.Circuit.read(sys.argv[2])
        af = Path(arg("--assign", ""))
        if af.is_file():
            assign = [tuple(x) for x in json.loads(af.read_text())]
        else:
            _, _, _, assign = find(c)
            af.write_text(json.dumps([list(map(int, x)) for x in assign]))
        print(f"{len(assign)} assigned pairs ({af})", flush=True)
        bad = bisect(c, assign, lambda x: dqi_contract.kick_errors(x, 2048, 1)[0],
                     log=lambda m: print(m, flush=True))
        for (i, j, a, b, t, w), e in bad:
            print(f"  failing: {i}..{j} CCX({a}, {b}, {t}) via wire {w}: {e} of 2048 shots")
        if "--out" in sys.argv:
            keep = [x for x in assign if x not in {p for p, _ in bad}]
            new = apply(c, keep)
            new.write(arg("--out", ""))
            print(f"{len(keep)} pairs kept -> {arg('--out', '')}: sha {new.sha256()[:12]}, Toffoli-likes "
                  f"{new.toffoli_like():,}")
        return
    if sys.argv[1] == "count":          # count IN.kmb [--retain] [--extra K,K,...]: what each number of wires serves
        c = ir.Circuit.read(sys.argv[2])
        for k in [int(x) for x in str(arg("--extra", "0")).split(",")]:
            out, _, rows, assign = find(c, extra=k, retain="--retain" in sys.argv, symclean="--symclean" in sys.argv,
                                        condsym="--condsym" in sys.argv, lin="--lin" in sys.argv)
            spans = sorted(r[1] - r[0] for r in rows if r[6] == "unconditioned")
            print(f"extra {k}: " + "; ".join(f"{a}: {b}" for a, b in sorted(out.items())))
            print(f"RESULT {'retain' if '--retain' in sys.argv else 'measure-out'} extra {k}: {len(assign)} served "
                  f"of {len(spans)} unconditioned pairs (median span {spans[len(spans) // 2] if spans else 0} ops)")
        return
    src, dst = sys.argv[1], sys.argv[2]
    c = ir.Circuit.read(src)
    extra = int(arg("--extra", 0))
    out, _, _, assign = find(c, extra=extra, retain="--retain" in sys.argv, symclean="--symclean" in sys.argv,
                                        condsym="--condsym" in sys.argv, lin="--lin" in sys.argv)
    for k, v in sorted(out.items()):
        print(f"  {k}: {v}")
    new = apply(c, assign)
    print(f"{src}: sha {c.sha256()[:12]}, Toffoli-likes {c.toffoli_like():,}, qubits {c.num_qubits}; "
          f"{len(assign)} measure-outs applied -> {dst}: sha {new.sha256()[:12]}, Toffoli-likes "
          f"{new.toffoli_like():,}, qubits {new.num_qubits}")
    assert new.num_qubits <= c.num_qubits + extra and new.toffoli_like() == c.toffoli_like() - len(assign)
    new.write(dst)


if __name__ == "__main__":
    main()
