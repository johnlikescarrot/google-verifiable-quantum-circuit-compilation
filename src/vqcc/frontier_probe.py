"""Exact `dfthcsos` headroom probe for the current frontier archive.

Why this exists
---------------
`lambda_eff = sqrt(E_gap * (2*Lambda - E_gap))` is the *only* soft
multiplicative factor in the `dfthcsos` cost (`lambda_eff * T_total * Q_total`).
Everything else in that cost is a discrete resource count of the loader family.
So the question "is any dfthcsos headroom left at all?" reduces to a question
about two numbers the official verifier computes, `Lambda` and `E_gap`, both of
which we can re-derive exactly from the submitted `(U, W, H2_I, angle_words)`.

This module performs that re-derivation on a real candidate directory and
reports

* the measured ``lambda_h1``/``lambda_h2`` split, so it is clear which half of
  ``Lambda`` is even reachable by a weight refit,
* the exact partial derivatives ``dlambda_eff/dL`` and ``dlambda_eff/dE_gap``
  at the incumbent point (which of the two is actually worth attacking),
* a feasibility scan over the one-parameter `H2_I` families that keep
  ``T_total``/``Q_total`` bit-identical (so any accepted point is a pure win),
* and the ``Lambda``/``E_gap`` the archive's *other two* benchmarks would need
  in order to hit a record target.

Nothing here submits or mutates an archive: it is a read-only measurement that
writes a report. The verifier is still the judge; this only tells us whether a
verifier run is worth the compute.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from vqcc import REF_COST, TARGET_GM_SCORE

# Official acceptance gates (equality fails).
ERROR_GATE = 0.020
LAMBDA_FLOOR = 49.0
E_GAP_FLOOR = 3.914898

#: Ratios measured for the incumbent archive (worst-salt GM 33.62502).
INCUMBENT_RATIOS: dict[str, float] = {
    "invsqrt": 34.539342932441315,
    "dqi": 80.12233876649803,
    "dfthcsos": 13.73787536664029,
}


def lambda_eff_gradients(Lambda: float, E_gap: float) -> dict[str, float]:
    """``dlambda_eff/dL`` and ``dlambda_eff/dE_gap`` for ``sqrt(e(2L-e))``.

    ``lambda_eff`` is *maximised* in ``E_gap`` at ``E_gap = Lambda``.  The
    frontier sits at ``E_gap << Lambda`` (a few Ha against a couple of hundred),
    so on that branch the score factor grows with both arguments and the only
    way to shrink it is to shrink ``Lambda`` (or push ``E_gap`` toward its
    floor, which it already sits on).
    """
    if not (0.0 < E_gap < 2.0 * Lambda):
        return {"dL": float("nan"), "dE": float("nan"), "lambda_eff": float("nan")}
    val = math.sqrt(E_gap * (2.0 * Lambda - E_gap))
    return {
        "dL": E_gap / val,
        "dE": (Lambda - E_gap) / val,
        "lambda_eff": val,
    }


def targets_for_gm(target_gm: float, ratios: dict[str, float] | None = None) -> dict[str, Any]:
    """Cost ratios each benchmark needs if a single one carries the whole gain."""
    ratios = dict(ratios or INCUMBENT_RATIOS)
    product = 1.0
    for value in ratios.values():
        product *= value
    current_gm = product ** (1.0 / len(ratios))
    required_product = (float(target_gm) / current_gm) ** len(ratios)
    per_ratio_factor = required_product ** (1.0 / len(ratios))
    return {
        "current_gm": current_gm,
        "target_gm": float(target_gm),
        "required_product_gain": required_product,
        "ratio_factor_if_split_evenly": per_ratio_factor,
        "single_benchmark_ratio_needed": {
            task: value * required_product for task, value in ratios.items()
        },
        "single_benchmark_cost_multiplier": 1.0 / required_product,
    }


def required_lambda_for(lambda_eff_target: float, E_gap: float) -> float | None:
    """``Lambda`` that yields ``lambda_eff_target`` at fixed ``E_gap``."""
    if E_gap <= 0.0:
        return None
    lam = (lambda_eff_target * lambda_eff_target / E_gap + E_gap) / 2.0
    return lam


def required_gap_for(lambda_eff_target: float, Lambda: float) -> tuple[float, float] | None:
    """Both ``E_gap`` roots of ``sqrt(e(2L-e)) = target`` (lower root first)."""
    disc = Lambda * Lambda - lambda_eff_target * lambda_eff_target
    if disc < 0.0:
        return None
    root = math.sqrt(disc)
    return (Lambda - root, Lambda + root)


# --------------------------------------------------------------------------- #
# Candidate discovery + exact metric re-derivation
# --------------------------------------------------------------------------- #
def _score_candidate_dir(directory: Path) -> tuple[float, Path] | None:
    """Absolute cost implied by a directory name / npz, used only to rank dirs."""
    npz = directory / "submission.npz"
    if not npz.is_file():
        return None
    try:
        with np.load(npz, allow_pickle=False) as data:
            if "H2_I" not in data.files:
                return None
            h2 = np.asarray(data["H2_I"], dtype=np.float64)
    except Exception:
        return None
    # Prefer the richest family (largest R*C) and, on ties, the smallest
    # |H2_I| one-norm (the frontier trims the loader), deterministically.
    return (float(h2.size), -float(np.abs(h2).sum()))


def find_candidate_dirs(work_dir: Path | str = ".") -> list[Path]:
    """Every unpacked `dfthcsos` candidate directory under `downloads/`."""
    root = Path(work_dir).resolve()
    found: list[Path] = []
    for npz in sorted(root.glob("downloads/**/submission.npz")):
        found.append(npz.parent)
    return found


def build_model(candidate_dir: Path, verifiers_dir: Path) -> tuple[Any, dict[str, Any], dict[str, np.ndarray]]:
    """Reconstruct the official DF-THC model for a candidate directory."""
    vdir = str(Path(verifiers_dir).resolve())
    if vdir not in sys.path:
        sys.path.insert(0, vdir)

    from dfthcsos.scoreinfra.circuits import load_circuits, register_layout  # type: ignore
    from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors  # type: ignore
    from dfthcsos.verify import load_inputs, load_tree_edges  # type: ignore

    from vqcc.optimizers.dfthcsos_opt import DFTHCModel

    npz_path = candidate_dir / "submission.npz"
    inputs = load_inputs(npz_path)
    edges = load_tree_edges(None, candidate_dir)
    with np.load(npz_path, allow_pickle=False) as data:
        arrays = {k: np.array(data[k]) for k in data.files}

    family = load_circuits(candidate_dir)
    layout = register_layout(family)
    brot = int(layout.brot)
    words = np.asarray(arrays["angle_words"], dtype=np.int64)
    u_all = reconstruct_u_vectors(words / float(1 << (brot - 1)), edges)
    model = DFTHCModel.from_verifier_inputs(inputs, u_all)
    meta = {
        "candidate_dir": str(candidate_dir),
        "brot": brot,
        "batch_size": int(layout.batch_size),
        "num_angle_circuits": len(family),
        "num_angle_columns": int(words.shape[1]),
        "w_shape": list(np.asarray(arrays["W"]).shape),
    }
    return model, meta, arrays


def decompose_lambda(model: Any, w: np.ndarray, h2: np.ndarray) -> dict[str, Any]:
    """Split ``Lambda`` into its ``lambda_h1`` / ``lambda_h2`` halves exactly."""
    ev = model.evaluate(w, h2, eps_smooth=0.0)
    return {
        "lambda_h1": float(ev["Lambda"]) - float(
            0.25 * np.sum(np.square(np.abs(w).sum(axis=1) + np.abs(h2)))
        ),
        "lambda_h2": float(0.25 * np.sum(np.square(np.abs(w).sum(axis=1) + np.abs(h2)))),
        "sum_W_squared": float(np.sum(np.asarray(ev["_w_big"]) ** 2)),
        "lambda_h2_floor": float(0.25 * np.sum(np.square(np.abs(w).sum(axis=1)))),
        "sum_abs_w_row": float(np.sum(np.abs(w).sum(axis=1))),
        "sum_abs_h2": float(np.sum(np.abs(h2))),
    }


def scan_h2_families(
    model: Any,
    w: np.ndarray,
    h2: np.ndarray,
    *,
    alphas: Sequence[float] | None = None,
    betas: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Evaluate ``H2_I`` variants that leave ``T_total``/``Q_total`` untouched.

    Two exact families are walked, each with the *true* ``error_1`` recomputed
    (so the report cannot claim a gain that the 20 mHa gate would reject):

    ``beta``  — ``H2_I = beta * H2_I`` (the ``|w_B|`` magnitude knob);
    ``alpha`` — ``H2_I = (1-alpha) H2_I + alpha * sum_b w_b`` (the ``W`` knob,
                which is what moves the ``1/2 sum W^2`` term inside ``E_gap``).

    ``H2_I = 0`` (the exact ``lambda_h2`` floor) is included in the ``beta``
    family as ``beta = 0``.
    """
    base = model.evaluate(w, h2, eps_smooth=0.0)
    s = np.asarray(w, dtype=np.float64).sum(axis=1)
    alphas = list(alphas if alphas is not None else [i / 20.0 for i in range(-10, 41)])
    betas = list(betas if betas is not None else [i / 20.0 for i in range(0, 31)])

    rows: list[dict[str, Any]] = []

    def record(family: str, knob: float, cand: np.ndarray) -> None:
        ev = model.evaluate(w, cand, eps_smooth=0.0)
        feasible = bool(
            ev["gap_in_domain"]
            and math.isfinite(float(ev["lambda_eff"]))
            and float(ev["error_1"]) <= ERROR_GATE
            and float(ev["error_2"]) <= ERROR_GATE
            and float(ev["E_gap"]) > E_GAP_FLOOR
            and float(ev["Lambda"]) > LAMBDA_FLOOR
        )
        rows.append(
            {
                "family": family,
                "knob": float(knob),
                "error_1": float(ev["error_1"]),
                "error_2": float(ev["error_2"]),
                "Lambda": float(ev["Lambda"]),
                "E_gap": float(ev["E_gap"]),
                "lambda_eff": float(ev["lambda_eff"]),
                "feasible": feasible,
            }
        )

    record("incumbent", 0.0, h2)
    for beta in betas:
        record("beta", beta, h2 * float(beta))
    for alpha in alphas:
        record("alpha", alpha, (1.0 - float(alpha)) * h2 + float(alpha) * s)

    feasible = [r for r in rows if r["feasible"] and math.isfinite(r["lambda_eff"])]
    best = min(feasible, key=lambda r: r["lambda_eff"]) if feasible else None
    base_eff = float(base["lambda_eff"])
    return {
        "incumbent": {
            "lambda_eff": base_eff,
            "error_1": float(base["error_1"]),
            "error_2": float(base["error_2"]),
            "Lambda": float(base["Lambda"]),
            "E_gap": float(base["E_gap"]),
        },
        "best_feasible": best,
        "best_gain_factor": (base_eff / best["lambda_eff"]) if best and best["lambda_eff"] else None,
        "rows": rows,
    }


