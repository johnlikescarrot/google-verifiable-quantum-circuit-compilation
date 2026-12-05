"""Exact Toffoli-pair cancellation scan on a kmx dump.
Finds pairs of identical CCX/CCZ (same controls, target, classical condition) that can be commuted adjacent
using only sound commutation rules, i.e. CCX(a,b->t) commutes with: any op that only uses a,b as Z-type/controls,
any X-type write on t whose controls avoid t, any op disjoint from {a,b,t}.  CCZ(a,b,c) commutes with any op that
uses a,b,c only diagonally / as controls.  Reports candidate pairs (each would save 2 Toffoli-like gates).
usage: cancel_scan.py KMX [start_line end_line]"""
import sys, collections
path = sys.argv[1]
lo = int(sys.argv[2]) if len(sys.argv) > 2 else 0
hi = int(sys.argv[3]) if len(sys.argv) > 3 else 1 << 62
xw = collections.Counter(); zu = collections.Counter(); hard = collections.Counter(); bv = collections.Counter()
pend = {}   # key -> (line, snapshot)
found = []
cond = []   # stack of condition bits
n = 0
def qi(t): return int(t[1:])
for ln, line in enumerate(open(path), 1):
    if ln < lo: continue
    if ln > hi: break
    p = line.split()
    if not p: continue
    op = p[0]
    c = None
    if 'if' in p:
        i = p.index('if'); c = p[i + 1]; p = p[:i]
    if op == 'PUSH_CONDITION':
        cond.append(c); continue
    if op == 'POP_CONDITION':
        cond.pop(); continue
    if op in ('INFO_TAG', 'REGISTER', 'APPEND_TO_REGISTER', 'NEG'): continue
    if op in ('BIT_STORE0', 'BIT_STORE1', 'BIT_INVERT'):
        bv[p[1]] += 1; continue
    allc = tuple(cond) + ((c,) if c else ())
    if op == 'CX':
        a, t = qi(p[1]), qi(p[2]); zu[a] += 1; xw[t] += 1
    elif op == 'CZ':
        a, t = qi(p[1]), qi(p[2]); zu[a] += 1; zu[t] += 1
    elif op == 'Z':
        zu[qi(p[1])] += 1
    elif op == 'X':
        xw[qi(p[1])] += 1
    elif op in ('CCX', 'CCZ'):
        a, b2, t = qi(p[1]), qi(p[2]), qi(p[3])
        if op == 'CCX': a, b2 = min(a, b2), max(a, b2)
        else: a, b2, t = sorted((a, b2, t))
        if op == 'CCX':
            key = ('X', frozenset((a, b2)), t, allc)
            snap_now = (xw[a], xw[b2], hard[a], hard[b2], hard[t], zu[t], tuple(bv[x] for x in allc))
        else:
            key = ('Z', frozenset((a, b2, t)), None, allc)
            snap_now = (xw[a], xw[b2], xw[t], hard[a], hard[b2], hard[t], tuple(bv[x] for x in allc))
        old = pend.get(key)
        if old is not None and old[1] == snap_now:
            found.append((old[0], ln, line.strip())); del pend[key]
        else:
            pend[key] = (ln, None)
        if op == 'CCX':
            zu[a] += 1; zu[b2] += 1; xw[t] += 1
            pend[key] = (pend[key][0], (xw[a], xw[b2], hard[a], hard[b2], hard[t], zu[t], tuple(bv[x] for x in allc))) if key in pend else None
        else:
            zu[a] += 1; zu[b2] += 1; zu[t] += 1
            if key in pend: pend[key] = (pend[key][0], (xw[a], xw[b2], xw[t], hard[a], hard[b2], hard[t], tuple(bv[x] for x in allc)))
        if key in pend and pend[key] is None: del pend[key]
        n += 1
    elif op in ('SWAP', 'CSWAP', 'R', 'HMR'):
        for tok in p[1:]:
            if tok[0] == 'q': hard[qi(tok)] += 1
            elif tok[0] == 'b': bv[tok] += 1
    else:
        print('unknown op', ln, line.strip()); 
        for tok in p[1:]:
            if tok[0] == 'q': hard[qi(tok)] += 1
print('toffoli-like scanned', n, 'cancellable pairs', len(found))
for f in found[:50]: print(f)
