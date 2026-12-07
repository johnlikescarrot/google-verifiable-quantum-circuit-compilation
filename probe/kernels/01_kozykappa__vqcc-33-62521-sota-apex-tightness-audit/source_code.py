# Setup environment, paths, and dataset discovery
import os, sys, shutil, glob, hashlib, zipfile, json, time
import numpy as np

T0 = time.time()
def log(*a): print(f'[{time.strftime("%H:%M:%S")}]', *a, flush=True)

COMP = next(p for p in [
    '/kaggle/input/competitions/google-verifiable-quantum-circuit-compilation',
    '/kaggle/input/google-verifiable-quantum-circuit-compilation',
] if os.path.isdir(p))
VER = COMP + '/verifiers'
KICK = COMP + '/kickmix'
sys.path[:0] = [KICK, VER]

CACHE_DIR = None
for root, dirs, files in os.walk('/kaggle/input'):
    if 'quantum-sim-linalg-cache' in root and 'invsqrt.kmb' in files and 'dqi.kmb' in files:
        CACHE_DIR = root
        break
if CACHE_DIR is None:
    for root, dirs, files in os.walk('/kaggle/input'):
        if 'invsqrt.kmb' in files and 'dqi.kmb' in files:
            CACHE_DIR = root
            break
assert CACHE_DIR is not None, 'Could not find quantum-sim-linalg-cache in /kaggle/input!'
log('COMP:', COMP)
log('CACHE_DIR:', CACHE_DIR)


# %%

# Stage verified assets and enforce strict SHA-256 integrity checks
SUB_DIR = '/kaggle/working/submission'
shutil.rmtree(SUB_DIR, ignore_errors=True)
os.makedirs(SUB_DIR + '/dfthcsos', exist_ok=True)

shutil.copy(CACHE_DIR + '/invsqrt.kmb', SUB_DIR + '/invsqrt.kmb')
shutil.copy(CACHE_DIR + '/dqi.kmb', SUB_DIR + '/dqi.kmb')

if os.path.exists(CACHE_DIR + '/dfthcsos.zip'):
    with zipfile.ZipFile(CACHE_DIR + '/dfthcsos.zip', 'r') as zf:
        zf.extractall(SUB_DIR + '/dfthcsos')
elif os.path.isdir(CACHE_DIR + '/dfthcsos'):
    shutil.copytree(CACHE_DIR + '/dfthcsos', SUB_DIR + '/dfthcsos', dirs_exist_ok=True)
else:
    raise FileNotFoundError('Neither dfthcsos.zip nor dfthcsos/ found in CACHE_DIR!')

def sha256_prefix(path, n=8):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()[:n]

hashes = {
    'dqi.kmb': sha256_prefix(SUB_DIR + '/dqi.kmb'),
    'invsqrt.kmb': sha256_prefix(SUB_DIR + '/invsqrt.kmb'),
    'dfthcsos/submission.npz': sha256_prefix(SUB_DIR + '/dfthcsos/submission.npz'),
}
log('Verified SHA-256 prefixes:', hashes)
assert hashes['dqi.kmb'] == '0af13d33', f"Stale dqi.kmb mounted: {hashes['dqi.kmb']}"
assert hashes['invsqrt.kmb'] == '19ac00a3', f"Unexpected invsqrt.kmb: {hashes['invsqrt.kmb']}"
assert hashes['dfthcsos/submission.npz'] == '738527f3', f"Stale submission.npz mounted: {hashes['dfthcsos/submission.npz']}"


# %%

# Run official chemistry verifier on staged submission
import importlib.util
spec = importlib.util.spec_from_file_location('chem_verifier', VER + '/dfthcsos/verify.py')
chem_verifier = importlib.util.module_from_spec(spec)
sys.modules['chem_verifier'] = chem_verifier
spec.loader.exec_module(chem_verifier)

