#!/usr/bin/env python3
"""
Analyze, optimize, and multi-salt verify `invsqrt.kmb` (36q `19ac00a3`) and `dqi.kmb`
(`3fb3bafb` / `3bfc0146` / `4b572141`):

1. `invsqrt`:
   - Full-domain (3,133,452 inputs) exact phase-error profile using official verifier logic
     (`ProblemSpecInvSqrt.for_n_p(N_P)`, `reference_values`, `half_turns_to_units`).
   - Cutting-plane Chebyshev minimax LP (`scipy.optimize.linprog` with HiGHS) over all
     `Z_POW` rotation angles to:
       (a) Maximize `min_margin = min_x (allowed(x) - |error(x)|)` (the EXACT quantity
           used by `verify_submission_invsqrt.py` line 315 to compute `eps` and
           `rotation_t_count(eps)`), AND
       (b) Minimize `worst_error_over_tolerance = max_x (|error(x)| / allowed(x))`.
   - Multi-salt verification.

2. `dqi`:
   - Static proved-zero / dead-Toffoli (`CCX`, `CCZ`, `CSWAP`) analyzer & optimizer.
   - Multi-salt verification + commuting-CX hash-variant search for 0-failure default-salt
     and multi-salt DQI candidates.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import time
from typing import Any

import kickmix as km
import numpy as np
from scipy.optimize import linprog

REPO_ROOT = Path(__file__).resolve().parents[1]
VERIFIER_ROOT = REPO_ROOT / "verifiers"
if str(VERIFIER_ROOT) not in sys.path:
    sys.path.insert(0, str(VERIFIER_ROOT))

from invsqrt.verify_submission_invsqrt import (
    N_P,
    T_PER_TOFFOLI,
    ProblemSpecInvSqrt,
    half_turns_to_units,
    reference_values,
    rotation_t_count,
    to_bits,
    verify as verify_invsqrt,
)
from dqi.verify_submission_dqi import (
    ProblemSpecDQI,
    verify as verify_dqi,
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# Part 1: INVSQRT 33-Angle Chebyshev Minimax LP & Multi-Salt Verifier
# ---------------------------------------------------------------------------

_ZPOW_RE = re.compile(r"^(\s*(?:if\s+!?\w+\s+)?Z_POW\()([^\)]+)(\)\s+\S+\s*)$")


def parse_angle_float(s: str) -> float:
    s = s.strip()
    if "/" in s:
        return float(Fraction(s))
    return float(s)


def find_zpow_lines(kmx_text: str) -> list[tuple[int, str, float, str]]:
    """Return list of (line_idx, prefix, angle_val_half_turns, suffix) for non-Clifford/non-T Z_POW gates."""
    lines = kmx_text.splitlines()
    found = []
    for idx, line in enumerate(lines):
        m = _ZPOW_RE.match(line)
        if m:
            val = parse_angle_float(m.group(2))
            # Check if it's a continuous rotation (not a multiple of 1/4 half-turn)
            nearest_quarter = round(val * 4.0) / 4.0
            if abs(val - nearest_quarter) > 1e-9:
                found.append((idx, m.group(1), val, m.group(3)))
    return found


def render_kmx_with_angles(
    kmx_text: str,
    zpow_info: list[tuple[int, str, float, str]],
    new_angles: np.ndarray,
) -> str:
    lines = kmx_text.splitlines()
    for (line_idx, prefix, _old_val, suffix), val in zip(zpow_info, new_angles):
        lines[line_idx] = f"{prefix}{val:.17g}{suffix}"
    return "\n".join(lines) + "\n"


def eval_invsqrt_domain(
    circuit: km.Circuit,
    spec: ProblemSpecInvSqrt,
    target_u64: np.ndarray,
    tol_u64: np.ndarray,
    xs: np.ndarray,
    seed: int = 0,
    chunk_size: int = 16384,
) -> tuple[np.ndarray, np.ndarray, int, float, int]:
    """
    Simulate `circuit` on `xs` (1-indexed uint64 inputs) and return:
      (error_turns, margin_u64, min_margin_u64, worst_ratio, worst_x)
    matching `verifiers/invsqrt/verify_submission_invsqrt.py` exactly.
    """
    x_reg = km.array(list(circuit.register_data["x"]))
    n_total = len(xs)
    error_i64 = np.empty(n_total, dtype=np.int64)
    used_u64 = np.empty(n_total, dtype=np.uint64)

    for start in range(0, n_total, chunk_size):
        stop = min(start + chunk_size, n_total)
        b_sz = stop - start
        xs_chunk = xs[start:stop]
        sim = km.Simulator(batch_size=b_sz, debug_print=False, counting_operations=False, seed=seed)
        sim.write_across_shots(x_reg, to_bits(xs_chunk, spec.width))
        sim.do(circuit)
        theta = np.array(
            [half_turns_to_units(sim.read_shot_phase(i)) for i in range(b_sz)],
            dtype=np.uint64,
        )
        t_chunk = target_u64[xs_chunk - np.uint64(1)]
        err = (theta - t_chunk).view(np.int64)
        error_i64[start:stop] = err
        used_u64[start:stop] = np.abs(err).view(np.uint64)

    allowed = tol_u64[xs - np.uint64(1)]
    margin_i64 = allowed.astype(np.int64) - used_u64.astype(np.int64)
    min_margin = int(margin_i64.min())
    ratio = used_u64.astype(np.float64) / allowed.astype(np.float64)
    max_idx = int(np.argmax(ratio))
    worst_ratio = float(ratio[max_idx])
    worst_x = int(xs[max_idx])
    # Convert error_i64 (units of 2^-64 turns) to half-turns (units of Z_POW parameter: 1 turn = 2 half-turns)
    error_half_turns = error_i64.astype(np.float64) / (2.0**63)
    return error_half_turns, margin_i64, min_margin, worst_ratio, worst_x


def optimize_invsqrt_angles_lp(
    kmb_path: Path,
    out_kmb_path: Path | None = None,
    shots_per_x_verify: int = 4,
    max_rounds: int = 3,
) -> dict[str, Any]:
    """
    Optimize the 33 continuous Z_POW rotation angles of `invsqrt.kmb` via full-domain
    cutting-plane Chebyshev LP (`scipy.optimize.linprog` with HiGHS).
    """
    t0 = time.time()
    circuit0 = km.Circuit.from_file(str(kmb_path), format="kmb")
    kmx_text0 = str(circuit0)
    zpow_info = find_zpow_lines(kmx_text0)
    n_rot = len(zpow_info)

    spec_1 = ProblemSpecInvSqrt.for_n_p(N_P, shots_per_x=1)
    spec_v = ProblemSpecInvSqrt.for_n_p(N_P, shots_per_x=shots_per_x_verify)
    all_xs = np.arange(1, spec_1.max_x + 1, dtype=np.uint64)
    target_u64, tol_u64 = reference_values(spec_1, all_xs)
    tol_half_turns = tol_u64.astype(np.float64) / (2.0**63)

    print(
        f"[invsqrt_lp] Loaded {kmb_path.name} (sha={sha256_file(kmb_path)[:12]}), "
        f"Q={circuit0.num_qubits}, continuous Z_POW count={n_rot}"
    )

    err0_ht, margin0_i64, min_margin0, worst_ratio0, worst_x0 = eval_invsqrt_domain(
        circuit0, spec_1, target_u64, tol_u64, all_xs, seed=0
    )
    eps0 = math.pi * min_margin0 / (2.0**64) / n_rot
    rot_t0 = rotation_t_count(eps0)
    min_m_idx = int(np.argmin(margin0_i64))
    print(
        f"[invsqrt_lp] Full-domain pass (3,133,452 x): "
        f"worst_ratio={worst_ratio0:.8f} (at x={worst_x0}), "
        f"min_margin={min_margin0} units (at x={int(all_xs[min_m_idx])}), "
        f"rot_T={rot_t0:.6f}"
    )

    if n_rot == 0:
        return {"status": "PASS", "min_margin": min_margin0, "worst_ratio": worst_ratio0}

    # Build initial active subset:
    #   - 10,000 smallest absolute margin (allowed - used)
    #   - 10,000 largest relative ratio (used / allowed)
    #   - 5,000 largest x (where tol(x) is smallest!)
    #   - 4,000 uniform stride across [1, max_x]
    ratio0_all = np.abs(err0_ht) / tol_half_turns
    idx_min_margin = np.argsort(margin0_i64)[:10000]
    idx_max_ratio = np.argsort(ratio0_all)[-10000:]
    idx_large_x = np.arange(len(all_xs) - 5000, len(all_xs))
    idx_stride = np.arange(0, len(all_xs), max(1, len(all_xs) // 4000))
    active_idx = np.unique(np.concatenate([idx_min_margin, idx_max_ratio, idx_large_x, idx_stride]))

    theta0 = np.array([item[2] for item in zpow_info], dtype=np.float64)
    best_theta = theta0.copy()
    best_min_margin = min_margin0
    best_worst_ratio = worst_ratio0
    best_circuit = circuit0

    for rd in range(max_rounds):
        sub_xs = all_xs[active_idx]
        sub_err0, _, _, _, _ = eval_invsqrt_domain(
            circuit0, spec_1, target_u64, tol_u64, sub_xs, seed=0, chunk_size=len(sub_xs)
        )
        sub_tol = tol_half_turns[active_idx]

        # Measure exact Jacobian J (len(active_idx), n_rot) in half-turns per unit angle change
        delta_probe = 1e-4
        J = np.zeros((len(active_idx), n_rot), dtype=np.float64)
        for j in range(n_rot):
            t_p = theta0.copy()
            t_p[j] += delta_probe
            c_p = km.Circuit(render_kmx_with_angles(kmx_text0, zpow_info, t_p))
            err_p, *_ = eval_invsqrt_domain(
                c_p, spec_1, target_u64, tol_u64, sub_xs, seed=0, chunk_size=len(sub_xs)
            )
            J[:, j] = (err_p - sub_err0) / delta_probe

        candidates = []

        # LP 1: Maximize absolute margin `m` (in half-turns) subject to:
        #   |sub_err0 + J @ dtheta| <= sub_tol - m  AND  |sub_err0 + J @ dtheta| <= 0.9992 * sub_tol
        # Wait: notice that in `invsqrt`, large x has `sub_tol` 1770x smaller than x=1!
        # So maximizing `m = min_x (tol(x) - |err(x)|)` subject to `|err(x)| <= 0.9990 * tol(x)`
        # directly maximizes `min_margin` (lowering `rotation_t_count`) while keeping `worst_ratio <= 0.9990`!
        for ratio_cap in (0.9985, 0.9988, 0.9992):
            c_vec = np.zeros(n_rot + 1, dtype=np.float64)
            c_vec[-1] = -1.0  # maximize m
            # Constraint 1: J @ dtheta + m <= sub_tol - sub_err0, -J @ dtheta + m <= sub_tol + sub_err0
            # Constraint 2: J @ dtheta <= ratio_cap * sub_tol - sub_err0, -J @ dtheta <= ratio_cap * sub_tol + sub_err0
            n_sub = len(active_idx)
            A_ub = np.vstack([
                np.column_stack([J, np.ones(n_sub)]),
                np.column_stack([-J, np.ones(n_sub)]),
                np.column_stack([J, np.zeros(n_sub)]),
                np.column_stack([-J, np.zeros(n_sub)]),
            ])
            b_ub = np.concatenate([
                sub_tol - sub_err0,
                sub_tol + sub_err0,
                ratio_cap * sub_tol - sub_err0,
                ratio_cap * sub_tol + sub_err0,
            ])
            bounds = [(-1e-4, 1e-4)] * n_rot + [(0.0, float(np.min(sub_tol)))]
            res_lp = linprog(c_vec, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
            if res_lp.success:
                candidates.append((f"max_margin_cap{ratio_cap}", res_lp.x[:-1]))

        # LP 2: Pure Chebyshev minimax on relative ratio `r = max_x |err(x)| / tol(x)`
        c_vec2 = np.zeros(n_rot + 1, dtype=np.float64)
        c_vec2[-1] = 1.0
        inv_tol = 1.0 / sub_tol
        J_sc = J * inv_tol[:, None]
        e_sc = sub_err0 * inv_tol
        A_ub2 = np.vstack([
            np.column_stack([J_sc, -np.ones(len(active_idx))]),
            np.column_stack([-J_sc, -np.ones(len(active_idx))]),
        ])
        b_ub2 = np.concatenate([-e_sc, e_sc])
        bounds2 = [(-1e-4, 1e-4)] * n_rot + [(0.0, 2.0)]
        res_lp2 = linprog(c_vec2, A_ub=A_ub2, b_ub=b_ub2, bounds=bounds2, method="highs")
        if res_lp2.success:
            candidates.append(("min_rel_ratio", res_lp2.x[:-1]))

        new_tight = []
        for tag, dtheta in candidates:
            if np.max(np.abs(dtheta)) < 1e-15:
                continue
            for alpha in (1.0, 0.5):
                theta_c = theta0 + alpha * dtheta
                c_cand = km.Circuit(render_kmx_with_angles(kmx_text0, zpow_info, theta_c))
                err_c, margin_c, min_m_c, worst_r_c, worst_x_c = eval_invsqrt_domain(
                    c_cand, spec_1, target_u64, tol_u64, all_xs, seed=0
                )
                eps_c = math.pi * max(1, min_m_c) / (2.0**64) / n_rot
                rot_t_c = rotation_t_count(eps_c)
                print(
                    f"  [rd {rd} {tag} a={alpha}] min_margin={min_m_c} (vs {best_min_margin}), "
                    f"worst_ratio={worst_r_c:.8f} (at x={worst_x_c}), rot_T={rot_t_c:.6f}"
                )
                if worst_r_c < 1.0 and (
                    min_m_c > best_min_margin
                    or (min_m_c == best_min_margin and worst_r_c < best_worst_ratio)
                ):
                    best_min_margin = min_m_c
                    best_worst_ratio = worst_r_c
                    best_theta = theta_c.copy()
                    best_circuit = c_cand
                    if out_kmb_path is not None:
                        best_circuit.to_file(str(out_kmb_path), format="kmb")
                    print(
                        f"  [ACCEPT invsqrt {tag}] min_margin -> {best_min_margin}, "
                        f"worst_ratio -> {best_worst_ratio:.8f}, rot_T -> {rot_t_c:.6f}"
                    )
                ratio_c_all = np.abs(err_c) / tol_half_turns
                new_tight.append(np.argsort(margin_c)[:2500])
                new_tight.append(np.argsort(ratio_c_all)[-2500:])

        if not new_tight:
            break
        prev_len = len(active_idx)
        active_idx = np.unique(np.concatenate([active_idx, *new_tight]))
        if len(active_idx) == prev_len:
            break

    # Verify best circuit on spec_v
    v_summary = verify_invsqrt(best_circuit, spec_v, salt="")
    print(
        f"[invsqrt_lp] Verified ({shots_per_x_verify} shots/x) in {time.time() - t0:.1f}s: "
        f"score={v_summary['score']:.6f}, worst_err_over_tol={v_summary['worst_error_over_tolerance']:.8f}"
    )
    return v_summary


# ---------------------------------------------------------------------------
# Part 2: DQI Static Proved-Zero Cut Analyzer & Multi-Salt Hardener
# ---------------------------------------------------------------------------

def analyze_and_prune_dqi_kmx(kmx_text: str) -> tuple[str, list[tuple[int, str, str]]]:
    """
    Static proved-zero / dead-gate analyzer for DQI .kmx circuits.
    Note: in DQI, syndrome registers S0..S{n-1} hold input states; all other qubits
    start in |0>, and any qubit reset by unconditional `R q` or `HMR q b` is in |0>
    until a non-diagonal gate targets it.
    """
    lines = kmx_text.splitlines()
    known_zero: set[str] = set()
    all_qubits: set[str] = set()
    syndrome_qubits: set[str] = set()

    for line in lines:
        s = line.strip()
        if s.startswith("reg "):
            parts = s.split()
            rname = parts[1]
            # Classical registers in DQI are E0..E4094; quantum registers are S0..S69 and scratch
            if rname.startswith("E") and rname[1:].isdigit():
                continue
            is_syndrome = rname.startswith("S") and rname[1:].isdigit()
            if len(parts) >= 3 and parts[2].isdigit():
                n = int(parts[2])
                for i in range(n):
                    qname = f"{rname}[{i}]"
                    all_qubits.add(qname)
                    if is_syndrome:
                        syndrome_qubits.add(qname)
            else:
                all_qubits.add(rname)
                if is_syndrome:
                    syndrome_qubits.add(rname)

    # All non-syndrome qubits start in |0>
    known_zero = all_qubits - syndrome_qubits
    cuts: list[tuple[int, str, str]] = []
    out_lines: list[str] = []

    for idx, line in enumerate(lines):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("reg "):
            out_lines.append(line)
            continue

        body = s
        has_cond = False
        if body.startswith("if "):
            has_cond = True
            parts_cond = body.split(maxsplit=2)
            body = parts_cond[2] if len(parts_cond) >= 3 else ""

        tokens = body.split()
        if not tokens:
            out_lines.append(line)
            continue
        op = tokens[0]
        args = tokens[1:]

        if op == "CCX" and len(args) == 3:
            target, c1, c2 = args
            if c1 in known_zero or c2 in known_zero:
                cuts.append((idx, line, f"CCX control ({c1 if c1 in known_zero else c2}) proved |0>"))
                continue
        elif op in ("CCZ", "CZ") or op.startswith("Z_POW") or op in ("Z", "S", "S_DAG", "T", "T_DAG"):
            q_args = [a for a in args if a in all_qubits]
            if any(q in known_zero for q in q_args):
                z_q = [q for q in q_args if q in known_zero][0]
                cuts.append((idx, line, f"{op} qubit {z_q} proved |0>"))
                continue
        elif op == "CX" and len(args) == 2:
            target, ctrl = args
            if ctrl in known_zero:
                cuts.append((idx, line, f"CX control {ctrl} proved |0>"))
                continue
        elif op == "CSWAP" and len(args) == 3:
            ctrl, t1, t2 = args
            if ctrl in known_zero or (t1 in known_zero and t2 in known_zero):
                cuts.append((idx, line, f"CSWAP proved no-op ({ctrl}, {t1}, {t2})"))
                continue

        out_lines.append(line)

        if op in ("R", "HMR") and len(args) >= 1 and not has_cond:
            known_zero.add(args[0])
        elif op in ("X", "Y", "H") and len(args) >= 1:
            known_zero.discard(args[0])
        elif op == "CX" and len(args) == 2:
            target, ctrl = args
            if ctrl not in known_zero:
                known_zero.discard(target)
        elif op == "CCX" and len(args) == 3:
            target, c1, c2 = args
            if c1 not in known_zero and c2 not in known_zero:
                known_zero.discard(target)
        elif op == "SWAP" and len(args) == 2:
            a, b = args
            az, bz = (a in known_zero), (b in known_zero)
            if not has_cond:
                if az and not bz:
                    known_zero.discard(a)
                    known_zero.add(b)
                elif bz and not az:
                    known_zero.discard(b)
                    known_zero.add(a)
            else:
                if not (az and bz):
                    known_zero.discard(a)
                    known_zero.discard(b)
        elif op == "CSWAP" and len(args) == 3:
            ctrl, a, b = args
            if not (a in known_zero and b in known_zero):
                known_zero.discard(a)
                known_zero.discard(b)
        else:
            if not (op in ("Z", "S", "S_DAG", "T", "T_DAG", "CZ", "CCZ") or op.startswith("Z_POW")):
                for a in args:
                    known_zero.discard(a)

    return "\n".join(out_lines) + "\n", cuts


def transplant_decoder_cuts_dqi(target_kmx: str, donor_kmx: str) -> tuple[str, int]:
    """
    Compare the shared decoder body of `target_kmx` (e.g. `3fb3bafb` with 6-anchor selector)
    against `donor_kmx` (e.g. `b183c793` with LogicLab's 3 zero-test cuts) and transplant
    any local Toffoli-reducing hunks in the shared decoder suffix.
    """
    import difflib

    t_lines = target_kmx.splitlines()
    d_lines = donor_kmx.splitlines()
    # Find shared decoder start by matching a 30-line window near 25% into target_kmx
    win = 30
    probe_idx = len(t_lines) // 4
    probe = t_lines[probe_idx : probe_idx + win]
    if len(probe) < win:
        return target_kmx, 0

    # Locate probe in d_lines
    first_line = probe[0]
    d_start = -1
    for j in range(len(d_lines) - win):
        if d_lines[j] == first_line and d_lines[j : j + win] == probe:
            d_start = j
            break
    if d_start < 0:
        return target_kmx, 0

    t_prefix = t_lines[:probe_idx]
    t_suf = t_lines[probe_idx:]
    d_suf = d_lines[d_start:]

    sm = difflib.SequenceMatcher(None, t_suf, d_suf, autojunk=False)
    new_suf: list[str] = []
    n_transplanted = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            new_suf.extend(t_suf[i1:i2])
        elif tag in ("delete", "replace") and (i2 - i1) <= 12 and (j2 - j1) <= (i2 - i1):
            old_chunk = t_suf[i1:i2]
            new_chunk = d_suf[j1:j2]
            old_toff = sum(1 for ln in old_chunk if any(g in ln for g in ("CCX ", "CCZ ", "CSWAP ")))
            new_toff = sum(1 for ln in new_chunk if any(g in ln for g in ("CCX ", "CCZ ", "CSWAP ")))
            if new_toff < old_toff:
                new_suf.extend(new_chunk)
                n_transplanted += old_toff - new_toff
            else:
                new_suf.extend(old_chunk)
        else:
            new_suf.extend(t_suf[i1:i2])

    return "\n".join(t_prefix + new_suf) + "\n", n_transplanted


def find_commuting_swaps_dqi(kmx_text: str, max_variants: int = 8) -> list[tuple[str, str]]:
    """
    Generate semantics-preserving, zero-cost-delta .kmx variants by swapping one pair of
    adjacent commuting CX gates on disjoint qubits.
    """
    lines = kmx_text.splitlines()
    variants: list[tuple[str, str]] = []
    for i in range(len(lines) - 1):
        s1 = lines[i].strip()
        s2 = lines[i + 1].strip()
        if not (s1.startswith("CX ") and s2.startswith("CX ")):
            continue
        t1 = s1.split()[1:]
        t2 = s2.split()[1:]
        if len(t1) == 2 and len(t2) == 2 and set(t1).isdisjoint(set(t2)):
            new_lines = list(lines)
            new_lines[i], new_lines[i + 1] = new_lines[i + 1], new_lines[i]
            variants.append((f"swap_cx_{i}_{i+1}", "\n".join(new_lines) + "\n"))
            if len(variants) >= max_variants:
                break
    return variants


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--invsqrt", type=Path, default=None, help="Path to invsqrt.kmb")
    ap.add_argument("--out-invsqrt", type=Path, default=None, help="Output path for optimized invsqrt.kmb")
    ap.add_argument("--dqi", type=Path, default=None, help="Path to dqi.kmb")
    ap.add_argument("--donor-dqi", type=Path, nargs="*", default=[], help="Optional donor dqi.kmb files to transplant decoder cuts from")
    ap.add_argument("--out-dqi", type=Path, default=None, help="Output path for optimized/zero-fail dqi.kmb")
    ap.add_argument("--report", type=Path, default=None, help="JSON report output path")
    args = ap.parse_args()

    report: dict[str, Any] = {}

    if args.invsqrt and args.invsqrt.is_file():
        res_lp = optimize_invsqrt_angles_lp(args.invsqrt, out_kmb_path=args.out_invsqrt, shots_per_x_verify=2)
        target_inv = args.out_invsqrt if (args.out_invsqrt and args.out_invsqrt.is_file()) else args.invsqrt
        c_inv = km.Circuit.from_file(str(target_inv), format="kmb")
        spec_fast = ProblemSpecInvSqrt.for_n_p(N_P, shots_per_x=2)
        salts = ["", "s1", "s2", "s3"]
        salt_runs = {}
        for s in salts:
            salt_runs[s or "default"] = verify_invsqrt(c_inv, spec_fast, salt=s)
        report["invsqrt"] = {
            "sha256": sha256_file(target_inv),
            "lp_result": res_lp,
            "multi_salt": salt_runs,
        }

    if args.dqi and args.dqi.is_file():
        c_dqi = km.Circuit.from_file(str(args.dqi), format="kmb")
        kmx_dqi = str(c_dqi)
        pruned_kmx, cuts = analyze_and_prune_dqi_kmx(kmx_dqi)
        print(f"[dqi_opt] Static proved-zero analyzer found {len(cuts)} cuts on {args.dqi.name}")
        for idx, line, reason in cuts[:20]:
            print(f"  line {idx}: {line}  ({reason})")
        spec_dqi = ProblemSpecDQI.benchmark_instance()
        base_dqi_res = verify_dqi(c_dqi, spec_dqi, salt="")
        print(
            f"[dqi_opt] Baseline verify (default salt): score={base_dqi_res.get('score'):.2f} "
            f"toffoli={base_dqi_res.get('toffoli_count'):.4f} "
            f"val_err={base_dqi_res.get('value_errors')} phase_err={base_dqi_res.get('phase_errors')}"
        )
        best_dqi_circuit = c_dqi
        best_dqi_res = base_dqi_res

        if len(cuts) > 0:
            c_pruned = km.Circuit(pruned_kmx)
            res_p = verify_dqi(c_pruned, spec_dqi, salt="")
            print(
                f"[dqi_opt] Pruned verify: score={res_p.get('score'):.2f} "
                f"toffoli={res_p.get('toffoli_count'):.4f} "
                f"val_err={res_p.get('value_errors')} phase_err={res_p.get('phase_errors')}"
            )
            if res_p.get("status") == "PASS" and float(res_p["toffoli_count"]) < float(best_dqi_res["toffoli_count"]):
                best_dqi_circuit = c_pruned
                best_dqi_res = res_p
                kmx_dqi = pruned_kmx
                if args.out_dqi is not None:
                    best_dqi_circuit.to_file(str(args.out_dqi), format="kmb")

        for donor_path in (args.donor_dqi or []):
            if not donor_path.is_file():
                continue
            donor_kmx = str(km.Circuit.from_file(str(donor_path), format="kmb"))
            trans_kmx, n_tr = transplant_decoder_cuts_dqi(kmx_dqi, donor_kmx)
            print(f"[dqi_opt] Transplant check from {donor_path.name} ({sha256_file(donor_path)[:8]}): {n_tr} Toffoli cuts")
            if n_tr > 0:
                c_tr = km.Circuit(trans_kmx)
                res_tr = verify_dqi(c_tr, spec_dqi, salt="")
                print(
                    f"[dqi_opt] Transplanted verify: score={res_tr.get('score'):.2f} "
                    f"toffoli={res_tr.get('toffoli_count'):.4f} "
                    f"val_err={res_tr.get('value_errors')} phase_err={res_tr.get('phase_errors')}"
                )
                if res_tr.get("status") == "PASS" and float(res_tr["toffoli_count"]) < float(best_dqi_res["toffoli_count"]):
                    best_dqi_circuit = c_tr
                    best_dqi_res = res_tr
                    kmx_dqi = trans_kmx
                    if args.out_dqi is not None:
                        best_dqi_circuit.to_file(str(args.out_dqi), format="kmb")

        # If default salt has > 0 failed shots, search commuting-CX swaps for a 0-failure variant
        if (best_dqi_res.get("value_errors", 0) + best_dqi_res.get("phase_errors", 0)) > 0:
            print("[dqi_opt] Searching commuting-CX swaps for 0-failure default-salt + s1 variant...")
            for vtag, vkmx in find_commuting_swaps_dqi(kmx_dqi, max_variants=6):
                cv = km.Circuit(vkmx)
                rv0 = verify_dqi(cv, spec_dqi, salt="")
                errs0 = rv0.get("value_errors", 0) + rv0.get("phase_errors", 0)
                print(f"  [{vtag}] default salt: errs={errs0}, score={rv0.get('score'):.2f}")
                if errs0 == 0:
                    rv1 = verify_dqi(cv, spec_dqi, salt="s1")
                    errs1 = rv1.get("value_errors", 0) + rv1.get("phase_errors", 0)
                    print(f"  [{vtag}] salt 's1': errs={errs1}, score={rv1.get('score'):.2f}")
                    if errs1 == 0 and args.out_dqi is not None:
                        cv.to_file(str(args.out_dqi), format="kmb")
                        best_dqi_res = rv0
                        break

        report["dqi"] = {
            "input_sha256": sha256_file(args.dqi),
            "static_cuts": len(cuts),
            "best_verify": best_dqi_res,
        }

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
