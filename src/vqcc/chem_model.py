"""Local, verifier-faithful DFTHC-SOS scoring model (no kickmix, no JAX).

``score = lambda_eff * T_total * Q_total`` where

* ``lambda_eff`` comes from the angle words the ``ANGLE_k`` family loads
  (``dfthcsos.scoreinfra.dfthc_math``, vendored verbatim under
  ``competition/verifier_src``);
* ``T_total`` = ANGLES Toffolis + ``SpinFreeData_V1`` state-prep + Givens
  (``dfthcsos.scoreinfra.costs_prepare``);
* ``Q_total`` = persistent state-prep qubits + angle-word registers + the
  *maximum* of the temporary workspaces (shared, not summed).

Everything here mirrors ``dfthcsos.verify.resource_costs`` / ``heuristic_costs``
so cost moves can be evaluated in milliseconds instead of a full verifier run.
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[2]
VERIFIER_SRC = REPO / "competition" / "verifier_src"

ORBITALS = 76
RANK_R = 9
BASES_B = 127
COPIES_C = 45
BROT = 15
KEEP_BITS = 10
E_GAP_FLOOR = 3.914898
LAMBDA_FLOOR = 49.0
ERROR_1_THRESHOLD = 0.020
ERROR_2_THRESHOLD = 0.020
QUBIT_CAP = 128
REF_COST_CHEM = 3355599588.3155365


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def ensure_package() -> None:
    """Import ``dfthcsos.scoreinfra.*`` from the vendored verifier sources."""
    if str(VERIFIER_SRC) not in sys.path:
        sys.path.insert(0, str(VERIFIER_SRC))
    pkg = VERIFIER_SRC / "dfthcsos"
    if "dfthcsos" not in sys.modules:
        mod = _load_module("dfthcsos", pkg / "__init__.py")
        pkg_sub = pkg / "scoreinfra"
        _load_module("dfthcsos.scoreinfra", pkg_sub / "__init__.py")
        setattr(mod, "scoreinfra", sys.modules["dfthcsos.scoreinfra"])
    for sub in ("reference", "dfthc_math", "costs_prepare", "circuits"):
        key = f"dfthcsos.scoreinfra.{sub}"
        if key not in sys.modules:
            mod = _load_module(key, pkg / "scoreinfra" / f"{sub}.py")
            setattr(sys.modules["dfthcsos.scoreinfra"], sub, mod)


def dfthc_math():
    ensure_package()
    return sys.modules["dfthcsos.scoreinfra.dfthc_math"]


def costs_prepare():
    ensure_package()
    return sys.modules["dfthcsos.scoreinfra.costs_prepare"]


def reference() -> dict[str, Any]:
    ensure_package()
    ref_mod = sys.modules["dfthcsos.scoreinfra.reference"]
    for cand in (
        REPO / "downloads" / "competition" / "verifiers" / "dfthcsos" / "FeMoCo76o113e.fcidump",
        REPO / "competition" / "fcidump" / "FeMoCo76o113e.fcidump",
    ):
        if cand.is_file():
            return ref_mod.load_reference(cand)
    raise FileNotFoundError("FeMoCo76o113e.fcidump not present (run the probe/bridge first)")


def upper_energy() -> float:
    ensure_package()
    return float(sys.modules["dfthcsos.scoreinfra.reference"].UPPER_ENERGY)


def fixed_shifts() -> dict[str, np.ndarray]:
    ensure_package()
    return sys.modules["dfthcsos.scoreinfra.reference"].load_fixed_shifts()


# ------------------------------------------------------------------- trees


def balanced_tree_edges(num_orbitals: int = ORBITALS) -> np.ndarray:
    """Parent-before-child balanced binary tree over ``num_orbitals`` leaves.

    The Givens circuit applies ``N - 1`` rotations; any spanning tree rooted at 0
    works, and a balanced tree keeps the depth (and word bit patterns) small.
    """
    edges: list[tuple[int, int]] = []

    def build(lo: int, hi: int) -> int:
        if lo == hi:
            return lo
        mid = (lo + hi) // 2
        left = build(lo, mid)
        right = build(mid + 1, hi)
        edges.append((left, right))
        return left

    build(0, num_orbitals - 1)
    # ``build`` appends children before parents (post-order); reorder root-first.
    order: list[tuple[int, int]] = []
    seen = {0}
    pending = list(edges)
    while pending:
        progressed = False
        for e in list(pending):
            if e[0] in seen and e[1] not in seen:
                order.append(e)
                seen.add(e[1])
                pending.remove(e)
                progressed = True
        if not progressed:
            raise RuntimeError("tree construction failed")
    return np.array(order, dtype=np.int64)


# --------------------------------------------------------------- score model


@dataclass(frozen=True)
class ChemCost:
    lambda_eff: float
    T_angles: float
    T_heuristic: float
    T_total: float
    Q_persistent: int
    Q_temporary: int
    Q_total: int
    angles_qubits: int
    error_1: float
    error_2: float
    e_gap: float
    Lambda: float
    gap_in_domain: bool
    feasible: bool
    reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def cost(self) -> float:
        return self.lambda_eff * self.T_total * self.Q_total

    @property
    def ratio(self) -> float:
        c = self.cost
        return REF_COST_CHEM / c if c > 0 else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {
            "lambda_eff": self.lambda_eff,
            "T_angles": self.T_angles,
            "T_heuristic": self.T_heuristic,
            "T_total": self.T_total,
            "Q_persistent": self.Q_persistent,
            "Q_temporary": self.Q_temporary,
            "Q_total": self.Q_total,
            "angles_qubits": self.angles_qubits,
            "error_1": self.error_1,
            "error_2": self.error_2,
            "e_gap": self.e_gap,
            "Lambda": self.Lambda,
            "gap_in_domain": self.gap_in_domain,
            "feasible": self.feasible,
            "reasons": list(self.reasons),
            "cost": self.cost,
            "ratio": self.ratio,
        }


def angles_costs(angles_qubits: int, toffoli_per_pass: float, passes: int = 2) -> dict[str, float]:
    """ANGLE_k family cost: two passes (U_T and U_T^dagger) of the loaded words."""
    return {
        "toffoli_per_pass": float(toffoli_per_pass),
        "toffoli": float(passes) * float(toffoli_per_pass),
        "qubits": int(angles_qubits),
    }


def heuristic_costs(
    num_orbitals: int = ORBITALS,
    rank_r: int = RANK_R,
    bases_b: int = BASES_B,
    ensemble_c: int = COPIES_C,
    brot: int = BROT,
) -> dict[str, int]:
    """Verbatim port of ``dfthcsos.verify.heuristic_costs``."""
    model = costs_prepare().SpinFreeData_V1(
        R=int(rank_r), B=int(bases_b), C=int(ensemble_c), N=int(num_orbitals),
        chi=KEEP_BITS, beta=int(brot),
    )
    oq = model.outer_state_prep_qubit_cost()
    iq = model.inner_state_prep_qubit_cost()
    costs = {
        "outer_state_prep_toffoli": int(model.outer_state_prep()),
        "inner_state_prep_toffoli": int(model.inner_state_prep()),
        "givens_rotations_toffoli": int(model.givens_rotations()),
        "outer_state_prep_persistent_qubits": int(oq["persistent"]),
        "outer_state_prep_temporary_qubits": int(oq["temporary"]),
        "inner_state_prep_persistent_qubits": int(iq["persistent"]),
        "inner_state_prep_temporary_qubits": int(iq["temporary"]),
    }
    costs["persistent_qubits"] = (
        costs["outer_state_prep_persistent_qubits"] + costs["inner_state_prep_persistent_qubits"]
    )
    costs["temporary_qubits"] = max(
        costs["outer_state_prep_temporary_qubits"], costs["inner_state_prep_temporary_qubits"]
    )
    costs["toffoli"] = (
        costs["outer_state_prep_toffoli"]
        + costs["inner_state_prep_toffoli"]
        + costs["givens_rotations_toffoli"]
    )
    costs["qubits"] = costs["persistent_qubits"] + costs["temporary_qubits"]
    return costs


def resource_costs(angles_qubits: int, toffoli_per_pass: float, *, brot: int = BROT,
                   rank_r: int = RANK_R, bases_b: int = BASES_B, ensemble_c: int = COPIES_C,
                   num_orbitals: int = ORBITALS, passes: int = 2) -> dict[str, Any]:
    """Verbatim port of ``dfthcsos.verify.resource_costs``."""
    angles = angles_costs(angles_qubits, toffoli_per_pass, passes)
    heuristic = heuristic_costs(num_orbitals, rank_r, bases_b, ensemble_c, brot)
    persistent = heuristic["persistent_qubits"] + angles["qubits"]
    temporary = max(heuristic["temporary_qubits"], 0)
    return {
        "angles_toffoli_per_pass": angles["toffoli_per_pass"],
        "angles_toffoli": angles["toffoli"],
        "angles_qubits": angles["qubits"],
        "heuristic_toffoli": heuristic["toffoli"],
        "heuristic_persistent_qubits": heuristic["persistent_qubits"],
        "heuristic_temporary_qubits": heuristic["temporary_qubits"],
        "persistent_qubits": persistent,
        "temporary_qubits": temporary,
        "toffoli": angles["toffoli"] + heuristic["toffoli"],
        "qubits": persistent + temporary,
    }


def score_words(
    angle_words: np.ndarray,
    params: dict[str, np.ndarray],
    *,
    angles_qubits: int = 405,
    toffoli_per_pass: float = 6435.0,
    passes: int = 2,
    ref: dict[str, Any] | None = None,
    tree_edges: np.ndarray | None = None,
    brot: int = BROT,
) -> ChemCost:
    """Full chemistry cost for a factorization plus the integer angle words."""
    dm = dfthc_math()
    if ref is None:
        ref = reference()
    w = np.asarray(params["W"], dtype=np.float64)
    W = np.asarray(params["H2_I"], dtype=np.float64) - np.sum(w, axis=1)
    shifts = fixed_shifts()
    merged = dict(params)
    merged.update(shifts)
    S = np.asarray(dm.symmetric_from_lower(merged["Hsym_lower"], np.shape(params["U"])[-1]), dtype=np.float64)
    beta_1 = float(merged["H1_I"]) - 0.5 * float(np.trace(S))
    if tree_edges is None:
        tree_edges = np.asarray(params["tree_edges"])
    metrics = dm.evaluate_dfthc_angle_words(
        np.asarray(angle_words), w, W, S, beta_1, ref,
        brot=brot, tree_edges=tree_edges, energy_upper=upper_energy(),
    )
    res = resource_costs(angles_qubits, toffoli_per_pass, brot=brot,
                         rank_r=w.shape[0], bases_b=w.shape[1], ensemble_c=w.shape[2])
    lam = float(metrics["lambda_eff"])
    reasons: list[str] = []
    if not float(metrics["error_1"]) <= ERROR_1_THRESHOLD:
        reasons.append(f"error_1={1e3 * float(metrics['error_1']):.4f} mHa")
    if not float(metrics["error_2"]) <= ERROR_2_THRESHOLD:
        reasons.append(f"error_2={1e3 * float(metrics['error_2']):.4f} mHa")
    if not bool(metrics["gap_in_domain"]) or not math.isfinite(lam):
        reasons.append("E_gap outside (0, 2 Lambda)")
    if float(metrics["Lambda"]) <= LAMBDA_FLOOR:
        reasons.append(f"Lambda={float(metrics['Lambda']):.6f} <= {LAMBDA_FLOOR}")
    if float(metrics["e_gap"]) <= E_GAP_FLOOR:
        reasons.append(f"E_gap={float(metrics['e_gap']):.9f} <= {E_GAP_FLOOR}")
    if int(angles_qubits) > QUBIT_CAP:
        reasons.append(f"angles_qubits={angles_qubits} > {QUBIT_CAP}")
    return ChemCost(
        lambda_eff=lam,
        T_angles=res["angles_toffoli"],
        T_heuristic=res["heuristic_toffoli"],
        T_total=res["toffoli"],
        Q_persistent=res["persistent_qubits"],
        Q_temporary=res["temporary_qubits"],
        Q_total=res["qubits"],
        angles_qubits=int(angles_qubits),
        error_1=float(metrics["error_1"]),
        error_2=float(metrics["error_2"]),
        e_gap=float(metrics["e_gap"]),
        Lambda=float(metrics["Lambda"]),
        gap_in_domain=bool(metrics["gap_in_domain"]),
        feasible=not reasons,
        reasons=tuple(reasons),
    )


def read_notebook_text(path: str) -> str:
    """Concatenate a notebook's code cells (used to recover angle words)."""
    nb = json.loads(Path(path).read_text(encoding="utf-8"))
    return "\n".join("".join(c.get("source", [])) for c in nb.get("cells", []) if c.get("cell_type") == "code")


def main(argv: list[str] | None = None) -> int:
    import argparse

    p = argparse.ArgumentParser(description="Local DFTHC-SOS cost model")
    p.add_argument("--npz", required=True, help="submission.npz (words + factorization)")
    p.add_argument("--angles-toffoli-per-pass", type=float, default=6435.0)
    p.add_argument("--angles-qubits", type=int, default=405)
    p.add_argument("--passes", type=int, default=2)
    p.add_argument("--out", default=None)
    args = p.parse_args(argv)

    data = np.load(args.npz, allow_pickle=False)
    params = {k: np.asarray(data[k]) for k in data.files}
    cost = score_words(
        params["angle_words"], params,
        angles_qubits=args.angles_qubits,
        toffoli_per_pass=args.angles_toffoli_per_pass,
        passes=args.passes,
    )
    payload = cost.as_dict()
    print(json.dumps(payload, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2))
    return 0 if cost.feasible else 1


if __name__ == "__main__":
    raise SystemExit(main())