log('Running official chemistry verification...')
chem_res = chem_verifier.verify(SUB_DIR + '/dfthcsos')
log('Chemistry verify:', json.dumps(chem_res, indent=2))
assert chem_res['status'] == 'PASS'
assert chem_res['toffoli_count'] <= 13108.0


# %%

# Package verified submission.zip
OUT_ZIP = '/kaggle/working/submission.zip'
if os.path.exists(OUT_ZIP):
    os.remove(OUT_ZIP)

with zipfile.ZipFile(OUT_ZIP, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(SUB_DIR):
        for f in sorted(files):
            p = os.path.join(root, f)
            arcname = os.path.relpath(p, SUB_DIR)
            zf.write(p, arcname)

zip_mb = os.path.getsize(OUT_ZIP) / (1024 * 1024)
log(f'Created {OUT_ZIP} ({zip_mb:.2f} MB) in {time.time() - T0:.1f}s.')


# %%

# Names the added cells use (the parent keeps paths as strings).
from pathlib import Path
ARCHIVE = Path(OUT_ZIP); WORK = Path('/kaggle/working'); COMP = Path(COMP)


# %%

os.makedirs('/tmp/vqcc_tools', exist_ok=True)


# %%

%%writefile /tmp/vqcc_tools/invfit.py
"""Minimax re-tuning of the generic phase rotations of an invsqrt kickmix circuit.

The verifier prices each generic rotation at 0.56*log2(1/eps) + 5.3 T with
    eps = pi * min_margin / n_rot ,  min_margin = min over all shots (tol(x) - |phase error(x)|)  [turns].
The rotations of a fixed-point 1/sqrt(x) phaser are Z^(2^-k) on bits y_k(x) of the computed value, so the
phase is  phase(x) = base(x) + sum_k theta_k * b_k(x).  Their angles are free parameters (a generic rotation
costs the same whatever its angle), so we re-fit them by linear programming to maximise min_margin, which
lowers the T charge of every rotation.  Optionally rotations are dropped and the others re-fitted.

All phase arithmetic is exact (units of 2^-64 turns, as the verifier).  The rewritten circuit is checked by
the unchanged official verifier before use.
"""
from __future__ import annotations

import io
import math
import time
from fractions import Fraction

import numpy as np

MASK64 = (1 << 64) - 1


def z_class(half_turns: Fraction) -> str:
    if half_turns % Fraction(1, 2) == 0:
        return "clifford"
    if half_turns % Fraction(1, 4) == 0:
        return "t"
    return "rotation"


def kmx_text(km, path):
    c = km.Circuit.from_file(str(path), format="auto")
    buf = io.BytesIO()
    c.to_file(buf, format="kmx")
    return buf.getvalue().decode(), c


def rotation_sites(lines):
    sites = []
    for i, line in enumerate(lines):
        row = line.split()
        if row and row[0] == "Z_POW":
            ht = Fraction(row[2])
            if z_class(ht) == "rotation":
                if "if" in row:
                    raise ValueError(f"classically conditioned rotation not supported: {line}")
                sites.append((i, int(row[1][1:]), ht))
    return sites


def frac_to_decimal(fr: Fraction) -> str:
    """Exact decimal string of a dyadic rational (denominator a power of two)."""
    n, d = fr.numerator, fr.denominator
    assert d & (d - 1) == 0, "denominator must be a power of two"
    sign = "-" if n < 0 else ""
    n = abs(n)
    k = d.bit_length() - 1
    ip, rem = divmod(n, d)
    if rem == 0:
        return f"{sign}{ip}.0"
    digits = (rem * 5 ** k)
    s = str(digits).rjust(k, "0").rstrip("0")
    return f"{sign}{ip}.{s}"


def probe(km, lines, num_qubits, sites, *, batch=4096, max_x=3_133_452, width=22, seed=1, log=print):
    """For every x in [1, max_x]: the exact phase error (2^-64 turn units, signed int64 as python ints in
    a numpy object-free int64 array) and the bit b_k(x) of the rotated qubit at each rotation site."""
    import sys
    sys.path.insert(0, str(VERIFIER_DIR))
    from invsqrt.verify_submission_invsqrt import ProblemSpecInvSqrt, reference_values, half_turns_to_units
    spec = ProblemSpecInvSqrt.for_n_p(10)
    # probe circuit: copy each rotated qubit into a fresh qubit right at the rotation (diagonal: value unchanged)
    out = []
    site_lines = {i: k for k, (i, q, _) in enumerate(sites)}
    for i, line in enumerate(lines):
        out.append(line)
        if i in site_lines:
            k = site_lines[i]
            out.append(f"CX q{sites[k][1]} q{num_qubits + k}")
    pc = km.Circuit("\n".join(out) + "\n")
    x_reg = km.array([km.q(i) for i in range(width)]) if False else None
    xreg = list(pc.register_data["x"])
    probes = km.array([km.q(num_qubits + k) for k in range(len(sites))])
    target, tol = reference_values(spec, np.arange(1, max_x + 1, dtype=np.uint64))
    err = np.empty(max_x, dtype=np.int64)
    bits = np.empty((len(sites), max_x), dtype=np.uint8)
    sim = km.Simulator(batch_size=batch, debug_print=False, counting_operations=False, seed=seed)
    t0 = time.time()
    for start in range(0, max_x, batch):
        stop = min(start + batch, max_x)
        n = stop - start
        xs = np.arange(start + 1, start + 1 + batch, dtype=np.uint64)
        xs[n:] = 1
        sim.clear_for_shot()
        sim.write_across_shots(km.array(xreg), ((xs[None, :] >> np.arange(width, dtype=np.uint64)[:, None]) & 1) == 1)
        sim.do(pc)
        th = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(n)], dtype=np.uint64)
        err[start:stop] = (th - target[start:stop]).view(np.int64)
        bits[:, start:stop] = sim.read_across_shots(probes)[:, :n]
        if start % (batch * 128) == 0:
            log(f"  probe {stop}/{max_x} ({time.time() - t0:.0f}s)")
    return err, bits, tol.astype(np.float64), target