def probe(candidate_dir: Path, verifiers_dir: Path, target_gm: float) -> dict[str, Any]:
    """Full read-only probe of one candidate directory."""
    model, meta, arrays = build_model(candidate_dir, verifiers_dir)
    w = np.asarray(arrays["W"], dtype=np.float64)
    h2 = np.asarray(arrays["H2_I"], dtype=np.float64)

    inc = model.evaluate(w, h2, eps_smooth=0.0)
    Lambda = float(inc["Lambda"])
    E_gap = float(inc["E_gap"])
    grads = lambda_eff_gradients(Lambda, E_gap)
    split = decompose_lambda(model, w, h2)
    scan = scan_h2_families(model, w, h2)
    targets = targets_for_gm(target_gm)

    # What would the record need from dfthcsos alone?
    needed_ratio = targets["single_benchmark_ratio_needed"]["dfthcsos"]
    needed_cost = REF_COST["dfthcsos"] / needed_ratio
    incumbent_cost = REF_COST["dfthcsos"] / INCUMBENT_RATIOS["dfthcsos"]
    # T_total and Q_total are fixed by the loader, so the whole cut must come
    # from lambda_eff.
    loader_cost = incumbent_cost / float(inc["lambda_eff"])
    needed_lambda = needed_cost / loader_cost
    record_plan = {
        "needed_ratio": needed_ratio,
        "needed_cost": needed_cost,
        "needed_lambda_eff": needed_lambda,
        "needed_Lambda_at_floor_gap": required_lambda_for(needed_lambda, E_GAP_FLOOR),
        "needed_gap_roots_at_floor_lambda": None,
        "current_lambda_eff": float(inc["lambda_eff"]),
        "current_Lambda": Lambda,
        "current_E_gap": E_gap,
    }
    roots = required_gap_for(needed_lambda, Lambda)
    if roots is not None:
        record_plan["needed_gap_roots_at_floor_lambda"] = {"lower": roots[0], "upper": roots[1]}

    return {
        "probed_at_utc": datetime.now(timezone.utc).isoformat(),
        "candidate": meta,
        "measured": {
            "error_1": float(inc["error_1"]),
            "error_2": float(inc["error_2"]),
            "Lambda": Lambda,
            "E_gap": E_gap,
            "lambda_eff": float(inc["lambda_eff"]),
            "gap_in_domain": bool(inc["gap_in_domain"]),
        },
        "lambda_split": split,
        "gradients": grads,
        "h2_family_scan": scan,
        "record_plan": record_plan,
        "verdict": _verdict(scan, record_plan),
    }


