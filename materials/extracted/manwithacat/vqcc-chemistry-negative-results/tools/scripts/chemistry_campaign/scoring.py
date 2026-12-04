"""Offline dfthcsos selection function (Stage 4). No kickmix, no torch.

Adapted (copied and wrapped as importable functions) from
outputs/chemistry-campaign-2026-10-25/offline_score.py (SHA-256 169d36d9...), which
cannot be imported because it reads sys.argv at import time. It loads the OFFICIAL
local modules scoreinfra/{reference,dfthc_math,costs_prepare}.py by path.
Evidence tier: local prescreen. T_ang and the angle-circuit qubit count need a circuit
build; without them a clearly labelled proxy is used.
"""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

import common

_CACHE: dict[str, Any] = {}


def _load(vd: Path, name: str):
    key = f"{vd}:{name}"
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location("scoreinfra_" + name, vd / "dfthcsos/scoreinfra" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules["scoreinfra_" + name] = module
        spec.loader.exec_module(module)
        _CACHE[key] = module
    return _CACHE[key]


def official(verifiers: str | Path = common.DEFAULT_VERIFIERS_NUMERIC):
    vd = Path(verifiers)
    ref, dm, cp = (_load(vd, n) for n in ("reference", "dfthc_math", "costs_prepare"))
    key = f"{vd}:reference_data"
    if key not in _CACHE:
        _CACHE[key] = ref.load_reference(ref.check_fcidump(vd / "dfthcsos/FeMoCo76o113e.fcidump"))
    return vd, ref, dm, cp, _CACHE[key]


def heuristic_costs(R: int, B: int, C: int, brot: int, verifiers=common.DEFAULT_VERIFIERS_NUMERIC) -> dict[str, int]:
    _, _, _, cp, _ = official(verifiers)
    h = cp.SpinFreeData_V1(R=R, B=B, C=C, N=76, chi=10, beta=brot)
    ob, ib = h.outer_state_prep_qubit_cost(), h.inner_state_prep_qubit_cost()
    return dict(
        heuristic_T=int(h.outer_state_prep() + h.inner_state_prep() + h.givens_rotations()),
        heuristic_Q_persistent=int(ob["persistent"] + ib["persistent"]),
        heuristic_Q_temp=int(max(ob["temporary"], ib["temporary"])))


def t_ang_proxy(R: int, B: int, J: int) -> int:
    """T_ang ~ 2*K*(A-11): calibrated on ONE public point (A=572, J=10 -> 8976). A ranking aid."""
    K = math.ceil(75 / J)
    return 2 * K * (76 + R * B - 11)


def evaluate(arrays: dict[str, Any], brot: int, *, J: int = 10, t_ang: float | None = None,
             angles_qubits: int | None = None, guard: float = common.ERROR_GUARD_DEFAULT,
             verifiers=common.DEFAULT_VERIFIERS_NUMERIC) -> dict[str, Any]:
    """arrays need W, H2_I, angle_words, tree_edges (U optional: only its shape is used)."""
    vd, ref, dm, cp, ref_data = official(verifiers)
    shifts = ref.load_fixed_shifts(vd / "dfthcsos/FeMoCo76o113e.fixed_shifts.npz")
    w = np.asarray(arrays["W"], float)
    W = np.asarray(arrays["H2_I"], float) - w.sum(axis=1)
    S = np.asarray(dm.symmetric_from_lower(shifts["Hsym_lower"], 76), float)
    beta1 = float(shifts["H1_I"]) - 0.5 * float(np.trace(S))
    m = dm.evaluate_dfthc_angle_words(arrays["angle_words"], w, W, S, beta1, ref_data, brot=brot,
                                      tree_edges=arrays["tree_edges"], energy_upper=ref.UPPER_ENERGY)
    metrics = {k: (bool(v) if isinstance(v, (bool, np.bool_)) else float(v)) for k, v in m.items()}
    R, B, C = w.shape
    official_ok = bool(metrics["error_1"] <= 0.020 and metrics["error_2"] <= 0.020 and metrics["gap_in_domain"]
                       and metrics["Lambda"] > common.LAMBDA_FLOOR and metrics["E_gap"] > common.E_GAP_FLOOR)
    guarded_ok = bool(official_ok and metrics["error_1"] <= guard and metrics["error_2"] <= guard)
    h = heuristic_costs(R, B, C, brot, vd)
    out: dict[str, Any] = dict(shape=[R, B, C], brot=brot, J=J, metrics=metrics, accepted_official=official_ok,
                               accepted_with_guard=guarded_ok, guard=guard, **h)
    if t_ang is None:
        t_ang, source = t_ang_proxy(R, B, J), "proxy 2*K*(A-11) (one calibration point; ranking aid only)"
    else:
        source = "given"
    out["t_ang"], out["t_ang_source"] = float(t_ang), source
    angles_temp = 0
    if angles_qubits is not None:
        angles_temp = int(angles_qubits) - math.ceil(math.log2(76 + R * B)) - J * brot
    out["angles_qubits"] = angles_qubits
    out["Q_temp_used"] = max(h["heuristic_Q_temp"], angles_temp)
    T = float(t_ang) + h["heuristic_T"]
    Q = h["heuristic_Q_persistent"] + J * brot + out["Q_temp_used"]
    out.update(T_total=T, Q_total=Q, cost=metrics["lambda_eff"] * T * Q,
               ratio_vs_reference=common.REFERENCE_COST / (metrics["lambda_eff"] * T * Q),
               vs_control=metrics["lambda_eff"] * T * Q / common.CONTROL_COST)
    return out


def load_arrays(path: str | Path) -> dict[str, Any]:
    with np.load(path, allow_pickle=False) as z:
        return {k: np.array(z[k]) for k in z.files}