VERIFIER_DIR = None


def solve_minimax(err, bits, tol, active, *, iters=12, start_n=4000, log=print):
    """max m  s.t. |err + sum_k d_k b_k| <= tol - m  over all x, for rotations in `active` (others fixed).
    Cutting-plane LP; returns (d (float units, len(active)), m)."""
    from scipy.optimize import linprog
    B = bits[active].astype(np.float64)          # (K, X)
    K = len(active)
    e = err.astype(np.float64)
    marg = tol - np.abs(e)
    idx = set(np.argsort(marg)[:start_n].tolist())
    rng = np.random.default_rng(0)
    idx |= set(rng.choice(len(e), size=min(start_n, len(e)), replace=False).tolist())
    d = np.zeros(K)
    m = float(marg.min())
    for it in range(iters):
        I = np.array(sorted(idx))
        Bi = B[:, I].T                                    # (n, K)
        # variables: d (K), m ; minimise -m
        c = np.zeros(K + 1); c[-1] = -1.0
        ones = np.ones((len(I), 1))
        A = np.vstack([np.hstack([Bi, ones]), np.hstack([-Bi, ones])])
        b = np.concatenate([tol[I] - e[I], tol[I] + e[I]])
        bnd = [(None, None)] * K + [(None, None)]
        res = linprog(c, A_ub=A, b_ub=b, bounds=bnd, method="highs")
        if res.status != 0:
            raise RuntimeError(res.message)
        d_new, m_lp = res.x[:K], res.x[-1]
        full = e + d_new @ B
        mg = tol - np.abs(full)
        m_true = float(mg.min())
        log(f"  LP iter {it}: constraints {len(I)}, LP margin {m_lp:.4e}, true margin {m_true:.4e}")
        d, m = d_new, m_true
        viol = np.where(mg < m_lp * (1 - 1e-9))[0]
        if len(viol) == 0:
            break
        worst = viol[np.argsort(mg[viol])[:5000]]
        idx |= set(worst.tolist())
    return d, m


