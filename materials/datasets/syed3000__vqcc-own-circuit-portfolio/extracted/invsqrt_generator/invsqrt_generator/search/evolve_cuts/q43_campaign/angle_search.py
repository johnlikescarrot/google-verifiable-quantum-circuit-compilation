"""Search physical phase predicates and price them using the worst absolute slack."""
import hashlib
import json
import sys
import warnings
from fractions import Fraction
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.optimize import OptimizeWarning, linprog

from phase_data import BATCH, CUTS, GAUGE, HERE, J, N, PARENT, snapshot
from final_fit import angle_text, km

warnings.filterwarnings('ignore', category=OptimizeWarning)
S = 1 << 25
U = 1 << 27
BASE_WEIGHT = J['new_rotation']['angle_units'] / S
RNG = np.random.default_rng(79281)


def bits(words, mask):
    return (np.bitwise_count(words & np.uint64(mask)) & 1).astype(np.int8)


def solve(rows, error, tolerance):
    n, d = rows.shape
    A = np.empty((2*n, d+1))
    A[:n, :-1] = rows
    A[n:, :-1] = -rows
    A[:, -1] = 1
    cost = np.zeros(d+1)
    cost[-1] = -1
    ans = linprog(cost, A_ub=A, b_ub=np.r_[tolerance-error, tolerance+error],
                  bounds=[(-8., 8.)]*d+[(None, None)], method='highs', options={'threads': 1})
    if not ans.success:
        raise ValueError(ans.message)
    signed_dual = ans.ineqlin.marginals[:n] - ans.ineqlin.marginals[n:]
    return ans.x[:-1], ans.x[-1], signed_dual


def worst_indices(slack, n):
    return np.argpartition(slack, n)[:n]


def port_checks():
    ix = np.unique(np.r_[np.arange(1, 200), RNG.integers(1, N, 9000)])
    lines = PARENT.read_text().splitlines()
    rho = {}
    for cut in CUTS:
        ref = np.load(HERE/f'port{cut}.npy', mmap_mode='r')[ix-1]
        sim = km.Simulator(len(ix), seed=123847)
        qs = [km.q(i) for i in range(43)]
        sim.write_across_shots(qs, ((ix[None, :] >> np.arange(43)[:, None]) & 1).astype(bool))
        if cut:
            sim.do(km.Circuit('\n'.join(lines[:cut])))
        test = snapshot(sim, qs)
        diff = int(np.bitwise_or.reduce(ref ^ test))
        varies = int(np.bitwise_or.reduce(ref ^ ref[0]))
        rho[cut] = [j for j in range(43) if ((varies & ~diff) >> j) & 1]
    return rho


def fit_parity(rows, labels, weights, allowed):
    """Interpolate the highest priority labelled words over GF(2), with affine bias."""
    available = sum(1 << q for q in allowed) | (1 << 43)
    basis = {}
    for j in np.argsort(-weights):
        word = (int(rows[j]) | (1 << 43)) & available
        label = int(labels[j])
        while word:
            i = word.bit_length()-1
            if i not in basis:
                basis[i] = (word, label)
                break
            b, c = basis[i]
            word ^= b
            label ^= c
    mask = 0
    for i, (word, label) in sorted(basis.items()):
        if ((mask & word).bit_count() & 1) != label:
            mask |= 1 << i
    return mask


def read_features():
    F = np.load(HERE/'features.npy', mmap_mode='r')
    err = np.load(HERE/'errors.npy', mmap_mode='r')
    tol = 8192/np.sqrt(np.arange(1, N+1, dtype=float))
    return F, err, tol


def predicate(port, mask, indices=None):
    w = port if indices is None else port[indices]
    return bits(w, mask & ((1 << 43)-1)) ^ ((mask >> 43) & 1)


def dot_all(F, dx):
    result = np.empty(len(F))
    for off in range(0, len(F), 32768):
        sl = slice(off, off+32768)
        result[sl] = F[sl] @ dx
    return result


def exact(F, err, tol, pred, base, initial, max_rounds=25):
    idx = np.unique(initial)
    for i in range(max_rounds):
        rows = np.column_stack((F[idx, :base], pred[idx]))
        dx, upper, dual = solve(rows, err[idx], tol[idx])
        delta = np.rint(dx*S).astype(np.int64)
        dx = delta / S
        # The sampled LP places an upper bound on the global margin.
        if upper < 0.205 and base == 33:
            return None, upper
        slack = tol - np.abs(err + dot_all(F[:, :base], dx[:-1]) + pred*dx[-1])
        k = int(np.argmin(slack))
        lo = float(slack[k])
        if upper-lo <= 2e-6:
            return dict(min_margin64=lo*U, x_min=k+1, deltas=delta.tolist(),
                        constraints=len(idx), iterations=i+1, input_count=N), upper
        idx = np.union1d(idx, worst_indices(slack, 65))
    return None, upper


