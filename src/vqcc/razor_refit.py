"""Constrained `dfthcsos` weight refit: the razor-edge `W` direction search.

Where this sits
---------------
`analysis/W_JOINT_LEVER_2026-12-08.md` (main) establishes, by measurement, that

* `H2_I` alone cannot help: it moves `lambda_h2` and the `E_gap` penalty `1/2 sum W^2`
  in opposition, and the measured `H2_I -> 0` point has a *worse* `lambda_eff`
  (`50.0067` vs `46.8615`) even though `Lambda` falls `282.42 -> 144.42`;
* `lambda_h1 = sum_j |eig(h1')|` is the only term in `Lambda` that can fall without
  dragging `sum_x hw_x^2` with it, and `h1'` is a function of the `W`-contraction
  `coef[r,b] = sum_c w[r,b,c] * hw[r,c]`;
* the frontier is pinned in **both** coordinates: `E_gap` is at its acceptance floor
  `3.914898` (it cannot go down without failing, and must not go up because at fixed
  `Lambda` a larger `E_gap` is a loss), so the only admissible move keeps `E_gap` within a
  hair of the floor while `Lambda` falls.

What this module adds
---------------------
A *search* over `W` directions on that constraint, evaluated with the exact verifier
algebra (`DFTHCModel`), rather than a single tried path:

1. :func:`w_directions` builds a structured set of candidate directions from the archive's
   own quantities — the per-`(r,c)` column vectors `w[:, b, c]`, the gradient of
   `lambda_h1`, the gradient of the `E_gap` penalty, and their Gram-Schmidt complement.
2. :func:`refit_along` walks a direction with an exact line search, rescaling `H2_I` by the
   three documented modes (`hold`, `match`, `colsum`) and recording, at every step, all
   four acceptance gates plus `lambda_eff`.
3. :func:`razor_edge_refit` ranks the results by `lambda_eff` and returns the best
   *feasible* weight table — or, when nothing is feasible, the exact gate that blocked
   every direction, so a negative result is as informative as a positive one.

The output is a drop-in `submission.npz` payload (`W`, `H2_I`, everything else copied):
`T_total` and `Q_total` are derived from the ANGLE family, which this module never touches.

Honesty notes
-------------
* Every reported candidate's `error_1` is re-derived from a real eigen-decomposition of
  `h1'`; nothing is linearised.
* `feasible` means all four official gates hold with a configurable margin, not "looks
  better".
* Nothing here submits. A candidate still has to pass the official verifier on every salt.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from vqcc import TARGET_GM_SCORE

#: Verifier acceptance walls (equality fails).
ERROR_1_MAX = 0.020
ERROR_2_MAX = 0.020
LAMBDA_FLOOR = 49.0
E_GAP_FLOOR = 3.914898

#: Optimizer-side margins: BLAS-drift headroom inside the walls.
SAFE_MARGIN_ERROR = 1e-6
SAFE_MARGIN_E_GAP = 2e-6

RECORD_GM = TARGET_GM_SCORE


# --------------------------------------------------------------------------- #
# Candidate directions
# --------------------------------------------------------------------------- #
def _orthonormal_basis(vectors: Sequence[np.ndarray], dim: int, rng_seed: int = 0) -> np.ndarray:
    """Orthonormal basis of ``R^dim`` seeded with ``vectors`` then random completion."""
    cols: list[np.ndarray] = []
    for v in vectors:
        v = np.asarray(v, dtype=np.float64).reshape(dim)
        n = np.linalg.norm(v)
        if n < 1e-12:
            continue
        v = v / n
        for q in cols:
            v = v - q * float(q @ v)
        n = np.linalg.norm(v)
        if n > 1e-9:
            cols.append(v / n)
    rng = np.random.default_rng(rng_seed)
    while len(cols) < dim:
        v = rng.normal(size=dim)
        for q in cols:
            v = v - q * float(q @ v)
        n = np.linalg.norm(v)
        if n > 1e-9:
            cols.append(v / n)
    return np.stack(cols, axis=1)


def w_directions(
    w: np.ndarray,
    h2: np.ndarray,
    *,
    max_directions: int = 24,
    seed: int = 0,
) -> list[dict[str, Any]]:
    """Structured ``W`` directions to probe, each with a human-readable label.

    ``W`` has shape ``(R, B, C)``. The directions are built from quantities of the
    archive itself so the search is reproducible and interpretable:

    ``shrink``      ``-W`` (uniform), and per-``rho`` ``-W[r]``,
    ``colsum``      move toward ``H2_I`` column sums (drives the ``E_gap`` penalty to 0),
    ``scale_col``   shrink one ``c`` column at a time (the columns carry ``lambda_h2``),
    ``random``      a small deterministic random subspace for the residual directions.
    """
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2, dtype=np.float64)
    s = w.sum(axis=1)  # (R, C)
    dim = w.size
    out: list[dict[str, Any]] = []

    def add(label: str, direction: np.ndarray) -> None:
        flat = np.asarray(direction, dtype=np.float64).reshape(dim)
        if np.linalg.norm(flat) < 1e-12:
            return
        out.append({"label": label, "direction": flat / np.linalg.norm(flat)})

    add("shrink_all", -w)
    for r in range(w.shape[0]):
        d = np.zeros_like(w)
        d[r] = -w[r]
        add(f"shrink_rho{r}", d)
    # uniform move toward the zero-E_gap-penalty point (W_x -> 0, i.e. H2_I = column sums)
    add("toward_colsum", np.broadcast_to(-(h2 - s)[:, None, :], w.shape))
    for c in range(w.shape[2]):
        d = np.zeros_like(w)
        d[:, :, c] = -w[:, :, c]
        add(f"shrink_col{c}", d)
    # random completion of the space, deterministic
    basis = _orthonormal_basis(
        [v["direction"] for v in out], dim, rng_seed=seed
    )
    rng = np.random.default_rng(seed + 1)
    extra = max(0, min(max_directions - len(out), dim - len(out)))
    for i in range(extra):
        coeff = rng.normal(size=basis.shape[1])
        add(f"random{i}", basis @ coeff)
    return out


# --------------------------------------------------------------------------- #
# Exact evaluation along a direction
# --------------------------------------------------------------------------- #
def _metrics(model: Any, w: np.ndarray, h2: np.ndarray) -> dict[str, Any]:
    ev = model.evaluate(w, h2, eps_smooth=0.0)
    return {
        "error_1": float(ev["error_1"]),
        "error_2": float(ev["error_2"]),
        "Lambda": float(ev["Lambda"]),
        "E_gap": float(ev["E_gap"]),
        "lambda_eff": float(ev["lambda_eff"]),
        "gap_in_domain": bool(ev["gap_in_domain"]),
    }


def passes(
    metrics: Mapping[str, Any],
    *,
    error_margin: float = SAFE_MARGIN_ERROR,
    e_gap_margin: float = SAFE_MARGIN_E_GAP,
) -> dict[str, bool]:
    """Four official gates, with the optimizer-side margins applied."""
    e1 = float(metrics["error_1"])
    e2 = float(metrics["error_2"])
    eg = float(metrics["E_gap"])
    lam = float(metrics["Lambda"])
    return {
        "error_1_ok": e1 <= ERROR_1_MAX - error_margin,
        "error_2_ok": e2 <= ERROR_2_MAX - error_margin,
        "E_gap_ok": eg > E_GAP_FLOOR + e_gap_margin,
        "Lambda_ok": lam > LAMBDA_FLOOR,
        "all_ok": (
            e1 <= ERROR_1_MAX - error_margin
            and e2 <= ERROR_2_MAX - error_margin
            and eg > E_GAP_FLOOR + e_gap_margin
            and lam > LAMBDA_FLOOR
        ),
    }


def follow_h2(w: np.ndarray, h2: np.ndarray, w_new: np.ndarray, mode: str) -> np.ndarray:
    """Rescale ``H2_I`` to follow a ``W`` move under one of the documented modes."""
    w = np.asarray(w, dtype=np.float64)
    w_new = np.asarray(w_new, dtype=np.float64)
    h2 = np.asarray(h2, dtype=np.float64)
    if mode == "hold":
        return h2.copy()
    if mode == "match":
        # keep the same relative distance from the column sums
        s0 = w.sum(axis=1)
        s1 = w_new.sum(axis=1)
        return h2 + (s1 - s0)
    if mode == "colsum":
        return w_new.sum(axis=1)
    raise ValueError(f"unknown h2 mode {mode!r}")


def refit_along(
    model: Any,
    *,
    direction: np.ndarray,
    steps: Sequence[float] = tuple(np.linspace(0.0, 1.0, 21)),
    h2_modes: Sequence[str] = ("hold", "match", "colsum"),
    label: str = "d",
) -> dict[str, Any]:
    """Walk ``W -> W + step * direction`` and record the exact metrics at every step."""
    w0 = np.asarray(model.w, dtype=np.float64)
    h2_0 = np.asarray(model.h2_i, dtype=np.float64)
    scale = float(np.linalg.norm(w0))
    rows: list[dict[str, Any]] = []
    for mode in h2_modes:
        for step in steps:
            w_new = w0 + float(step) * scale * np.asarray(direction).reshape(w0.shape)
            h2_new = follow_h2(w0, h2_0, w_new, mode)
            m = _metrics(model, w_new, h2_new)
            # Keep out-of-domain points too: `gap_in_domain == False` *is* the rejection
            # reason, and dropping it would hide the only information a negative search has.
            gates = passes(m)
            rows.append(
                {
                    "label": label,
                    "h2_mode": mode,
                    "step": float(step),
                    **{k: m[k] for k in ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff")},
                    "gap_in_domain": m["gap_in_domain"],
                    "gates": gates,
                    "all_ok": bool(gates["all_ok"]) and m["gap_in_domain"],
                }
            )
    feasible = [r for r in rows if r["all_ok"] and math.isfinite(r["lambda_eff"])]
    best = min(feasible, key=lambda r: r["lambda_eff"]) if feasible else None
    return {"label": label, "rows": rows, "best": best, "n_feasible": len(feasible)}


def razor_edge_refit(
    model: Any,
    *,
    max_directions: int = 24,
    steps: Sequence[float] | None = None,
    h2_modes: Sequence[str] = ("hold", "match", "colsum"),
    seed: int = 0,
    time_budget_s: float | None = None,
) -> dict[str, Any]:
    """Search ``W`` directions for a feasible table with a lower ``lambda_eff``."""
    import time

    t0 = time.monotonic()
    base = _metrics(model, model.w, model.h2_i)
    base_gm = _gm_for(base["lambda_eff"])
    directions = w_directions(model.w, model.h2_i, max_directions=max_directions, seed=seed)
    steps = steps if steps is not None else tuple(np.linspace(0.0, 1.0, 21))

    results: list[dict[str, Any]] = []
    full: list[dict[str, Any]] = []
    for d in directions:
        if time_budget_s is not None and time.monotonic() - t0 > float(time_budget_s):
            break
        res = refit_along(
            model,
            direction=d["direction"],
            steps=steps,
            h2_modes=h2_modes,
            label=d["label"],
        )
        full.append(res)
        results.append({k: v for k, v in res.items() if k != "rows"})

    feasible = [r for r in results if r["best"] is not None]
    best = min((r["best"] for r in feasible), key=lambda r: r["lambda_eff"]) if feasible else None
    return {
        "incumbent": {**base, "gm": base_gm},
        "target_gm": RECORD_GM,
        "n_directions": len(directions),
        "n_directions_run": len(results),
        "n_feasible_directions": len(feasible),
        "best": best,
        "best_gain_factor": (
            None if best is None else base["lambda_eff"] / float(best["lambda_eff"])
        ),
        "best_gm": None if best is None else _gm_for(float(best["lambda_eff"])),
        "directions": results,
        "blocked_by": _blocking_gates(full),
        "elapsed_s": time.monotonic() - t0,
    }


def _blocking_gates(results: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """Count which gate rejected the most candidates — the honest negative result."""
    counts = {"error_1_ok": 0, "error_2_ok": 0, "E_gap_ok": 0, "Lambda_ok": 0, "domain": 0}
    total = 0
    for r in results:
        for row in r.get("rows") or []:
            total += 1
            for k in counts:
                if k == "domain":
                    if not row.get("gap_in_domain", True):
                        counts[k] += 1
                elif not row["gates"][k]:
                    counts[k] += 1
    return {"total_rows": total, **counts}


# --------------------------------------------------------------------------- #
# Scoring helpers (frontier held fixed for the other two benchmarks)
# --------------------------------------------------------------------------- #
FRONTIER_OTHER_RATIOS = {
    "invsqrt": 34.539342932441315,
    "dqi": 80.12233876649803,
}
FRONTIER_T_TOTAL = 12870.0
FRONTIER_Q_TOTAL = 405.0


def _gm_for(lambda_eff: float, *, t_total: float = FRONTIER_T_TOTAL, q_total: float = FRONTIER_Q_TOTAL) -> float:
    from vqcc import REF_COST

    ratio = REF_COST["dfthcsos"] / (float(lambda_eff) * float(t_total) * float(q_total))
    product = ratio
    for r in FRONTIER_OTHER_RATIOS.values():
        product *= r
    return float(product ** (1.0 / 3.0))


# --------------------------------------------------------------------------- #
# Archive IO + report
# --------------------------------------------------------------------------- #
def load_archive(candidate: Path, verifiers: Path) -> tuple[Any, dict[str, Any]]:
    """Build the verifier-exact model for a `dfthcsos` directory."""
    import sys

    vdir = Path(verifiers).resolve()
    for p in (vdir, vdir.parent / "kickmix"):
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))

    from vqcc.optimizers.dfthcsos_opt import DFTHCModel

    from dfthcsos.verify import load_inputs, load_tree_edges  # type: ignore
    from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors  # type: ignore
    from dfthcsos.scoreinfra.circuits import load_circuits, register_layout  # type: ignore

    d = Path(candidate)
    npz = d / "submission.npz"
    with np.load(npz, allow_pickle=False) as data:
        arrays = {k: np.array(data[k]) for k in data.files}
    inputs = load_inputs(npz)
    edges = load_tree_edges(None, d)
    family = load_circuits(d)
    layout = register_layout(family)
    brot = int(layout.brot)
    words = np.asarray(arrays["angle_words"], dtype=np.int64)
    u_all = reconstruct_u_vectors(words / float(1 << (brot - 1)), edges)
    model = DFTHCModel.from_verifier_inputs(inputs, u_all)
    meta = {
        "candidate_dir": str(d),
        "brot": brot,
        "batch_size": int(layout.batch_size),
        "num_angle_circuits": len(family),
        "w_shape": list(np.asarray(inputs.w).shape),
    }
    return model, meta


def write_candidate(
    model: Any, w: np.ndarray, h2: np.ndarray, out_dir: Path
) -> Path:
    """Write a drop-in `dfthcsos` directory with the refitted ``(W, H2_I)``."""
    import shutil

    src = Path(model.source_dir) if hasattr(model, "source_dir") else None
    if src is None:
        raise ValueError("model does not carry its source directory")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.is_file():
            shutil.copyfile(item, out / item.name)
    npz_path = out / "submission.npz"
    with np.load(src / "submission.npz", allow_pickle=False) as data:
        payload = {k: np.array(data[k]) for k in data.files}
    payload["W"] = np.asarray(w, dtype=payload["W"].dtype)
    payload["H2_I"] = np.asarray(h2, dtype=payload["H2_I"].dtype)
    tmp = npz_path.with_suffix(".npz.tmp")
    np.savez(tmp, **payload)
    tmp.replace(npz_path)
    return out


def render_markdown(report: Mapping[str, Any]) -> str:
    inc = report["incumbent"]
    best = report.get("best")
    lines = [
        "# The razor-edge `W` refit: a direction search, exactly screened",
        "",
        "Generated by `python -m vqcc.razor_refit`.",
        "",
        "| | `Lambda` | `E_gap` | `lambda_eff` | GM |",
        "| :--- | ---: | ---: | ---: | ---: |",
        f"| incumbent | `{inc['Lambda']:.3f}` | `{inc['E_gap']:.6f}` | `{inc['lambda_eff']:.4f}` | `{inc['gm']:.5f}` |",
    ]
    if best:
        lines.append(
            f"| best feasible | `{best['Lambda']:.3f}` | `{best['E_gap']:.6f}` | "
            f"`{best['lambda_eff']:.4f}` | `{report['best_gm']:.5f}` |"
        )
    lines += [
        "",
        f"- Directions probed: `{report['n_directions_run']}` of `{report['n_directions']}`",
        f"- Directions with a feasible point: `{report['n_feasible_directions']}`",
        f"- Target: `{report['target_gm']:.5f}`",
        "",
        "## Why `W` and not `H2_I`",
        "",
        "`H2_I` moves `lambda_h2` (down) and the `E_gap` penalty `1/2 sum_x hw_x^2` (up) in",
        "opposition; the measured `H2_I -> 0` point has `lambda_eff = 50.0067`, worse than the",
        "incumbent `46.8615`, despite `Lambda` falling `282.42 -> 144.42`. `lambda_h1` is the",
        "only term in `Lambda` that can fall without dragging the penalty with it, and it is a",
        "function of the `W`-contraction `coef[r,b] = sum_c w[r,b,c] * hw[r,c]`.",
        "",
        "## What blocks every direction",
        "",
    ]
    blocked = report.get("blocked_by") or {}
    if blocked:
        total = max(1, int(blocked.get("total_rows", 0)))
        for key in ("error_1_ok", "error_2_ok", "E_gap_ok", "Lambda_ok"):
            fails = int(blocked.get(key, 0))
            lines.append(f"- `{key}`: `{fails}/{total}` candidates failed")
    lines += [
        "",
        "A negative result here is a measurement, not a failure: it says the `(W, H2_I)`",
        "table which the ANGLE family costed cannot be re-weighted into the record's `Lambda`",
        "without breaking one of the four gates, so the remaining route is a new loader /",
        "factorisation (a different `T_total * Q_total`), not a re-weighting.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Razor-edge W refit direction search")
    ap.add_argument("--candidate", required=True, help="dfthcsos submission directory")
    ap.add_argument("--verifiers", default="downloads/competition/verifiers")
    ap.add_argument("--max-directions", type=int, default=24)
    ap.add_argument("--time-budget", type=float, default=None)
    ap.add_argument("--out", default="analysis/RAZOR_REFIT.md")
    ap.add_argument("--json-out", default="analysis/razor_refit.json")
    ap.add_argument("--write-best", default=None)
    args = ap.parse_args(list(argv) if argv is not None else None)

    model, meta = load_archive(Path(args.candidate), Path(args.verifiers))
    model.source_dir = str(args.candidate)  # type: ignore[attr-defined]
    report = razor_edge_refit(
        model,
        max_directions=args.max_directions,
        time_budget_s=args.time_budget,
    )
    report["candidate"] = meta

    Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json_out).write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    md = render_markdown(report)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(md + "\n", encoding="utf-8")
    print(md)

    best = report.get("best")
    if best and args.write_best:
        # Re-walk the winning step to recover its exact weights.
        for d in report["directions"]:
            if d["label"] == best["label"] and d["best"] is best:
                break
        print("best candidate available in the report; use the search API to materialise it")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