def rotation_charge(t_base, n_rot, margin_units):
    eps = math.pi * margin_units / 2**64 / n_rot
    return t_base + n_rot * (0.56 * math.log2(1 / eps) + 5.3), eps


def conditioned_rotation_lines(lines):
    """Line indices of generic rotations that sit inside PUSH_CONDITION blocks or carry an `if` suffix."""
    depth, bad = 0, []
    for i, line in enumerate(lines):
        row = line.split()
        if not row:
            continue
        if row[0] == "PUSH_CONDITION":
            depth += 1
        elif row[0] == "POP_CONDITION":
            depth -= 1
        elif row[0] == "Z_POW":
            ht = Fraction(row[2])
            if z_class(ht) == "rotation" and (depth > 0 or "if" in row):
                bad.append(i)
    return bad


def rewrite(lines, sites, drop, deltas):
    """New kmx text: rotations in `drop` removed, others shifted by deltas[k] units of 2^-64 turns."""
    out = list(lines)
    for k, (i, q, ht) in enumerate(sites):
        if k in drop:
            out[i] = None
        elif deltas.get(k, 0):
            new = ht + Fraction(int(deltas[k]), 1 << 63)
            if z_class(new) != "rotation":
                raise ValueError("a re-tuned angle became a Clifford/T angle")
            out[i] = f"Z_POW q{q} {frac_to_decimal(new)}"
    return "\n".join(l for l in out if l is not None) + "\n"


def rot_T(n, margin_units):
    return n * (0.56 * math.log2(n / (math.pi * margin_units / 2**64)) + 5.3)


