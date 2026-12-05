#!/usr/bin/env python3
"""Sampled, correlation-aware screen for redundant Toffoli-like gates in an invsqrt KMX (lead tool, WS).

Concrete bit-packed simulation of the basis part of the circuit over ALL inputs x = 1..3,133,452, with S independent random
HMR-outcome samples (each HMR draws an independent random bit per x per sample). Phase ops are ignored (they do not change basis
values). For every CCX / CCZ / CSWAP it records, over every (x, sample) where the gate is active (scope & guard):
  fire      : product of controls can be 1 (CCX/CCZ) / swap can change something (CSWAP)
  red[i]    : control i is redundant (whenever the other controls are 1, control i is 1)
  eqw[w]    : the control product equals live wire w (CCX -> CX w t; CCZ(a,b,c) with ab == w -> CZ w c)
  neqw[w]   : the control product equals NOT w
A gate with fire == 0, a redundant control or an equal wire on ALL samples is only a CANDIDATE: absence in samples is not a
proof. Candidates must be certified exactly (all inputs x all HMR outcomes) before any use.
usage: screen_redundant.py KMX SAMPLES SEED OUT.json
"""
import sys, re, json, time
import numpy as np

KMX, S, SEED, OUT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
COUNT = 3133452
NW = (COUNT + 63) // 64
QRE = re.compile(r'\bq(\d+)\b'); BRE = re.compile(r'\bb(\d+)\b')
lines = open(KMX).read().splitlines()
xs = np.arange(1, COUNT + 1, dtype=np.uint64)
MASK = np.full(NW, ~np.uint64(0)); tail = COUNT % 64
if tail: MASK[-1] = np.uint64((1 << tail) - 1)


def pack(bits):  # bool array len COUNT -> uint64 words
    b = np.packbits(bits.astype(np.uint8), bitorder='little')
    b = np.concatenate([b, np.zeros(NW * 8 - len(b), np.uint8)])
    return b.view(np.uint64).copy()


nq = 1 + max(int(q) for l in lines for q in QRE.findall(l.partition(' if ')[0]))
parsed = []
for i, l in enumerate(lines):
    body, sep, tok = l.partition(' if ')
    op = body.split(' ', 1)[0]
    parsed.append((i, op, [int(q) for q in QRE.findall(body)], BRE.findall(body), tok.strip() if sep else None))

