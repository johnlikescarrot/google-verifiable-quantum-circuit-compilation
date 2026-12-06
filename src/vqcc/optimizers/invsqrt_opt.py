"""Benchmark I (`invsqrt`) circuit optimizer.

Implements:
1. Exact cutting-plane LP minimax rotation re-tuning & greedy rotation dropping
   maximizing `min_margin = min_x (tol(x) - |error(x)|)` to minimize rotation
   synthesis T-cost `n_rot * (0.56 * log2(1/eps) + 5.3)`.
2. Algebraic self-inverse gate cancellation & zero-angle Z_POW elimination.
3. Ancilla qubit compaction protecting the 22-qubit `x` register.
"""

from __future__ import annotations

import math
import shutil
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np
from scipy.optimize import linprog

from vqcc.optimizers import (
    KickmixUnavailableError,
    OptimizerResult,
    cancel_adjacent_self_inverse_lines,
    circuit_to_kmx_lines,
    compact_ancilla_qubits,
    import_kickmix,
    parse_kmx_line,
    sha256_file,
)

MASK64 = (1 << 64) - 1
DEFAULT_MAX_X = 3_133_452
DEFAULT_WIDTH = 22


def z_class(half_turns: Fraction) -> str:
    """Classify a Z_POW exponent (in half turns) matching the official verifier."""
    if half_turns % Fraction(1, 2) == 0:
        return "clifford"
    if half_turns % Fraction(1, 4) == 0:
        return "t"
    return "rotation"


def rotation_t_cost(n_rot: int, margin_units: float) -> float:
    """Verifier rotation T-count: n_rot * (0.56 * log2(1/eps) + 5.3)."""
    if n_rot <= 0:
        return 0.0
    if margin_units <= 0.0 or not math.isfinite(margin_units):
        return float("inf")
    eps = math.pi * float(margin_units) / (2.0**64 * float(n_rot))
    if eps <= 0.0:
        return float("inf")
    return float(n_rot) * (0.56 * math.log2(1.0 / eps) + 5.3)


def frac_to_decimal(fr: Fraction) -> str:
    """Decimal string of a Fraction: exact for dyadic rationals, high-precision for general rationals."""
    n, d = fr.numerator, fr.denominator
    if d <= 0:
        raise ValueError(f"Denominator must be positive, got {fr}")
    if (d & (d - 1)) == 0:
        sign = "-" if n < 0 else ""
        n = abs(n)
        k = d.bit_length() - 1
        ip, rem = divmod(n, d)
        if rem == 0:
            return f"{sign}{ip}.0"
        digits = rem * (5**k)
        s = str(digits).rjust(k, "0").rstrip("0")
        return f"{sign}{ip}.{s}"
    with localcontext() as ctx:
        ctx.prec = 28
        val = Decimal(n) / Decimal(d)
        txt = format(val, "f")
        if "." in txt:
            txt = txt.rstrip("0").rstrip(".")
        return txt if "." in txt else f"{txt}.0"


def find_rotation_sites(lines: Sequence[str]) -> tuple[list[tuple[int, int, Fraction]], bool]:
    """Return (unconditioned generic Z_POW sites [(line_idx, qubit_id, half_turns)], has_conditioned_rot)."""
    sites: list[tuple[int, int, Fraction]] = []
    has_conditioned = False
    for i, raw in enumerate(lines):
        op, args, cond = parse_kmx_line(raw)
        if op == "Z_POW" and len(args) >= 2:
            ht = Fraction(args[1])
            if z_class(ht) == "rotation":
                if cond:
                    has_conditioned = True
                elif args[0].startswith("q"):
                    sites.append((i, int(args[0][1:]), ht))
    return sites, has_conditioned


def strip_zero_rotations(lines: Sequence[str]) -> tuple[list[str], int]:
    """Remove Z_POW gates whose half-turn angle is an exact multiple of 2 (identity)."""
    out: list[str] = []
    removed = 0
    for raw in lines:
        op, args, _ = parse_kmx_line(raw)
        if op == "Z_POW" and len(args) >= 2:
            try:
                ht = Fraction(args[1])
                if ht % 2 == 0:
                    removed += 1
                    continue
            except (ValueError, ZeroDivisionError):
                pass
        out.append(raw.strip())
    return out, removed