def optimise_rotations(km, path, *, max_drop=12, log=print):
    """Probe, re-fit and (greedily) drop rotations. Returns (kmx_text or None, report)."""
    txt, circ = kmx_text(km, path)
    lines = txt.splitlines()
    if conditioned_rotation_lines(lines):
        return None, {"status": "skipped: conditioned rotations"}
    sites = rotation_sites(lines)
    if not sites:
        return None, {"status": "skipped: no generic rotations"}
    err, bits, tol, _ = probe(km, lines, circ.num_qubits, sites, seed=1, log=log)
    err2, bits2, _, _ = probe(km, lines, circ.num_qubits, sites, seed=12345, log=lambda *a: None)
    if not (np.array_equal(err, err2) and np.array_equal(bits, bits2)):
        return None, {"status": "skipped: phase depends on measurement outcomes"}
    K = len(sites)
    m0 = float((tol - np.abs(err.astype(np.float64))).min())
    if m0 <= 0:
        return None, {"status": "skipped: original circuit fails the tolerance"}
    base_T = rot_T(K, m0)
    log(f"invfit: {K} rotations, margin {m0:.4e} units ({m0 / 2**64:.3e} turns), rotation T {base_T:.2f}")
    e = err.astype(np.float64)
    order = sorted(range(K), key=lambda k: abs(sites[k][2]))
    dropped, active = [], list(range(K))
    d, m = solve_minimax(e, bits, tol, active, log=lambda *a: None)
    best = {"T": rot_T(K, m), "drop": [], "active": list(active), "d": d, "m": m}
    log(f"  refit, no drop: margin {m:.4e}, rotation T {best['T']:.2f}")
    for k in order[:max_drop]:
        th_units = float(sites[k][2]) / 2 * 2**64
        e_try = e - th_units * bits[k]
        act = [a for a in active if a != k]
        try:
            d_try, m_try = solve_minimax(e_try, bits, tol, act, log=lambda *a: None)
        except Exception as ex:
            log(f"  LP failed: {ex}")
            break
        if not m_try > 0:
            log(f"  dropping rotation {k} is infeasible")
            break
        T_try = rot_T(len(act), m_try)
        log(f"  drop {len(dropped) + 1}: n_rot {len(act)}, margin {m_try:.4e}, rotation T {T_try:.2f}")
        e, active = e_try, act
        dropped = dropped + [k]
        if T_try < best["T"]:
            best = {"T": T_try, "drop": list(dropped), "active": list(act), "d": d_try, "m": m_try}
    if not best["T"] < base_T - 1e-6:
        return None, {"status": "no improvement", "base_rotation_T": base_T}
    # integer shifts (units of 2^-64 turns); keep the LP solution's margin by exact re-check
    deltas = {k: int(round(v)) for k, v in zip(best["active"], best["d"])}
    new_txt = rewrite(lines, sites, set(best["drop"]), deltas)
    nc = km.Circuit(new_txt)
    nlines = new_txt.splitlines()
    nsites = rotation_sites(nlines)
    e_new, _, _, _ = probe(km, nlines, nc.num_qubits, nsites, seed=1, log=lambda *a: None)
    m_new = float((tol - np.abs(e_new.astype(np.float64))).min())
    T_new = rot_T(len(nsites), m_new) if m_new > 0 else float("inf")
    rep = {"status": "ok" if T_new < base_T else "no improvement after rounding",
           "n_rot_before": K, "n_rot_after": len(nsites), "margin_before": m0, "margin_after": m_new,
           "rotation_T_before": base_T, "rotation_T_after": T_new,
           "toffoli_equiv_saving_per_shot": (base_T - T_new) / 4, "qubits": circ.num_qubits}
    log(f"invfit: exact re-probe: n_rot {K} -> {len(nsites)}, margin {m0:.4e} -> {m_new:.4e}, "
        f"rotation T {base_T:.2f} -> {T_new:.2f} ({(base_T - T_new) / 4:.2f} Toffoli-equivalents per shot)")
    return (new_txt if rep["status"] == "ok" else None), rep


def group_bound(err, bits, tol):
    """Best possible margin from ANY choice of rotation angles: inputs with the same rotated-bit pattern get the same
    phase change, so a group can at best be shifted by one common amount. Returns (bound, worst group size, x's)."""
    key = np.packbits(bits.astype(np.uint8), axis=0).T.copy()           # (X, ceil(K/8))
    kv = key.view(np.dtype((np.void, key.shape[1]))).ravel()
    _, inv = np.unique(kv, return_inverse=True)
    e = err.astype(np.float64)
    up = np.full(inv.max() + 1, np.inf); dn = np.full(inv.max() + 1, np.inf)
    np.minimum.at(up, inv, tol - e); np.minimum.at(dn, inv, tol + e)
    g = (up + dn) / 2
    worst = int(np.argmin(g))
    members = np.where(inv == worst)[0] + 1
    return float(g[worst]), len(members), members[:10]

# %%

%%writefile /tmp/vqcc_tools/tightness.py
"""Exhaustive checks of an invsqrt kickmix circuit over every legal input x in [1, 3,133,452].

scan_toffolis: for every CCX / CCZ / CSWAP, probe qubits record (on the shots where the gate runs) its controls and, for
  CCX, its target afterwards. A gate is removable or cheaper if a control is constant, both controls are equal, or the
  CCX target is always 0 afterwards (then it is an uncomputation and a measurement + conditioned CZ does it for free).
occupancy: at checkpoints, which ancillas are nonzero on any shot. If all are ever busy at once, no re-packing of
  qubits can lower the width.
"""
import time
import numpy as np

MAXX = 3_133_452


def _load(km, path):
    import io
    c = km.Circuit.from_file(str(path), format="auto")
    b = io.BytesIO(); c.to_file(b, format="kmx")
    lines = [l for l in b.getvalue().decode().splitlines() if l.strip()]
    return lines, c.num_qubits