gates = [(i, op, w) for i, op, w, _, _ in parsed if op in ('CCX', 'CCZ', 'CSWAP')]
gidx = {i: k for k, (i, _, _) in enumerate(gates)}
G = len(gates)
fire = np.zeros(G, bool); active_any = np.zeros(G, bool)
red = np.zeros((G, 3), bool)          # True = control i observed NON-redundant
eqw = np.ones((G, nq), bool)          # True = still equal to wire w on all observed active states
neqw = np.ones((G, nq), bool)
seen_active = np.zeros(G, bool)
gtaint = {}
pairfire = np.zeros((G, 3, 3), bool)
execcount = np.zeros(G, np.int64)
rng = np.random.default_rng(SEED)
t0 = time.time()
for s in range(S):
    V = np.zeros((nq, NW), np.uint64)
    for q in range(22):
        V[q] = pack(((xs >> np.uint64(q)) & np.uint64(1)).astype(bool))
    bits = {}; btaint = {}; wtaint = [False] * nq; ststack = []; staint = False
    scope_stack = []; scope = MASK.copy()
    zero = np.zeros(NW, np.uint64)
    for i, op, w, bs, tok in parsed:
        if tok is not None:
            neg = tok.startswith('!'); b = bits.get(tok.lstrip('!')[1:], zero)
            g = (~b & MASK) if neg else b
            act = scope & g; gt = staint or btaint.get(tok.lstrip('!')[1:], False)
        else:
            act = scope; gt = staint
        if op == 'PUSH_CONDITION':
            scope_stack.append(scope); ststack.append(staint); scope = act.copy(); staint = gt; continue
        if op == 'POP_CONDITION':
            scope = scope_stack.pop(); staint = ststack.pop(); continue
        if s == 0 and op in ('CCX', 'CCZ', 'CSWAP'):
            ctrl0 = w[:-1] if op == 'CCX' else (w if op == 'CCZ' else w)
            gtaint[gidx[i]] = (gt, [wtaint[q] for q in ctrl0])
        # taint propagation (structural)
        if op == 'X':
            for q in w: wtaint[q] = wtaint[q] or gt
        elif op == 'CX':
            wtaint[w[1]] = wtaint[w[1]] or wtaint[w[0]] or gt
        elif op in ('SWAP',):
            t = wtaint[w[0]] or wtaint[w[1]] or gt; wtaint[w[0]] = wtaint[w[1]] = t
        elif op == 'CSWAP':
            t = wtaint[w[0]] or wtaint[w[1]] or wtaint[w[2]] or gt; wtaint[w[1]] = wtaint[w[2]] = t
        elif op == 'CCX':
            wtaint[w[-1]] = wtaint[w[-1]] or gt or any(wtaint[q] for q in w[:-1])
        elif op in ('R', 'HMR'):
            for q in w: wtaint[q] = gt
            if op == 'HMR': btaint[bs[0]] = True
        elif op in ('BIT_STORE0', 'BIT_STORE1'):
            btaint[bs[0]] = btaint.get(bs[0], False) or gt
        elif op == 'BIT_INVERT':
            btaint[bs[0]] = btaint.get(bs[0], False) or gt
        if op == 'X':
            for q in w: V[q] ^= act
        elif op == 'CX':
            V[w[1]] ^= V[w[0]] & act
        elif op == 'SWAP':
            a, b2 = w; d = (V[a] ^ V[b2]) & act; V[a] ^= d; V[b2] ^= d
        elif op in ('CCX', 'CCZ', 'CSWAP'):
            k = gidx[i]
            if not act.any():
                continue
            seen_active[k] = True
            execcount[k] += int(np.unpackbits(act.view(np.uint8)).sum())
            if op == 'CSWAP':
                c, a, b2 = w; d = (V[a] ^ V[b2]) & V[c] & act
                if d.any(): fire[k] = True
                if ((V[a] ^ V[b2]) & ~V[c] & act).any(): red[k, 0] = True   # control needed (else SWAP)
                V[a] ^= d; V[b2] ^= d
                continue
            ctrl = w[:-1] if op == 'CCX' else w
            for (u, v) in ((0, 1), (0, 2), (1, 2)):
                if v < len(ctrl) and (V[ctrl[u]] & V[ctrl[v]] & MASK).any(): pairfire[k, u, v] = True
            P = act.copy()
            for q in ctrl: P &= V[q]
            if P.any(): fire[k] = True
            for ci, q in enumerate(ctrl):
                others = act.copy()
                for r in ctrl:
                    if r != q: others &= V[r]
                if (others & ~V[q]).any(): red[k, ci] = True
            if op == 'CCX':
                Pa = P  # product on active states
                for ww in range(nq):
                    if ww == w[-1]: eqw[k, ww] = neqw[k, ww] = False; continue
                    if eqw[k, ww] and ((Pa ^ V[ww]) & act).any(): eqw[k, ww] = False
                    if neqw[k, ww] and ((Pa ^ ~V[ww]) & act).any(): neqw[k, ww] = False
                V[w[-1]] ^= P
            else:  # CCZ: does any pair product equal a wire? (record only via eqw on first two controls' product)
                a, b2 = ctrl[0], ctrl[1]
                Pab = V[a] & V[b2]
                for ww in range(nq):
                    if ww in ctrl: eqw[k, ww] = neqw[k, ww] = False; continue
                    if eqw[k, ww] and ((Pab ^ V[ww]) & act).any(): eqw[k, ww] = False
                    if neqw[k, ww] and ((Pab ^ ~V[ww]) & act).any(): neqw[k, ww] = False
        elif op in ('R',):
            for q in w: V[q] &= ~act
        elif op == 'HMR':
            q = w[0]; V[q] &= ~act
            r = pack(rng.integers(0, 2, COUNT, dtype=np.uint8).astype(bool))
            bid = bs[0]; old = bits.get(bid, zero)
            bits[bid] = (old & ~act) | (r & act)
        elif op == 'BIT_STORE0':
            bid = bs[0]; bits[bid] = bits.get(bid, zero) & ~act
        elif op == 'BIT_STORE1':
            bid = bs[0]; bits[bid] = bits.get(bid, zero) | act
        elif op == 'BIT_INVERT':
            bid = bs[0]; bits[bid] = bits.get(bid, zero) ^ act
    print(f'sample {s+1}/{S} done {time.time()-t0:.0f}s', flush=True)

out = []
for k, (i, op, w) in enumerate(gates):
    rec = dict(line=i + 1, op=op, wires=w, active=bool(seen_active[k]), guard_tainted=gtaint.get(k, (None, None))[0],
               ctrl_tainted=gtaint.get(k, (None, None))[1])
    rec['mean_exec'] = float(execcount[k]) / (COUNT * S)
    rec['exact_by_enumeration'] = (rec['guard_tainted'] is False and rec['ctrl_tainted'] is not None
                                   and not any(rec['ctrl_tainted']))
    cands = []
    if not seen_active[k]: cands.append('never_active')
    elif not fire[k]: cands.append('never_fires')
    nctrl = 1 if op == 'CSWAP' else (len(w) - 1 if op == 'CCX' else len(w))
    for ci in range(nctrl):
        if seen_active[k] and fire[k] and not red[k, ci]: cands.append(f'redundant_ctrl_{w[ci] if op != "CSWAP" else w[0]}')
    if op in ('CCX', 'CCZ') and seen_active[k] and fire[k]:
        for ww in np.nonzero(eqw[k])[0]: cands.append(f'product_eq_q{ww}')
        for ww in np.nonzero(neqw[k])[0]: cands.append(f'product_eq_not_q{ww}')
    if op in ('CCX', 'CCZ'):
        nc = len(w) - 1 if op == 'CCX' else len(w)
        for (u, v) in ((0, 1), (0, 2), (1, 2)):
            if v < nc and not pairfire[k, u, v]:
                cands.append(f'pair_q{w[u]}_q{w[v]}_never_both_1_any_scope')
    if cands:
        rec['candidates'] = cands; out.append(rec)
json.dump(dict(kmx=KMX, samples=S, seed=SEED, gates=G, candidates=out), open(OUT, 'w'), indent=1)
print('gates', G, 'candidate gates', len(out))
for r in out[:80]: print(r)