def emit(candidate, out):
    old = {}
    for j in range(1, 34):
        sign = -1 if j in GAUGE else 1
        val = Fraction(J['angles_units'][j]*sign, 1 << 61) % 2
        old[val] = (j-1, sign)
    lo_angle = Fraction(J['new_rotation']['angle_units'], 1 << 61) % 2
    lines = PARENT.read_text().splitlines()
    deltas = candidate['deltas']
    extra = candidate['base'] == 34
    seen = set()
    for i in range(8518,9371):
        fields = lines[i].split()
        if fields[0] != 'Z_POW':
            continue
        val = Fraction(fields[2]) % 2
        if val == lo_angle and not extra:
            lines[i] = ''
            seen.add('small')
        elif val in old or val == lo_angle:
            j, sign = old[val] if val in old else (33, 1)
            exp = (val + Fraction(deltas[j]*sign, 1 << 61)) % 2
            fields[2] = angle_text(exp)
            lines[i] = ' '.join(fields)
            seen.add(j)
    if len(seen) != 34:
        raise ValueError(seen)
    mask = candidate['mask']
    pins = [i for i in range(43) if mask >> i & 1]
    if not pins:
        raise ValueError('constant-only gadget')
    target = pins[0]
    frame = [f'CX q{p} q{target}' for p in pins[1:]]
    if mask >> 43:
        frame.append(f'X q{target}')
    angle = angle_text(Fraction(deltas[-1], 1 << 61) % 2)
    added = frame + [f'Z_POW q{target} {angle}'] + list(reversed(frame))
    pos = candidate['cut']
    lines[pos:pos] = added
    out.mkdir(exist_ok=True)
    circuit = '\n'.join(s for s in lines if s)+'\n'
    (out/'invsqrt.kmx').write_text(circuit)
    c = km.Circuit(circuit)
    c.to_file(str(out/'invsqrt.kmb'), format='kmb')
    candidate['width'] = c.num_qubits
    candidate['sha256'] = hashlib.sha256((out/'invsqrt.kmb').read_bytes()).hexdigest()
    (out/'build.json').write_text(json.dumps(candidate, indent=2)+'\n')


def run(base):
    F, err, tol = read_features()
    ports = {k: np.load(HERE/f'port{k}.npy', mmap_mode='r') for k in CUTS}
    allowed = port_checks()
    (HERE/'deterministic_pins.json').write_text(json.dumps(allowed,indent=2))
    center = err if base == 34 else err - BASE_WEIGHT*F[:, 33]
    ix = np.unique(np.r_[worst_indices(tol - np.abs(err), 1700),
                         worst_indices(tol - np.abs(center), 2000),RNG.integers(0,N,512)])
    for _ in range(15):
        dx, m, _ = solve(F[ix, :base], center[ix], tol[ix])
        slack = tol - np.abs(center + dot_all(F[:, :base], dx))
        if m - float(slack.min()) < 1e-6:
            break
        ix = np.union1d(ix, worst_indices(slack, 75))
    print('base',base,'fitted margin',float(slack.min())*U,'active pool',len(ix),flush=True)
    near = np.unique(np.r_[worst_indices(slack, 350), worst_indices(tol-np.abs(err), 300)])
    # Screen with a small LP before asking for a domain-wide separating input.
    for _ in range(5):
        dx, m, du = solve(F[near, :base], center[near], tol[near])
        violation = tol[ix] - abs(center[ix] + F[ix, :base] @ dx)
        if m-float(violation.min()) < 1e-6:
            break
        near = np.union1d(near, ix[worst_indices(violation, 50)])
    w = np.abs(du)
    use = w > 1e-10
    support = near[use]
    ws = w[use]
    labels = du[use] > 0
    print('support',len(support),'fit bound',m*U,flush=True)
    candidates = []
    for cut, port in ports.items():
        pin = allowed[cut]
        rows = port[support]
        proposed = {sum(1 << q for q in comb) for d in (1,2,3) for comb in combinations(pin,d)}
        # Interpolate high-weight critical constraints with many random row orders.
        for _ in range(1100):
            weight = ws * RNG.exponential(1, len(ws))
            mask = fit_parity(rows, labels, weight, pin)
            if mask & ((1 << 43)-1): proposed.add(mask)
        # A correlation bound shortlists columns with nonzero LP reduced cost.
        app = []
        for mask in sorted(proposed):
            score = float(np.dot(du[use], predicate(rows, mask)))
            app.extend([(abs(score),mask), (abs(du[use].sum()-score),mask ^ (1 << 43))])
        # Different masks can induce the same column on the current support.
        # Preserve several from each such equivalence class.
        same = {}
        chosen = []
        for _, mask in sorted(app,reverse=True):
            sig = np.packbits(predicate(rows,mask)).tobytes()
            cnt = same.get(sig,0)
            if cnt >= 14:continue
            same[sig] = cnt+1
            chosen.append(mask)
            if len(chosen)>=95:break
        # Keep the best simple parities, which often generalize beyond the LP support.
        simple = [mask for _,mask in sorted(app,reverse=True) if (mask & ((1<<43)-1)).bit_count()<=2][:22]
        for mask in set(chosen+simple):
            col = predicate(port,mask,near)
            r = np.column_stack((F[near, :base], col))
            _, upper, _ = solve(r, center[near], tol[near])
            candidates.append((upper,cut,mask))
        print('cut',cut,'columns',len(proposed),'best-panel',max(u for u,c,m0 in candidates if c==cut)*U,flush=True)
    best = 0.
    ledger = []
    for upper,cut,mask in sorted(candidates,reverse=True)[:100]:
        if upper*U < max(28_660_500,best):break
        pred = predicate(ports[cut],mask)
        result, bound = exact(F,center,tol,pred,base,ix)
        ledger.append([cut,mask,result and result['min_margin64'],bound*U])
        if result and result['min_margin64'] > best:
            best = result['min_margin64']
            result.update(base=base, cut=cut,mask=mask, parent='7a4e3d7b')
            out=HERE/f'angles{base}_{round(best)}'
            emit(result,out)
            print('best complete numeric',out.name,best,'at',cut,flush=True)
    (HERE/f'angle_ledger{base}.json').write_text(json.dumps(ledger,indent=1)+'\n')


if __name__ == '__main__':
    run(int(sys.argv[1]) if len(sys.argv)>1 else 33)