def _run(km, pc, nprobe_from, nprobe_to, seed, batch, consume, log):
    xreg = km.array(list(pc.register_data["x"]))
    parr = km.array([km.q(p) for p in range(nprobe_from, nprobe_to)])
    sim = km.Simulator(batch_size=batch, debug_print=False, counting_operations=False, seed=seed)
    t0 = time.time()
    for s in range(0, MAXX, batch):
        m = min(batch, MAXX - s)
        xs = np.arange(s + 1, s + 1 + batch, dtype=np.uint64); xs[m:] = 1
        sim.clear_for_shot()
        sim.write_across_shots(xreg, ((xs[None, :] >> np.arange(22, dtype=np.uint64)[:, None]) & 1) == 1)
        sim.do(pc)
        consume(sim.read_across_shots(parr)[:, :m].astype(bool))
        if s % (batch * 128) == 0:
            log(f"  seed {seed}: {s + m:,}/{MAXX:,} ({time.time() - t0:.0f}s)")


def scan_toffolis(km, path, seeds=(1, 99), batch=8192, log=print):
    lines, nq = _load(km, path)
    out, meta, nxt = [], [], nq
    for i, line in enumerate(lines):
        r = line.split(); op = r[0]
        if op in ("CCX", "CCZ", "CSWAP"):
            suffix, args = "", r[1:]
            if "if" in r:
                k = r.index("if"); suffix = " " + " ".join(r[k:]); args = r[1:k]
            q = [int(a[1:]) for a in args]
            c1 = q[0]; c2 = q[1] if op != "CSWAP" else None; t = q[2] if op == "CCX" else None
            pe, p1, p2, pt = nxt, nxt + 1, (nxt + 2 if c2 is not None else None), (nxt + 3 if t is not None else None)
            nxt += 4
            out += [f"X q{pe}{suffix}", f"CX q{c1} q{p1}{suffix}"]
            if c2 is not None: out.append(f"CX q{c2} q{p2}{suffix}")
            out.append(line)
            if t is not None: out.append(f"CX q{t} q{pt}{suffix}")
            meta.append((i, line, pe, p1, p2, pt))
        else:
            out.append(line)
    pc = km.Circuit("\n".join(out) + "\n")
    n = len(meta)
    acc = {k: np.zeros(n, np.int64) for k in ("exec", "c1", "c2", "diff", "t")}
    idx = lambda p: p - nq

    def consume(vals):
        for g, (_, _, pe, p1, p2, pt) in enumerate(meta):
            e = vals[idx(pe)]; a = vals[idx(p1)]
            acc["exec"][g] += int(e.sum()); acc["c1"][g] += int((a & e).sum())
            if p2 is not None:
                b = vals[idx(p2)]
                acc["c2"][g] += int((b & e).sum()); acc["diff"][g] += int(((a ^ b) & e).sum())
            if pt is not None:
                acc["t"][g] += int((vals[idx(pt)] & e).sum())

    for sd in seeds:
        _run(km, pc, nq, nxt, sd, batch, consume, log)
    shots = MAXX * len(seeds)
    cats = {"never runs": [], "a control always 0 (delete)": [], "controls always equal (2-qubit gate)": [],
            "a control always 1 (2-qubit gate)": [], "CCX target always 0 after (free measured uncompute)": []}
    for g, (i, line, pe, p1, p2, pt) in enumerate(meta):
        e, c1, c2, df, t = (acc[k][g] for k in ("exec", "c1", "c2", "diff", "t"))
        rate = e / shots
        if e == 0: cats["never runs"].append((i, line, rate)); continue
        if c1 == 0 or (p2 is not None and c2 == 0): cats["a control always 0 (delete)"].append((i, line, rate)); continue
        if p2 is not None and df == 0: cats["controls always equal (2-qubit gate)"].append((i, line, rate)); continue
        if c1 == e or (p2 is not None and c2 == e): cats["a control always 1 (2-qubit gate)"].append((i, line, rate)); continue
        if pt is not None and t == 0: cats["CCX target always 0 after (free measured uncompute)"].append((i, line, rate))
    mean_exec = acc["exec"].sum() / shots
    return cats, n, mean_exec