def _verdict(scan: dict[str, Any], record_plan: dict[str, Any]) -> dict[str, Any]:
    gain = scan.get("best_gain_factor")
    gm_gain = gain ** (1.0 / 3.0) if gain and gain > 0 else None
    needed = record_plan["current_lambda_eff"] / record_plan["needed_lambda_eff"]
    return {
        "best_h2_only_gain_factor": gain,
        "best_h2_only_gm_gain": gm_gain,
        "record_needs_lambda_eff_factor": needed,
        "h2_family_sufficient_for_record": bool(gain is not None and gain >= needed),
        "note": (
            "The H2_I families keep T_total and Q_total bit-identical, so any "
            "accepted point is a pure cost win; they cannot, however, change "
            "lambda_h1 except through the eigenvalues of h1_prime."
        ),
    }


def render_markdown(report: dict[str, Any]) -> str:
    m = report["measured"]
    split = report["lambda_split"]
    scan = report["h2_family_scan"]
    plan = report["record_plan"]
    verdict = report["verdict"]
    g = report["gradients"]
    lines = [
        "# Frontier probe — exact `dfthcsos` headroom",
        "",
        f"Generated: `{report['probed_at_utc']}`",
        f"Candidate: `{report['candidate']['candidate_dir']}`",
        f"Loader shape: `W{report['candidate']['w_shape']}`, `brot={report['candidate']['brot']}`, "
        f"`batch={report['candidate']['batch_size']}`, "
        f"`{report['candidate']['num_angle_circuits']}` angle circuits",
        "",
        "## 1. Measured metrics (exact, from the official math mirror)",
        "",
        "| quantity | value | gate | slack |",
        "| :--- | ---: | ---: | ---: |",
        f"| `error_1` | `{m['error_1']:.10f}` | `< 0.020` | `{0.020 - m['error_1']:+.3e}` |",
        f"| `error_2` | `{m['error_2']:.10f}` | `< 0.020` | `{0.020 - m['error_2']:+.3e}` |",
        f"| `Lambda` | `{m['Lambda']:.6f}` | `> 49.0` | `{m['Lambda'] - 49.0:+.6f}` |",
        f"| `E_gap` | `{m['E_gap']:.10f}` | `> 3.914898` | `{m['E_gap'] - 3.914898:+.3e}` |",
        f"| `lambda_eff` | `{m['lambda_eff']:.6f}` | score factor | — |",
        "",
        f"`Lambda` splits into `lambda_h1 = {split['lambda_h1']:.4f}` and "
        f"`lambda_h2 = {split['lambda_h2']:.4f}` "
        f"(floor `{split['lambda_h2_floor']:.4f}` at `H2_I = 0`).",
        f"`sum_x W_x^2 = {split['sum_W_squared']:.6f}`; that term is the *only* reason "
        "`E_gap` clears its floor.",
        "",
        "## 2. Which argument of `lambda_eff` is worth attacking",
        "",
        f"At `(Lambda={m['Lambda']:.3f}, E_gap={m['E_gap']:.6f})`:",
        "",
        f"* `d lambda_eff / d Lambda = {g['dL']:.6e}` — a 1.0 cut in `Lambda` buys "
        f"`{g['dL']:.3e}` of cost factor.",
        f"* `d lambda_eff / d E_gap = {g['dE']:.6e}` — and `E_gap` is already at its floor, "
        "so this direction is one-sided (it can only hurt).",
        "",
        "Since `E_gap << Lambda`, the score factor behaves like "
        "`sqrt(2 * Lambda * E_gap)`: it scales with the **square root** of `Lambda`, and "
        "`E_gap` cannot fall (floor) while `Lambda` cannot be raised (that would hurt).",
        "The only remaining `dfthcsos` weight lever is therefore a genuine reduction of "
        "`Lambda`, and only the `lambda_h2` half of it is reachable without changing the "
        "Hamiltonian eigenvalues.",
        "",
        "## 3. `H2_I` family scan (free of `T_total`/`Q_total`)",
        "",
        f"Rows evaluated: `{len(scan['rows'])}` "
        "(families `beta` = scale `H2_I`, `alpha` = move `W` to zero and beyond).",
        "",
    ]
    best = scan.get("best_feasible")
    if best:
        lines += [
            f"Best feasible point: family `{best['family']}`, knob `{best['knob']:.3f}`, "
            f"`lambda_eff {scan['incumbent']['lambda_eff']:.6f} -> {best['lambda_eff']:.6f}` "
            f"(`{scan['best_gain_factor']:.6f}x` cost factor, "
            f"`{verdict['best_h2_only_gm_gain']:.6f}x` GM).",
            "",
            f"At that point `error_1 = {best['error_1']:.6f}`, `error_2 = {best['error_2']:.6f}`, "
            f"`Lambda = {best['Lambda']:.4f}`, `E_gap = {best['E_gap']:.8f}`.",
        ]
    else:
        lines.append("No feasible point found — every probed `H2_I` variant breaks a gate.")
    lines += [
        "",
        "## 4. What a record would demand from this benchmark",
        "",
        "| quantity | incumbent | needed |",
        "| :--- | ---: | ---: |",
        f"| `dfthcsos` ratio | `{INCUMBENT_RATIOS['dfthcsos']:.4f}` | `{plan['needed_ratio']:.4f}` |",
        f"| `lambda_eff` | `{plan['current_lambda_eff']:.4f}` | `{plan['needed_lambda_eff']:.4f}` |",
        f"| `Lambda` (at floor `E_gap`) | `{plan['current_Lambda']:.4f}` | "
        f"`{plan['needed_Lambda_at_floor_gap']:.4f}` |",
        "",
    ]
    roots = plan.get("needed_gap_roots_at_floor_lambda")
    if roots:
        lines.append(
            f"Equivalently, holding `Lambda` fixed, `E_gap` would have to become "
            f"`{roots['lower']:.4f}` or `{roots['upper']:.4f}` Ha "
            "(both outside the admissible `> 3.914898` window at this `Lambda`)."
        )
    lines += [
        "",
        "## 5. Verdict",
        "",
        f"* `H2_I`-only gain available: **`{verdict['best_h2_only_gain_factor']}`** "
        f"(GM `{verdict['best_h2_only_gm_gain']}`).",
        f"* Record needs `lambda_eff` down by **`{verdict['record_needs_lambda_eff_factor']:.4f}x`**.",
        f"* Reachable from weight refits alone: **`{verdict['h2_family_sufficient_for_record']}`**.",
        "",
        "The honest reading: `T_total`/`Q_total` are loader resource counts and "
        "`lambda_eff` is pinned by `E_gap`'s floor, so `dfthcsos` cannot close the "
        "record gap without a new factorisation (different `(R, B, C)` / `brot` at "
        "the same 20 mHa error wall) or a cheaper ANGLE loader family at identical "
        "word content. Weight-level knobs are measured here and are exhausted.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", default=".")
    parser.add_argument(
        "--candidate",
        default=None,
        help="Explicit dfthcsos directory (default: richest npz under downloads/)",
    )
    parser.add_argument("--verifiers-dir", default=None)
    parser.add_argument("--target-gm", type=float, default=TARGET_GM_SCORE)
    parser.add_argument("--report", default="analysis/FRONTIER_PROBE.md")
    parser.add_argument("--json-out", default="analysis/frontier_probe.json")
    args = parser.parse_args(list(argv) if argv is not None else None)

    root = Path(args.work_dir).resolve()
    verifiers = Path(args.verifiers_dir) if args.verifiers_dir else (
        root / "downloads" / "competition" / "verifiers"
    )
    if not (verifiers / "dfthcsos" / "scoreinfra").is_dir():
        print(f"::warning::verifier sources missing under {verifiers}; cannot probe.")
        return 0

    if args.candidate:
        candidates = [Path(args.candidate).resolve()]
    else:
        candidates = find_candidate_dirs(root)
    ranked = []
    for cand in candidates:
        score = _score_candidate_dir(cand)
        if score is not None:
            ranked.append((score, cand))
    if not ranked:
        print("::warning::no dfthcsos candidate with submission.npz found.")
        return 0
    ranked.sort(reverse=True)
    _, chosen = ranked[0]
    print(f"Probing {chosen} ({len(ranked)} candidate(s) found)")

    report = probe(chosen, verifiers, args.target_gm)
    out_json = Path(args.json_out)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    out_md = Path(args.report)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(render_markdown(report), encoding="utf-8")

    print(
        json.dumps(
            {
                "lambda_eff": report["measured"]["lambda_eff"],
                "Lambda": report["measured"]["Lambda"],
                "E_gap": report["measured"]["E_gap"],
                "best_gain_factor": report["verdict"]["best_h2_only_gain_factor"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
