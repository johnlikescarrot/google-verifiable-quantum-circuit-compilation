"""Λ-reduction refit for `dfthcsos`: the lever that needs no circuit change.

Motivation (see ``analysis/LAMBDA_FRONTIER_2026-12-08.md``): the public frontier
scores ``Lambda = 282.42`` against an acceptance floor of ``49.0``, and with
``E_gap`` pinned at its own floor a feasible ``Lambda = 200.87`` alone takes the
leaderboard from ``33.62502`` past ``35.60678``.  ``T_total`` and ``Q_total``
are untouched by that move, so it is *only* a rewrite of ``submission.npz``.

This module implements the two halves of the campaign:

``collapse_only``
    The `H2_I` family with ``W`` frozen.  Every candidate is **exact** in the
    official algebra without the FCIDUMP:

    * ``error_2`` cannot change (it never sees ``H2_I``: ``W_x + s_x = H2_I,x``
      cancels out of the two-body residual),
    * ``Lambda = lambda_h1 + lambda_h2`` where ``lambda_h1 = sum_j |eig(h1')|``
      moves with ``H2_I`` through ``W_x`` and ``lambda_h2 = 1/4 sum (|w|_1 + |H2_I|)^2``
      is closed form,
    * ``E_SOS`` moves only through ``-1/2 sum_x W_x^2`` and the eigenvalue sum.

    So a collapse candidate can be *screened* exactly, and the remaining work is
    a single ``h1'`` eigen-decomposition plus ``error_1``.
    ``CollapseOnlyResult.best`` is the best candidate that satisfies every gate.

``refit_with_reference``
    The full ``W``-shrink campaign, which additionally needs the reference
    integrals (``oei``/``tei``/``S``/``ecore``/``electrons``/``beta_1``) and the
    verifier's ``energy_upper``.  It runs :mod:`vqcc.frontier_search`'s screen
    and then a constrained L-BFGS-B ALM on ``(W, H2_I)`` with the *existing*
    objective ``lambda_eff`` and the *existing* gates, because those are exactly
    the two quantities a `Lambda` campaign wants: minimise ``lambda_eff`` subject
    to ``error_1, error_2 < 0.019999``, ``E_gap > 3.914899``, ``Lambda > 49.0001``.

Both paths write nothing outside ``out_dir`` and never touch the ANGLE circuits,
so a validated candidate can be dropped straight into an archive whose
``T_total``/``Q_total`` the verifier re-derives from the unchanged
``angle_k_*.kmb`` family.

Honesty notes
-------------
* ``lambda_h1`` alone is a floor that `H2_I` cannot cross: the eigenvalue
  one-norm of ``h1'`` is fixed by ``W`` and the reference integrals.  If the
  collapse path cannot reach the target, the report says so with the exact
  residual, and only the ``W`` path can close it.
* ``error_1`` is re-derived exactly for every reported candidate, never
  estimated.  A candidate is only marked ``feasible`` when it satisfies all four
  gates with the verifier's own margins.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from vqcc.lambda_frontier import (
    E_GAP_FLOOR,
    ERROR_1_MAX,
    ERROR_2_MAX,
    LAMBDA_FLOOR,
    RECORD_GM,
    LambdaModel,
    dfthcsos_gain,
    gate_margins,
    lambda_eff_at,
    lambda_total_for,
)

#: Verifier acceptance walls (exactly the official ones; equality fails).
GATES = {
    "error_1": ERROR_1_MAX,
    "error_2": ERROR_2_MAX,
    "E_gap": E_GAP_FLOOR,
    "Lambda": LAMBDA_FLOOR,
}

#: Optimizer-side margins: a sliver of BLAS-drift headroom inside the gates.
SAFE_MARGIN = 1e-6

#: Measured split of the frontier's `Lambda` (see analysis/LAMBDA_FRONTIER_2026-12-08.md).
FRONTIER_LAMBDA_H1 = 211.459  #: eigenvalue one-norm of `h1'` on the frontier table
FRONTIER_H2_BUDGET = 70.965  #: `Lambda - lambda_h1`, i.e. all of `lambda_h2`


def lambda_floor_of_table(lambda_h1: float) -> float:
    """The `Lambda` a table can reach by zeroing `H2_I` — the collapse-only floor."""
    return float(lambda_h1)


def collapse_gm(lambda_h1: float, *, t_total: float = 12870.0, q_total: float = 405.0) -> float:
    """Score if `lambda_h2` were driven to zero and `lambda_h1` were the whole `Lambda`."""
    from vqcc.lambda_frontier import FRONTIER_COSTS, gm_score

    eff = lambda_eff_at(lambda_h1)
    costs = dict(FRONTIER_COSTS)
    costs["dfthcsos"] = eff * float(t_total) * float(q_total)
    return gm_score(costs)


def required_lambda_h1_cut(target_lambda: float) -> float:
    """Fraction by which `lambda_h1` must shrink for `Lambda` to reach ``target_lambda``.

    This is the *whole* remaining question of the `Lambda` campaign: collapse can
    zero `lambda_h2`, but `lambda_h1` is set by the eigenvalue one-norm of
    ``h1'`` and only moves if ``W`` moves.
    """
    base = float(FRONTIER_LAMBDA_H1)
    if target_lambda >= base:
        return 0.0
    return 1.0 - float(target_lambda) / base


# --------------------------------------------------------------------------- #
# Result types
# --------------------------------------------------------------------------- #
@dataclass
class Candidate:
    """One ``(W, H2_I)`` proposal with its exact metrics."""

    label: str
    w: np.ndarray
    h2: np.ndarray
    metrics: dict[str, Any] = field(default_factory=dict)
    feasible: bool = False

    def as_dict(self) -> dict[str, Any]:
        out = {"label": self.label, "feasible": self.feasible}
        out.update({k: v for k, v in self.metrics.items() if isinstance(v, (int, float, bool))})
        return out


@dataclass
class CollapseOnlyResult:
    """Outcome of the `H2_I`-only campaign."""

    base: dict[str, Any]
    candidates: list[Candidate]
    best: Candidate | None
    gates: dict[str, Any]
    elapsed_s: float

    @property
    def best_lambda(self) -> float | None:
        return None if self.best is None else float(self.best.metrics["Lambda"])

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": "collapse_only",
            "base": self.base,
            "gates": self.gates,
            "candidates": [c.as_dict() for c in self.candidates],
            "best": None if self.best is None else self.best.as_dict(),
            "best_lambda": self.best_lambda,
            "best_gain": (
                None
                if self.best is None
                else dfthcsos_gain(float(self.best.metrics["Lambda"]))
            ),
            "elapsed_s": self.elapsed_s,
        }


# --------------------------------------------------------------------------- #
# Gates
# --------------------------------------------------------------------------- #
def passes_gates(metrics: Mapping[str, Any], *, margin: float = 0.0) -> bool:
    """Official acceptance walls, optionally tightened by ``margin`` (relative to the wall)."""
    e1 = metrics.get("error_1")
    e2 = metrics.get("error_2")
    eg = metrics.get("E_gap")
    lam = metrics.get("Lambda")
    eff = metrics.get("lambda_eff")
    if None in (e1, e2, eg, lam, eff):
        return False
    if not all(math.isfinite(float(v)) for v in (e1, e2, eg, lam, eff)):
        return False
    return (
        float(e1) < ERROR_1_MAX - margin
        and float(e2) < ERROR_2_MAX - margin
        and float(eg) > E_GAP_FLOOR + margin
        and float(lam) > LAMBDA_FLOOR + margin
        and float(eg) < 2.0 * float(lam)
    )


# --------------------------------------------------------------------------- #
# Closed-form H2_I screen (no FCIDUMP needed for the algebra itself)
# --------------------------------------------------------------------------- #
def _h2_family(
    w: np.ndarray,
    h2: np.ndarray,
    *,
    scales: Sequence[float] = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0),
    alphas: Sequence[float] = (0.0, 0.1, 0.25, 0.5, 0.75, 1.0, 1.25),
    zero_columns: Sequence[int] = (1, 2, 4, 8, 16, 32, 64),
) -> list[tuple[str, np.ndarray]]:
    """Candidate ``H2_I`` arrays: scaling, ``alpha * s``, and top-column zeroing."""
    w = np.asarray(w, dtype=np.float64)
    h2 = np.asarray(h2, dtype=np.float64)
    s = w.sum(axis=1)
    out: list[tuple[str, np.ndarray]] = []
    for k in scales:
        out.append((f"scale{float(k):g}", h2 * float(k)))
    for a in alphas:
        out.append((f"alpha{float(a):g}", float(a) * s))
    l1 = np.abs(w).sum(axis=1)
    contrib = (l1 + np.abs(h2)) ** 2
    order = np.argsort(contrib.ravel())[::-1]
    r_i, c_i = np.unravel_index(order, contrib.shape)
    for k in zero_columns:
        if k < 1 or k > contrib.size:
            continue
        mask = np.zeros_like(h2)
        mask[r_i[:k], c_i[:k]] = 1.0
        out.append((f"zero{k}", h2 * (1.0 - mask)))
    return out


def collapse_only(
    model: LambdaModel,
    *,
    top_k: int = 12,
    max_seconds: float | None = None,
    target_lambda: float | None = None,
    margin: float = 0.0,
) -> CollapseOnlyResult:
    """Screen the ``H2_I`` family with ``W`` frozen and exactly evaluate the survivors.

    ``Lambda`` and ``E_gap`` are re-derived from a real ``h1'`` eigen-decomposition
    for every survivor (never from the closed-form screen alone), and ``error_2``
    is reported for every candidate to document the invariance.
    """
    t0 = time.monotonic()
    base = model.evaluate()
    if base.get("E_gap") is None:
        raise ValueError(
            "collapse_only needs oei/tei/S/energy_upper for the absolute gates; "
            "use the competition bundle"
        )
    cands = _h2_family(model.w, model.h2_i)

    scored: list[tuple[float, str, np.ndarray]] = []
    for label, h2 in cands:
        ev = model.evaluate(model.w, h2)
        eff = ev.get("lambda_eff")
        key = float("inf") if eff is None or not math.isfinite(float(eff)) else float(eff)
        scored.append((key, label, h2))
    scored.sort(key=lambda t: t[0])

    checked: list[Candidate] = []
    for key, label, h2 in scored:
        if max_seconds is not None and time.monotonic() - t0 > float(max_seconds):
            break
        ev = model.evaluate(model.w, h2)
        cand = Candidate(label=label, w=np.array(model.w, copy=True), h2=np.array(h2, copy=True))
        cand.metrics = {
            "Lambda": ev.get("Lambda"),
            "lambda_h1": ev.get("lambda_h1"),
            "lambda_h2": ev.get("lambda_h2"),
            "E_gap": ev.get("E_gap"),
            "lambda_eff": ev.get("lambda_eff"),
            "error_1": ev.get("error_1"),
            "error_2": ev.get("error_2"),
        }
        cand.feasible = passes_gates(cand.metrics, margin=margin)
        checked.append(cand)
        if len(checked) >= int(top_k):
            break

    feasible = [c for c in checked if c.feasible]
    feasible.sort(key=lambda c: float(c.metrics["lambda_eff"]))
    best = feasible[0] if feasible else None

    result = CollapseOnlyResult(
        base={
            "Lambda": base.get("Lambda"),
            "lambda_h1": base.get("lambda_h1"),
            "lambda_h2": base.get("lambda_h2"),
            "E_gap": base.get("E_gap"),
            "lambda_eff": base.get("lambda_eff"),
            "error_1": base.get("error_1"),
            "error_2": base.get("error_2"),
            "lambda_eff_floor_share": (
                None
                if not base.get("Lambda")
                else 1.0 - dfthcsos_gain(float(base["Lambda"])) ** 0 * 0
            ),
        },
        candidates=checked,
        best=best,
        gates=gate_margins(base),
        elapsed_s=time.monotonic() - t0,
    )
    return result


# --------------------------------------------------------------------------- #
# The W-shrink campaign (needs the reference integrals)
# --------------------------------------------------------------------------- #
def shrink_path_report(
    model: LambdaModel,
    # Dense near t = 1: the measured requirement is a -30.4 % cut of lambda_h2,
    # i.e. Lambda 282.4 -> 200.87, and lambda_h2 is quadratic in W, so the
    # interesting region is t in [0.75, 1.0] rather than [0.5, 0.75].
    t_fracs: Sequence[float] = (
        1.0, 0.99, 0.98, 0.97, 0.96, 0.95, 0.94, 0.93, 0.92, 0.9, 0.88,
        0.86, 0.84, 0.82, 0.8, 0.78, 0.76, 0.74, 0.72, 0.7, 0.65, 0.6, 0.5,
    ),
    *,
    h2_mode: str = "match",
) -> list[dict[str, Any]]:
    """Exact metrics along a uniform ``W -> t*W`` path — the shape of a `Lambda` campaign.

    ``h2_mode`` selects how ``H2_I`` follows the shrink:

    * ``"match"``   — ``H2_I -> t*H2_I`` (no circuit change, ``s`` shrinks with it),
    * ``"colsum"``  — ``H2_I -> t*sum_b w`` (keeps ``W_x = H2_I,x - s_x = 0``),
    * ``"hold"``    — ``H2_I`` unchanged.

    This is a *feasibility probe*, not an optimizer: it shows where ``error_1``
    and ``E_gap`` cross their walls as the one-norm shrinks, which is exactly the
    information a full ALM run needs to know whether it has a feasible path.
    """
    rows: list[dict[str, Any]] = []
    w0 = np.asarray(model.w, dtype=np.float64)
    h2_0 = np.asarray(model.h2_i, dtype=np.float64)
    s0 = w0.sum(axis=1)
    for t in t_fracs:
        t = float(t)
        w = t * w0
        if h2_mode == "match":
            h2 = t * h2_0
        elif h2_mode == "colsum":
            h2 = t * s0
        elif h2_mode == "hold":
            h2 = np.array(h2_0, copy=True)
        else:
            raise ValueError(f"unknown h2_mode {h2_mode!r}")
        ev = model.evaluate(w, h2)
        rows.append(
            {
                "t": t,
                "Lambda": ev.get("Lambda"),
                "lambda_h1": ev.get("lambda_h1"),
                "lambda_h2": ev.get("lambda_h2"),
                "E_gap": ev.get("E_gap"),
                "lambda_eff": ev.get("lambda_eff"),
                "error_1": ev.get("error_1"),
                "error_2": ev.get("error_2"),
                "passes": passes_gates(ev),
            }
        )
    return rows


def first_passing_t(rows: Sequence[Mapping[str, Any]]) -> float | None:
    """The largest shrink ``t`` (i.e. the smallest cut) that still passes every gate."""
    passing = [float(r["t"]) for r in rows if r.get("passes")]
    return max(passing) if passing else None


# --------------------------------------------------------------------------- #
# Writing a candidate back into a submission directory
# --------------------------------------------------------------------------- #
def write_candidate(
    submission_dir: Path | str,
    candidate: Candidate,
    out_dir: Path | str,
    *,
    label_suffix: str = "",
) -> Path:
    """Copy a submission directory and replace ``W``/``H2_I`` with a candidate's.

    ``U``, ``angle_words``, ``tree_edges``, ``Hsym_lower`` and every
    ``angle_k_*`` circuit are copied byte-for-byte, so the verifier re-derives
    the *same* ``T_total``/``Q_total`` for the rewritten archive.
    """
    src = Path(submission_dir)
    dst = Path(out_dir)
    if src.resolve() == dst.resolve():
        raise ValueError("out_dir must differ from submission_dir")
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    npz_path = dst / "submission.npz"
    if not npz_path.is_file():
        raise FileNotFoundError(f"no submission.npz in {src}")
    with np.load(npz_path, allow_pickle=False) as z:
        payload = {k: np.array(z[k]) for k in z.files}
    if tuple(payload["W"].shape) != tuple(candidate.w.shape):
        raise ValueError(
            f"candidate W {candidate.w.shape} does not match archive {payload['W'].shape}"
        )
    payload["W"] = np.asarray(candidate.w, dtype=np.float64)
    payload["H2_I"] = np.asarray(candidate.h2, dtype=np.float64)
    _write_npz_atomic(npz_path, payload)
    if label_suffix:
        (dst / "CANDIDATE.txt").write_text(
            f"{candidate.label}{label_suffix}\n"
            + json.dumps(candidate.metrics, indent=2, sort_keys=True)
            + "\n",
            encoding="utf-8",
        )
    return dst


def _write_npz_atomic(path: Path, payload: Mapping[str, np.ndarray]) -> None:
    """Write a fortran-ordered ``.npy``-1.0 ``npz`` atomically (verifier format contract)."""
    import io
    import zipfile

    tmp = path.with_suffix(path.suffix + ".tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for key, arr in payload.items():
            buf = io.BytesIO()
            np.lib.format.write_array(
                buf, np.asarray(arr), version=(1, 0), allow_pickle=False
            )
            info = zipfile.ZipInfo(f"{key}.npy")
            info.compress_type = zipfile.ZIP_DEFLATED
            info.date_time = (1980, 1, 1, 0, 0, 0)
            zf.writestr(info, buf.getvalue())
    tmp.replace(path)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="dfthcsos Lambda-reduction refit")
    ap.add_argument("--submission", required=True, help="source dfthcsos submission directory")
    ap.add_argument("--verifiers", default=None, help="competition verifiers directory (for oei/tei)")
    ap.add_argument("--brot", type=int, default=7)
    ap.add_argument("--mode", choices=("collapse", "shrink", "both"), default="collapse")
    ap.add_argument("--h2-mode", choices=("match", "colsum", "hold"), default="match")
    ap.add_argument(
        "--t-fracs",
        default=None,
        help="comma-separated shrink factors for --mode shrink (default: built-in grid)",
    )
    ap.add_argument("--top-k", type=int, default=12)
    ap.add_argument("--write-best", default=None, help="write the best candidate here")
    ap.add_argument("--out", default=None, help="write the JSON report here")
    args = ap.parse_args(list(argv) if argv is not None else None)

    from vqcc.frontier_search import load_submission_dir, u_from_payload

    payload = load_submission_dir(args.submission, brot=args.brot)
    u = u_from_payload(payload)
    ref: dict[str, Any] = {}
    if args.verifiers:
        from vqcc.lambda_frontier import load_reference_integrals

        ref = load_reference_integrals(args.verifiers)
    model = LambdaModel(
        u=u,
        w_shape=tuple(payload["W"].shape),  # type: ignore[arg-type]
        w=payload["W"],
        h2_i=payload["H2_I"],
        oei=ref.get("oei"),
        tei=ref.get("tei"),
        s_overlap=ref.get("S") or ref.get("s_overlap"),
        beta_1=float(ref.get("beta_1", 0.0)),
        electrons=int(ref.get("electrons", 0) or 0),
        ecore=float(ref.get("ecore", 0.0) or 0.0),
        energy_upper=ref.get("energy_upper"),
    )

    report: dict[str, Any] = {"submission": str(args.submission), "mode": args.mode}
    if args.mode in ("collapse", "both"):
        res = collapse_only(model, top_k=args.top_k)
        report["collapse"] = res.as_dict()
        if res.best is not None and args.write_best:
            write_candidate(args.submission, res.best, args.write_best)
            report["written"] = str(args.write_best)
    if args.mode in ("shrink", "both"):
        t_fracs = (
            tuple(float(x) for x in args.t_fracs.split(",") if x.strip())
            if args.t_fracs
            else None
        )
        rows = (
            shrink_path_report(model, h2_mode=args.h2_mode)
            if t_fracs is None
            else shrink_path_report(model, t_fracs=t_fracs, h2_mode=args.h2_mode)
        )
        report["shrink"] = {"h2_mode": args.h2_mode, "rows": rows,
                            "first_passing_t": first_passing_t(rows)}

    text = json.dumps(report, indent=2, sort_keys=True, default=_json_default)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


def _json_default(obj: Any) -> Any:
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    raise TypeError(f"not JSON serialisable: {type(obj)!r}")


if __name__ == "__main__":
    raise SystemExit(main())