def solve_minimax_lp(
    err: np.ndarray,
    bits: np.ndarray,
    tol: np.ndarray,
    active: Sequence[int],
    *,
    iters: int = 12,
    start_n: int = 4000,
) -> tuple[np.ndarray, float]:
    """Cutting-plane minimax LP: max m s.t. |err + sum_{k in active} d_k b_k| <= tol - m.

    Returns (deltas_in_units_of_2_minus_64_turns, margin_units).
    """
    err_f = np.asarray(err, dtype=np.float64)
    tol_f = np.asarray(tol, dtype=np.float64)
    n_x = err_f.shape[0]
    active_list = list(active)
    k_act = len(active_list)

    if k_act == 0:
        margin = float((tol_f - np.abs(err_f)).min())
        return np.zeros(0, dtype=np.float64), margin

    b_mat = np.asarray(bits[active_list], dtype=np.float64)  # (k_act, n_x)

    # Seed working set with tightest inputs + uniform stride across x
    slack0 = tol_f - np.abs(err_f)
    n_seed = min(n_x, start_n)
    tight_count = min(n_x, max(1, n_seed // 2))
    tight_idx = np.argpartition(slack0, tight_count - 1)[:tight_count]
    stride = max(1, n_x // max(1, n_seed - tight_count))
    unif_idx = np.arange(0, n_x, stride, dtype=np.int64)
    working = np.unique(np.concatenate([tight_idx, unif_idx]))

    # Variables: [d_0, ..., d_{k-1}, m]
    c = np.zeros(k_act + 1, dtype=np.float64)
    c[-1] = -1.0  # maximize m
    # Bound d_k safely to [-2^63, 2^63] and m >= -max(tol)
    bounds = [(-(2.0**62), 2.0**62)] * k_act + [(None, float(tol_f.min()))]

    d_sol = np.zeros(k_act, dtype=np.float64)
    m_sol = float(slack0.min())

    for _ in range(iters):
        b_sub = b_mat[:, working].T  # (W, k_act)
        e_sub = err_f[working]
        t_sub = tol_f[working]
        ones = np.ones((len(working), 1), dtype=np.float64)

        # +b_sub @ d + m <= tol - err
        # -b_sub @ d + m <= tol + err
        a_ub = np.vstack(
            [
                np.hstack([b_sub, ones]),
                np.hstack([-b_sub, ones]),
            ]
        )
        b_ub = np.concatenate([t_sub - e_sub, t_sub + e_sub])

        res = linprog(c, A_ub=a_ub, b_ub=b_ub, bounds=bounds, method="highs")
        if not res.success:
            raise RuntimeError(f"Minimax LP failed: {res.message}")

        d_sol = res.x[:k_act]
        m_sol = float(res.x[-1])

        # Check all x for violations of |err + d @ B| <= tol - m_sol
        adj = err_f + d_sol @ b_mat
        full_margin = tol_f - np.abs(adj)
        worst_idx = int(np.argmin(full_margin))
        actual_min = float(full_margin[worst_idx])

        if actual_min >= m_sol - 1e-6 * max(1.0, abs(m_sol)):
            m_sol = actual_min
            break

        # Add worst violators not already in working set
        viol = np.flatnonzero(full_margin < m_sol - 1e-6 * max(1.0, abs(m_sol)))
        if viol.size == 0:
            m_sol = actual_min
            break
        if viol.size > 2000:
            top_v = viol[np.argpartition(full_margin[viol], 1999)[:2000]]
        else:
            top_v = viol
        new_working = np.unique(np.concatenate([working, top_v]))
        if new_working.size == working.size:
            m_sol = actual_min
            break
        working = new_working

    actual_margin = float((tol_f - np.abs(err_f + d_sol @ b_mat)).min())
    return d_sol, actual_margin


def rewrite_rotation_lines(
    lines: Sequence[str],
    sites: Sequence[tuple[int, int, Fraction]],
    drop_indices: set[int],
    deltas_units: dict[int, int],
) -> list[str]:
    """Apply dropped sites and integer 2^-64-turn deltas to .kmx lines."""
    out: list[str | None] = [l.strip() for l in lines]
    for k, (line_idx, qubit_id, ht) in enumerate(sites):
        if k in drop_indices:
            out[line_idx] = None
            continue
        delta_u = deltas_units.get(k, 0)
        if delta_u != 0:
            # 1 unit of 2^-64 turns = 2^-63 half turns
            new_ht = ht + Fraction(int(delta_u), 1 << 63)
            if z_class(new_ht) != "rotation":
                raise ValueError(f"Re-tuned angle {new_ht} became Clifford/T")
            out[line_idx] = f"Z_POW q{qubit_id} {frac_to_decimal(new_ht)}"
    return [line for line in out if line is not None]


def probe_invsqrt_circuit(
    km: Any,
    verifiers_dir: Path,
    lines: Sequence[str],
    num_qubits: int,
    sites: Sequence[tuple[int, int, Fraction]],
    *,
    batch: int = 4096,
    max_x: int = DEFAULT_MAX_X,
    width: int = DEFAULT_WIDTH,
    seed: int = 1,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Probe exact phase error and rotated-bit values across x in [1, max_x]."""
    vdir_str = str(verifiers_dir.resolve())
    if vdir_str not in __import__("sys").path:
        __import__("sys").path.insert(0, vdir_str)
    from invsqrt.verify_submission_invsqrt import (  # type: ignore
        ProblemSpecInvSqrt,
        half_turns_to_units,
        reference_values,
    )

    spec = ProblemSpecInvSqrt.for_n_p(10)
    site_lines = {line_idx: k for k, (line_idx, _, _) in enumerate(sites)}
    probe_lines: list[str] = []
    for i, line in enumerate(lines):
        probe_lines.append(line)
        if i in site_lines:
            k = site_lines[i]
            probe_lines.append(f"CX q{sites[k][1]} q{num_qubits + k}")

    pc = km.Circuit("\n".join(probe_lines) + "\n")
    xreg = list(pc.register_data["x"])
    probes = km.array([km.q(num_qubits + k) for k in range(len(sites))])
    target, tol = reference_values(spec, np.arange(1, max_x + 1, dtype=np.uint64))
    err = np.empty(max_x, dtype=np.int64)
    bits = np.empty((len(sites), max_x), dtype=np.uint8)

    sim = km.Simulator(batch_size=batch, debug_print=False, counting_operations=False, seed=seed)
    bit_shifts = np.arange(width, dtype=np.uint64)[:, None]
    for start in range(0, max_x, batch):
        stop = min(start + batch, max_x)
        n = stop - start
        xs = np.arange(start + 1, start + 1 + batch, dtype=np.uint64)
        xs[n:] = 1
        sim.clear_for_shot()
        sim.write_across_shots(km.array(xreg), ((xs[None, :] >> bit_shifts) & 1) == 1)
        sim.do(pc)
        th = np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(n)], dtype=np.uint64)
        err[start:stop] = (th - target[start:stop]).view(np.int64)
        bits[:, start:stop] = sim.read_across_shots(probes)[:, :n]

    return err, bits, tol.astype(np.float64), target


def optimize_kmx_lines(lines: Sequence[str]) -> tuple[list[str], dict[str, Any]]:
    """Pure-Python structural optimization passes on invsqrt .kmx lines."""
    clean_lines = [l.strip() for l in lines if l.strip()]
    no_zero, zero_removed = strip_zero_rotations(clean_lines)
    cancelled, gates_cancelled = cancel_adjacent_self_inverse_lines(no_zero)
    compacted, q_before, q_after = compact_ancilla_qubits(cancelled)
    return compacted, {
        "zero_rotations_removed": zero_removed,
        "gates_cancelled": gates_cancelled,
        "qubits_before": q_before,
        "qubits_after": q_after,
    }


def optimize_rotations_from_probe(
    lines: Sequence[str],
    err: np.ndarray,
    bits: np.ndarray,
    tol: np.ndarray,
    *,
    max_drop: int = 6,
) -> tuple[list[str] | None, dict[str, Any]]:
    """Run minimax LP rotation tuning and greedy dropping using pre-probed arrays."""
    sites, has_cond = find_rotation_sites(lines)
    if has_cond:
        return None, {"status": "skipped", "reason": "conditioned Z_POW rotations present"}
    if not sites:
        return None, {"status": "skipped", "reason": "no generic Z_POW rotations"}

    k_rot = len(sites)
    m0 = float((tol - np.abs(err.astype(np.float64))).min())
    if m0 <= 0.0:
        return None, {"status": "skipped", "reason": f"baseline fails tolerance (min_margin={m0})"}

    base_t = rotation_t_cost(k_rot, m0)
    e_cur = err.astype(np.float64)
    active = list(range(k_rot))
    d_cur, m_cur = solve_minimax_lp(e_cur, bits, tol, active)
    best: dict[str, Any] = {
        "rot_t": rotation_t_cost(k_rot, m_cur),
        "drop": [],
        "active": list(active),
        "d": d_cur,
        "margin": m_cur,
    }

    # Try greedily dropping smallest-angle rotations
    order = sorted(range(k_rot), key=lambda idx: abs(sites[idx][2]))
    dropped: list[int] = []
    for k_drop in order[:max_drop]:
        th_units = float(sites[k_drop][2]) / 2.0 * (2.0**64)
        e_try = e_cur - th_units * bits[k_drop]
        act_try = [a for a in active if a != k_drop]
        try:
            d_try, m_try = solve_minimax_lp(e_try, bits, tol, act_try)
        except RuntimeError:
            break
        if m_try <= 0.0:
            break
        t_try = rotation_t_cost(len(act_try), m_try)
        e_cur, active = e_try, act_try
        dropped.append(k_drop)
        if t_try < best["rot_t"]:
            best = {
                "rot_t": t_try,
                "drop": list(dropped),
                "active": list(act_try),
                "d": d_try,
                "margin": m_try,
            }

    if best["rot_t"] >= base_t - 1e-6:
        return None, {
            "status": "no_improvement",
            "n_rot_before": k_rot,
            "margin_before": m0,
            "rotation_t_before": base_t,
            "rotation_t_best": best["rot_t"],
        }

    deltas = {k: int(round(val)) for k, val in zip(best["active"], best["d"])}
    new_lines = rewrite_rotation_lines(lines, sites, set(best["drop"]), deltas)
    return new_lines, {
        "status": "ok",
        "n_rot_before": k_rot,
        "n_rot_after": len(best["active"]),
        "margin_before": m0,
        "margin_after": best["margin"],
        "rotation_t_before": base_t,
        "rotation_t_after": best["rot_t"],
        "toffoli_equiv_saving": (base_t - best["rot_t"]) / 4.0,
    }


def optimize_invsqrt(
    input_path: Path | str,
    output_path: Path | str,
    *,
    verifier_runner: Any | None = None,
    kickmix_dir: Path | str | None = None,
    verifiers_dir: Path | str | None = None,
    max_drop: int = 6,
    enable_probe: bool = True,
    probe_fn: Callable[..., tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] | None = None,
    verify_salts: Sequence[str] = ("",),
) -> OptimizerResult:
    """Optimize an `invsqrt` circuit (.kmb or .kmx) and write the best verified result."""
    in_p = Path(input_path).resolve()
    out_p = Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    if not in_p.is_file():
        raise FileNotFoundError(f"invsqrt input circuit not found: {in_p}")

    # Pure-.kmx path when kickmix is unavailable (e.g. unit tests on Python 3.14.2)
    try:
        km = import_kickmix(kickmix_dir)
    except KickmixUnavailableError:
        if in_p.suffix.lower() == ".kmx" and not enable_probe:
            raw_lines = in_p.read_text(encoding="utf-8").splitlines()
            opt_lines, struct_info = optimize_kmx_lines(raw_lines)
            out_p.write_text("\n".join(opt_lines) + "\n", encoding="utf-8")
            improved = (
                struct_info["gates_cancelled"] > 0
                or struct_info["zero_rotations_removed"] > 0
                or struct_info["qubits_after"] < struct_info["qubits_before"]
            )
            return OptimizerResult(
                task="invsqrt",
                improved=improved,
                input_path=str(in_p),
                output_path=str(out_p),
                metrics=struct_info,
                notes="Applied structural .kmx passes (kickmix unavailable for binary/probe).",
            )
        raise

    circ = km.Circuit.from_file(str(in_p), format="auto")
    orig_lines = circuit_to_kmx_lines(km, circ)
    baseline_cost: float | None = None

    if verifier_runner is not None:
        base_v = verifier_runner.verify_invsqrt(in_p, salt=verify_salts[0] if verify_salts else "")
        if base_v["status"] == "PASS":
            baseline_cost = base_v["cost"]

    # Step 1: Structural & compaction pass
    cand_lines, struct_info = optimize_kmx_lines(orig_lines)
    working_circ = km.Circuit("\n".join(cand_lines) + "\n")
    working_lines = circuit_to_kmx_lines(km, working_circ)

    # Step 2: Minimax LP rotation re-tuning (if enabled and verifiable)
    rot_report: dict[str, Any] = {"status": "skipped"}
    vdir = Path(verifiers_dir).resolve() if verifiers_dir else (
        verifier_runner.paths.verifiers_dir if verifier_runner is not None else Path("downloads/competition/verifiers").resolve()
    )
    if enable_probe and vdir.is_dir():
        sites, has_cond = find_rotation_sites(working_lines)
        if sites and not has_cond:
            prober = probe_fn or probe_invsqrt_circuit
            err1, bits1, tol, _ = prober(km, vdir, working_lines, working_circ.num_qubits, sites, seed=1)
            err2, bits2, _, _ = prober(km, vdir, working_lines, working_circ.num_qubits, sites, seed=12345)
            if np.array_equal(err1, err2) and np.array_equal(bits1, bits2):
                new_lines, rot_report = optimize_rotations_from_probe(
                    working_lines, err1, bits1, tol, max_drop=max_drop
                )
                if new_lines is not None:
                    working_circ = km.Circuit("\n".join(new_lines) + "\n")
            else:
                rot_report = {"status": "skipped", "reason": "phase depends on measurement seed"}

    cand_tmp = out_p.with_suffix(".cand.kmb")
    working_circ.to_file(str(cand_tmp), format="kmb")

    # Step 3: Official verification gate (must pass all salts and beat baseline)
    optimized_cost: float | None = None
    improved = False
    if verifier_runner is not None:
        worst_cand_cost: float | None = None
        all_ok = True
        for salt in verify_salts:
            res = verifier_runner.verify_invsqrt(cand_tmp, salt=salt)
            if res["status"] != "PASS" or res["cost"] is None:
                all_ok = False
                break
            c_val = float(res["cost"])
            worst_cand_cost = c_val if worst_cand_cost is None else max(worst_cand_cost, c_val)

        if all_ok and worst_cand_cost is not None:
            if baseline_cost is None or worst_cand_cost < baseline_cost - 1e-9:
                shutil.move(str(cand_tmp), str(out_p))
                optimized_cost = worst_cand_cost
                improved = True
            else:
                cand_tmp.unlink(missing_ok=True)
                if in_p.resolve() != out_p.resolve():
                    shutil.copy2(in_p, out_p)
                optimized_cost = baseline_cost
        else:
            cand_tmp.unlink(missing_ok=True)
            if in_p.resolve() != out_p.resolve():
                shutil.copy2(in_p, out_p)
            optimized_cost = baseline_cost
    else:
        # Without verifier_runner, keep structural/rotation result if changed
        changed = sha256_file(cand_tmp) != sha256_file(in_p)
        if changed:
            shutil.move(str(cand_tmp), str(out_p))
            improved = True
        else:
            cand_tmp.unlink(missing_ok=True)
            if in_p.resolve() != out_p.resolve():
                shutil.copy2(in_p, out_p)

    return OptimizerResult(
        task="invsqrt",
        improved=improved,
        input_path=str(in_p),
        output_path=str(out_p),
        baseline_cost=baseline_cost,
        optimized_cost=optimized_cost,
        metrics={"structural": struct_info, "rotations": rot_report},
        notes="invsqrt minimax + structural optimization complete",
    )


__all__ = [
    "find_rotation_sites",
    "frac_to_decimal",
    "optimize_invsqrt",
    "optimize_kmx_lines",
    "optimize_rotations_from_probe",
    "probe_invsqrt_circuit",
    "rewrite_rotation_lines",
    "rotation_t_cost",
    "solve_minimax_lp",
    "strip_zero_rotations",
    "z_class",
]