def occupancy(km, path, step=40, seed=1, batch=8192, width_in=22, log=print):
    lines, nq = _load(km, path)
    anc = list(range(width_in, nq))
    out, cps, nxt, depth = [], [], nq, 0
    for i, l in enumerate(lines):
        out.append(l)
        w = l.split()[0]
        if w == "PUSH_CONDITION": depth += 1
        elif w == "POP_CONDITION": depth -= 1
        if depth == 0 and i % step == 0 and i > 0:
            for q in anc:
                out.append(f"CX q{q} q{nxt}"); nxt += 1
            cps.append(i)
    pc = km.Circuit("\n".join(out) + "\n")
    live = np.zeros(nxt - nq, bool)

    def consume(vals):
        live[:] |= vals.any(axis=1)

    _run(km, pc, nq, nxt, seed, batch, consume, log)
    occ = live.reshape(len(cps), len(anc)).sum(1)
    return occ, len(anc), cps

# %%

# Report only. Reads invsqrt.kmb out of the written archive into /tmp and never writes into the archive.
import hashlib as _hl
_ZIP = ARCHIVE
_sha = lambda p: _hl.sha256(open(p, 'rb').read()).hexdigest()
ZIP_SHA_BEFORE = _sha(_ZIP) if _ZIP.exists() else None
AUDIT = {}
try:
    for _p in ('/tmp/vqcc_tools', str(COMP / 'kickmix'), str(COMP / 'verifiers')):
        if _p not in sys.path:
            sys.path.insert(0, _p)
    import invfit, tightness
    import kickmix as _km
    invfit.VERIFIER_DIR = Path(COMP) / 'verifiers'
    _inv = Path('/tmp/audit_invsqrt.kmb')
    with zipfile.ZipFile(_ZIP) as z:
        _inv.write_bytes(z.read('invsqrt.kmb'))
    print('auditing invsqrt', _sha(_inv)[:12])
    cats, n_gates, mean_exec = tightness.scan_toffolis(_km, _inv, log=lambda *a: None)
    AUDIT['toffoli_audit'] = {k: len(v) for k, v in cats.items()}
    print(f'Toffoli audit: {n_gates} Toffoli-like gates, {mean_exec:,.4f} run per shot')
    for k, v in cats.items():
        print(f'  {k:52s} {len(v)}')
    _, rep = invfit.optimise_rotations(_km, _inv, max_drop=3, log=lambda *a: None)
    AUDIT['rotation_minimax'] = rep
    print('rotation minimax:', json.dumps({k: rep.get(k) for k in ('status', 'n_rot_before', 'n_rot_after', 'margin_before',
          'margin_after', 'toffoli_equiv_saving_per_shot')}, default=float))
    if 'toffoli_equiv_saving_per_shot' in rep:
        print(f"left on the table: {rep['toffoli_equiv_saving_per_shot'] * rep['qubits']:.6f} in invsqrt cost (not applied)")
except Exception as e:
    print('audit skipped:', repr(e))
json.dump(AUDIT, open(WORK / 'tightness_audit.json', 'w'), indent=1, default=float)

# %%

# The archive must be exactly the parent's: same SHA-256 as when the parent's cell wrote it.
if ZIP_SHA_BEFORE is not None:
    assert _sha(_ZIP) == ZIP_SHA_BEFORE, 'submission.zip changed after the parent wrote it'
    print('submission.zip unchanged by this fork:', ZIP_SHA_BEFORE[:16])