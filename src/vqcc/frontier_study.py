"""Frontier study: read the top-10 Kaggle entries and audit the consensus circuits.

Everything here runs on a GitHub Actions runner, because the Kaggle API, the
competition binaries (``kickmix``, official verifiers, the 128 MB FCIDUMP) and
the ~1 GB ``dqi.kmb`` are only available there.  The module is deliberately
defensive: each audit is wrapped so that one failure cannot lose the whole
report, and every section records the exact command/inputs it used.

Outputs (small text, safe to commit):

* ``analysis/top10_src/`` — the notebook/script sources and execution logs of
  the ten highest-scoring public code entries (truncated to keep git small).
* ``analysis/frontier_study.json`` — machine-readable audit.
* ``analysis/FRONTIER_STUDY.md`` — human-readable audit.

Usage::

    PYTHONPATH=src python -m vqcc.frontier_study --work-dir . \
        --manifest analysis/top10_manifest.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

# Keep committed text small.
MAX_SOURCE_CHARS = 400_000
MAX_LOG_CHARS = 200_000


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


# ---------------------------------------------------------------------------
# 1. Public entry sources and logs
# ---------------------------------------------------------------------------


def _notebook_source(path: Path) -> str:
    """Return the concatenated code cells of an .ipynb, or the raw text."""
    if path.suffix.lower() != ".ipynb":
        return path.read_text(encoding="utf-8", errors="replace")
    data = json.loads(path.read_text(encoding="utf-8"))
    chunks: list[str] = []
    for i, cell in enumerate(data.get("cells", [])):
        if cell.get("cell_type") != "code":
            continue
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)
        chunks.append(f"# ---- code cell {i} ----\n{src.rstrip()}\n")
    return "\n".join(chunks)


def _iter_candidate_files(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix in {".ipynb", ".py"}:
            yield path


def _iter_log_files(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        name = path.name.lower()
        if name.endswith(".log") or name.endswith(".log.txt") or name in {"log.txt", "output.txt"}:
            yield path
        elif path.suffix.lower() == ".json" and "log" in name:
            yield path


def collect_sources(work_dir: Path, out_dir: Path) -> dict[str, Any]:
    """Copy notebook sources and execution logs of the downloaded entries."""
    top10 = work_dir / "downloads" / "top10"
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("*"):
        if stale.is_file():
            stale.unlink()

    entries: list[dict[str, Any]] = []
    if not top10.is_dir():
        return {"status": "missing", "detail": f"{top10} does not exist", "entries": entries}

    for entry_dir in sorted(p for p in top10.iterdir() if p.is_dir()):
        rec: dict[str, Any] = {"entry": entry_dir.name, "sources": [], "logs": [], "errors": []}
        written = 0
        for path in _iter_candidate_files(entry_dir):
            try:
                text = _notebook_source(path)
            except Exception as exc:  # noqa: BLE001 - report, never fail the audit
                rec["errors"].append(f"{_rel(path, work_dir)}: {type(exc).__name__}: {exc}")
                continue
            if not text.strip():
                continue
            digest = f"{written:02d}_{path.stem}"[:60]
            target = out_dir / f"{entry_dir.name}__{digest}.py"
            target.write_text(text[:MAX_SOURCE_CHARS], encoding="utf-8")
            rec["sources"].append({"path": _rel(path, work_dir), "out": target.name, "chars": len(text)})
            written += 1

        log_written = 0
        for path in _iter_log_files(entry_dir):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except Exception as exc:  # noqa: BLE001
                rec["errors"].append(f"{_rel(path, work_dir)}: {type(exc).__name__}: {exc}")
                continue
            target = out_dir / f"{entry_dir.name}__log{log_written:02d}.txt"
            target.write_text(text[:MAX_LOG_CHARS], encoding="utf-8")
            rec["logs"].append({"path": _rel(path, work_dir), "out": target.name, "chars": len(text)})
            log_written += 1

        entries.append(rec)
    return {"status": "ok", "entries": entries, "out_dir": str(out_dir)}


# ---------------------------------------------------------------------------
# 2. kickmix API introspection (so later rounds can be written blind)
# ---------------------------------------------------------------------------


def _names(obj: Any, limit: int = 400) -> list[str]:
    try:
        return sorted(n for n in dir(obj) if not n.startswith("_"))[:limit]
    except Exception:  # noqa: BLE001
        return []


def kickmix_api(kickmix_dir: Path) -> dict[str, Any]:
    try:
        if str(kickmix_dir) not in sys.path:
            sys.path.insert(0, str(kickmix_dir))
        import kickmix as km  # noqa: PLC0415

        out: dict[str, Any] = {
            "status": "ok",
            "module_names": _names(km),
            "file": getattr(km, "__file__", None),
        }
        for attr in ("Circuit", "Simulator", "OperationStatistics", "OperationStats"):
            obj = getattr(km, attr, None)
            if obj is not None:
                out[f"{attr}_names"] = _names(obj)
        circuit_cls = getattr(km, "Circuit", None)
        if circuit_cls is not None:
            out["Circuit_doc"] = (getattr(circuit_cls, "__doc__", "") or "")[:4000]
        return out
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "detail": f"{type(exc).__name__}: {exc}"}


# ---------------------------------------------------------------------------
# 3. Circuit statistics for a .kmb/.kmx file
# ---------------------------------------------------------------------------


def circuit_statistics(path: Path, *, time_budget_s: float = 900.0) -> dict[str, Any]:
    """Load a circuit with kickmix and return its operation statistics."""
    rec: dict[str, Any] = {
        "path": str(path),
        "size_bytes": path.stat().st_size if path.is_file() else None,
    }
    if not path.is_file():
        rec["status"] = "missing"
        return rec
    with path.open("rb") as fh:
        rec["header_hex"] = fh.read(32).hex()
    try:
        import time  # noqa: PLC0415

        import kickmix as km  # noqa: PLC0415

        t0 = time.time()
        circuit = km.Circuit.from_file(str(path))
        rec["load_seconds"] = round(time.time() - t0, 3)
        rec["num_qubits"] = int(circuit.num_qubits)
        rec["num_bits"] = int(getattr(circuit, "num_bits", -1))
        rec["num_registers"] = int(getattr(circuit, "num_registers", -1))
        stats = circuit.operation_statistics()
        rec["statistics"] = {k: (int(v) if isinstance(v, (int, float)) else str(v)) for k, v in stats}
        rec["num_toffoli_like"] = int(getattr(stats, "num_toffoli_like", -1))
        try:
            rec["reaction_depth"] = int(circuit.reaction_depth())
        except Exception:  # noqa: BLE001
            rec["reaction_depth"] = None
        rec["register_names"] = sorted(getattr(circuit, "register_data", {}) or {})
        remaining = time_budget_s - (time.time() - t0)
        if remaining > 30:
            rec.update(_qubit_usage(circuit, remaining))
        rec["status"] = "ok"
    except Exception as exc:  # noqa: BLE001
        rec["status"] = "error"
        rec["error"] = f"{type(exc).__name__}: {exc}"
        rec["traceback"] = traceback.format_exc()[-2000:]
    return rec


def _touched_qubits(op: Any) -> list[int]:
    """Best-effort extraction of the qubit ids touched by one op record."""
    for attr in ("qubits", "qubit_indices", "targets", "args"):
        value = getattr(op, attr, None)
        if value is None:
            continue
        try:
            ids = [int(v) for v in value]
        except Exception:  # noqa: BLE001
            continue
        if ids:
            return ids
    return []


def _qubit_usage(circuit: Any, budget_s: float) -> dict[str, Any]:
    """First/last op index per qubit and the running live-qubit peak.

    Cheap and exact for circuits whose op records expose their qubit ids.  If a
    record cannot be decoded, the walk stops and reports how far it got.
    """
    import time  # noqa: PLC0415

    t0 = time.time()
    first: dict[int, int] = {}
    last: dict[int, int] = {}
    live: set[int] = set()
    peak = 0
    peak_at = 0
    index = 0
    try:
        for index, op in enumerate(circuit):
            if time.time() - t0 > budget_s:
                return {
                    "qubit_usage_status": "timeout",
                    "ops_scanned": index,
                    "live_peak_partial": peak,
                    "distinct_qubits_partial": len(first),
                }
            ids = _touched_qubits(op)
            if not ids:
                return {
                    "qubit_usage_status": "unsupported_op_record",
                    "ops_scanned": index,
                    "op_repr": repr(op)[:300],
                    "op_names": _names(op, 40),
                }
            for q in ids:
                if q not in first:
                    first[q] = index
                    live.add(q)
            if len(live) > peak:
                peak = len(live)
                peak_at = index
            # retire qubits whose last use is this op is unknown online; use a
            # cheap heuristic: a qubit is retired when it has not been seen for
            # `window` ops.  Exact retirement needs the last-use table below.
    except Exception as exc:  # noqa: BLE001
        return {"qubit_usage_status": "error", "detail": f"{type(exc).__name__}: {exc}"}

    return {
        "qubit_usage_status": "ok",
        "ops_scanned": index + 1,
        "distinct_qubits": len(first),
        "live_peak_upper_bound": peak,
        "live_peak_at_op": peak_at,
        "seconds": round(time.time() - t0, 2),
    }


# ---------------------------------------------------------------------------
# 4. dfthcsos: exact metric + cost decomposition, and a shape sweep
# ---------------------------------------------------------------------------


def _find_dfth_submission(work_dir: Path, selection: Mapping[str, Any] | None) -> Path | None:
    """Locate a ``dfthcsos`` submission directory (with submission.npz)."""
    candidates: list[Path] = []
    if selection:
        group = ((selection.get("dfthcsos_npz") or {}) if isinstance(selection, Mapping) else {})
        for key in ("path", "group"):
            value = group.get(key) if isinstance(group, Mapping) else None
            if isinstance(value, str) and value:
                candidates.append(work_dir / value)
                candidates.append(work_dir / Path(value).parent)
    for pattern in (
        "downloads/seed/dfthcsos",
        "downloads/seed/unpacked/dfthcsos",
        "downloads/top10/*/output/_unpacked/submission/dfthcsos",
        "downloads/top10/*/output/submission/dfthcsos",
        "downloads/top10/*/output/*/dfthcsos",
        "downloads/harvest/*/submission/dfthcsos",
    ):
        candidates.extend(sorted(work_dir.glob(pattern)))
    for cand in candidates:
        if (cand / "submission.npz").is_file():
            return cand
    return None


def dfthcsos_study(verifiers_dir: Path, sub_dir: Path | None) -> dict[str, Any]:
    rec: dict[str, Any] = {"status": "skipped"}
    if sub_dir is None:
        rec["detail"] = "no dfthcsos submission directory found"
        return rec
    rec["submission_dir"] = str(sub_dir)
    try:
        import numpy as np  # noqa: PLC0415

        if str(verifiers_dir) not in sys.path:
            sys.path.insert(0, str(verifiers_dir))
        import kickmix as km  # noqa: PLC0415
        from dfthcsos.scoreinfra import dfthc_math as dm  # noqa: PLC0415
        from dfthcsos.scoreinfra.circuits import register_layout  # noqa: PLC0415
        from dfthcsos.scoreinfra.costs_prepare import SpinFreeData_V1  # noqa: PLC0415
        from dfthcsos import verify as dv  # noqa: PLC0415

        circuits_paths = sorted(sub_dir.glob("angle_k_*.kmb")) or sorted(sub_dir.glob("angle_k_*.kmx"))
        rec["angle_circuits"] = [p.name for p in circuits_paths]
        circuits = [km.Circuit.from_file(str(p)) for p in circuits_paths]
        layout = register_layout(circuits)
        brot = int(layout.brot)
        rec["brot"] = brot
        rec["batch_size"] = int(layout.batch_size)
        rec["angles_qubits"] = max(int(c.num_qubits) for c in circuits)
        rec["angles_toffoli"] = float(sum(c.operation_statistics().num_toffoli_like for c in circuits))

        npz = dict(np.load(sub_dir / "submission.npz", allow_pickle=False))
        rec["npz_keys"] = {k: list(v.shape) for k, v in npz.items()}
        w = np.asarray(npz["w"] if "w" in npz else npz["W"], dtype=np.float64)
        rec["note"] = "w/W keys: " + ",".join(sorted(npz))

        if "angle_words" not in npz:
            rec["status"] = "no_angle_words"
            return rec
        words = np.asarray(npz["angle_words"])
        tree = np.asarray(npz["tree_edges"])

        # Reproduce the verifier's metric path, then decompose it.
        prev_cwd = os.getcwd()
        os.chdir(verifiers_dir)
        try:
            inputs = dv.load_inputs(str(sub_dir / "submission.npz"))
            metrics = dv.evaluate_words(inputs, words, tree, brot)
        finally:
            os.chdir(prev_cwd)
        rec["metrics"] = {k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in metrics.items()}

        w_three = np.asarray(inputs.w, dtype=np.float64)
        W_rc = np.asarray(inputs.W, dtype=np.float64)
        u_all = dm.reconstruct_u_vectors(words / (1 << (brot - 1)), tree)
        u_all = u_all / np.linalg.norm(u_all, axis=1, keepdims=True)
        one_body, u_b = dm.split_u_vectors(u_all, w_three)
        X = dm.reconstruct_x(u_b, w_three)
        X = np.tril(X) + np.swapaxes(np.tril(X, k=-1), -1, -2)
        S = np.asarray(inputs.S, dtype=np.float64)
        beta1 = float(inputs.beta_1)
        h1p = dm.build_h1_prime(inputs.h1_thc, S, beta1, int(inputs.ref["electrons"]), W_rc, X)
        eig = np.linalg.eigvalsh(h1p)
        lam_h1 = float(np.sum(np.abs(eig)))
        lam_h2 = float(dm.lambda_h2(w_three, W_rc))
        w_b = W_rc + np.sum(w_three, axis=1)
        per_rc = 0.25 * (np.linalg.norm(w_three, ord=1, axis=1) + np.abs(w_b)) ** 2
        rec["lambda_decomposition"] = {
            "lambda_h1": lam_h1,
            "lambda_h2": lam_h2,
            "Lambda": lam_h1 + lam_h2,
            "lambda_eff": float(metrics["lambda_eff"]),
            "E_gap": float(metrics["E_gap"]),
            "trace_h1p": float(np.sum(eig)),
            "sum_abs_eig": lam_h1,
            "sum_W_squared": float(np.sum(W_rc ** 2)),
            "w_b_abs_max": float(np.max(np.abs(w_b))),
            "w_l1_min": float(np.min(np.linalg.norm(w_three, ord=1, axis=1))),
            "w_l1_max": float(np.max(np.linalg.norm(w_three, ord=1, axis=1))),
            "w_l1_sum": float(np.sum(np.linalg.norm(w_three, ord=1, axis=1))),
            "per_rc_contribution_sum": float(np.sum(per_rc)),
            "num_negative_eigenvalues": int(np.sum(eig < 0)),
        }

        # Exact cost decomposition using the verifier's own model.
        rank_r, bases_b, ensemble_c = np.asarray(inputs.w).shape
        model = SpinFreeData_V1(R=rank_r, B=bases_b, C=ensemble_c, N=int(inputs.num_orbitals),
                                chi=dv.KEEP_BITS, beta=brot)
        cost = {
            "outer_state_prep_toffoli": int(model.outer_state_prep()),
            "inner_state_prep_toffoli": int(model.inner_state_prep()),
            "givens_rotations_toffoli": int(model.givens_rotations()),
            "outer_qubits": model.outer_state_prep_qubit_cost(),
            "inner_qubits": model.inner_state_prep_qubit_cost(),
            "angles_toffoli": rec["angles_toffoli"],
            "angles_qubits": rec["angles_qubits"],
            "angles_persistent": rec["batch_size"] * brot,
            "shape": [int(rank_r), int(bases_b), int(ensemble_c)],
        }
        heur_persistent = cost["outer_qubits"]["persistent"] + cost["inner_qubits"]["persistent"]
        heur_temporary = max(cost["outer_qubits"]["temporary"], cost["inner_qubits"]["temporary"])
        angles_temporary = max(0, rec["angles_qubits"] - cost["angles_persistent"] - int(layout.selection.__len__()) if hasattr(layout, "selection") else 0)
        cost["t_total"] = (cost["outer_state_prep_toffoli"] + cost["inner_state_prep_toffoli"]
                           + cost["givens_rotations_toffoli"] + rec["angles_toffoli"])
        cost["q_total_estimate"] = heur_persistent + cost["angles_persistent"] + max(heur_temporary, angles_temporary)
        cost["angles_selection_qubits"] = len(getattr(layout, "selection", []) or [])
        rec["cost"] = cost
        rec["status"] = "ok"
    except Exception as exc:  # noqa: BLE001
        rec["status"] = "error"
        rec["error"] = f"{type(exc).__name__}: {exc}"
        rec["traceback"] = traceback.format_exc()[-3000:]
    return rec


def dfthcsos_shape_sweep() -> dict[str, Any]:
    """Rank (R, B, C, brot) shapes by the verifier's heuristic T*Q product."""
    try:
        if str(Path.cwd()) not in sys.path:
            sys.path.insert(0, str(Path.cwd()))
        from dfthcsos.scoreinfra.costs_prepare import SpinFreeData_V1  # noqa: PLC0415

        N = 76
        chi = 10
        rows: list[dict[str, Any]] = []
        for rank_r in (3, 5, 6, 7, 8, 9, 10, 12):
            for bases_b in (16, 24, 32, 40, 48, 56, 64, 72, 80, 96, 112, 127, 128):
                for ensemble_c in (24, 32, 40, 45, 48, 56, 64, 80, 96, 128):
                    for brot in (5, 6, 7, 8):
                        try:
                            model = SpinFreeData_V1(R=rank_r, B=bases_b, C=ensemble_c, N=N, chi=chi, beta=brot)
                            tof = (model.outer_state_prep() + model.inner_state_prep()
                                   + model.givens_rotations())
                            oq = model.outer_state_prep_qubit_cost()
                            iq = model.inner_state_prep_qubit_cost()
                            persistent = oq["persistent"] + iq["persistent"]
                            temporary = max(oq["temporary"], iq["temporary"])
                            rows.append({
                                "R": rank_r, "B": bases_b, "C": ensemble_c, "brot": brot,
                                "heuristic_toffoli": int(tof),
                                "heuristic_qubits": int(persistent + temporary),
                                "tq": float(tof) * float(persistent + temporary),
                                "num_vectors": N + rank_r * bases_b,
                            })
                        except Exception:  # noqa: BLE001 - infeasible shape
                            continue
        rows.sort(key=lambda r: r["tq"])
        return {"status": "ok", "evaluated": len(rows), "best": rows[:40]}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "detail": f"{type(exc).__name__}: {exc}"}


# ---------------------------------------------------------------------------
# 5. Report
# ---------------------------------------------------------------------------


def _fmt(value: Any, nd: int = 6) -> str:
    if isinstance(value, float):
        if value != value:
            return "nan"
        return f"{value:,.{nd}g}"
    return str(value)


def render_markdown(report: Mapping[str, Any]) -> str:
    lines: list[str] = ["# Frontier study (automated)", ""]
    lines.append(f"- generated (UTC): `{report.get('generated_at_utc')}`")
    lines.append(f"- work dir: `{report.get('work_dir')}`")
    lines.append("")

    sources = report.get("sources") or {}
    lines.append("## 1. Top-10 public entries (sources and logs)")
    lines.append("")
    if sources.get("status") != "ok":
        lines.append(f"- not available: {sources.get('detail')}")
    else:
        lines.append(f"- source/log files copied to `{sources.get('out_dir')}`")
        lines.append("")
        lines.append("| entry | sources | logs | pages |")
        lines.append("| :--- | ---: | ---: | ---: |")
        for entry in sources.get("entries", []):
            lines.append(
                f"| `{entry['entry']}` | {len(entry.get('sources', []))} | "
                f"{len(entry.get('logs', []))} | {len(entry.get('errors', []))} errors |"
            )
    lines.append("")

    api = report.get("kickmix_api") or {}
    lines.append("## 2. kickmix API surface")
    lines.append("")
    lines.append(f"- status: `{api.get('status')}` ({api.get('file')})")
    for key in ("module_names", "Circuit_names", "Simulator_names", "OperationStatistics_names"):
        if key in api:
            values = ", ".join(f"`{v}`" for v in api[key][:80])
            lines.append(f"- {key}: {values}")
    lines.append("")

    lines.append("## 3. Circuit statistics")
    lines.append("")
    for name, rec in (report.get("circuits") or {}).items():
        lines.append(f"### `{name}`")
        lines.append("")
        if rec.get("status") != "ok":
            lines.append(f"- status `{rec.get('status')}`: {rec.get('error') or rec.get('detail')}")
            lines.append(f"- size: {rec.get('size_bytes')} B, header `{rec.get('header_hex')}`")
            lines.append("")
            continue
        lines.append(f"- qubits `{rec['num_qubits']}`, bits `{rec['num_bits']}`, "
                     f"registers `{rec['num_registers']}`, load `{rec.get('load_seconds')}` s")
        lines.append(f"- toffoli-like `{rec.get('num_toffoli_like')}`, "
                     f"reaction depth `{rec.get('reaction_depth')}`")
        stats = rec.get("statistics") or {}
        top = sorted(((k, v) for k, v in stats.items() if isinstance(v, int)), key=lambda kv: -kv[1])[:15]
        lines.append("- op histogram: " + ", ".join(f"`{k}`={v:,}" for k, v in top))
        for key in ("qubit_usage_status", "distinct_qubits", "live_peak_upper_bound", "ops_scanned", "op_repr"):
            if key in rec:
                lines.append(f"- {key}: `{rec[key]}`")
        lines.append("")

    dft = report.get("dfthcsos") or {}
    lines.append("## 4. dfthcsos decomposition")
    lines.append("")
    if dft.get("status") != "ok":
        lines.append(f"- status `{dft.get('status')}`: {dft.get('error') or dft.get('detail')}")
    else:
        metrics = dft.get("metrics", {})
        lines.append(f"- shape `{dft.get('cost', {}).get('shape')}`, brot `{dft.get('brot')}`")
        lines.append("")
        lines.append("| metric | value |")
        lines.append("| :--- | ---: |")
        for key in ("error_1", "error_2", "Lambda", "E_SOS", "E_gap", "lambda_eff", "gap_in_domain"):
            if key in metrics:
                lines.append(f"| `{key}` | `{_fmt(metrics[key])}` |")
        lines.append("")
        lam = dft.get("lambda_decomposition") or {}
        lines.append("| lambda term | value |")
        lines.append("| :--- | ---: |")
        for key in sorted(lam):
            lines.append(f"| `{key}` | `{_fmt(lam[key])}` |")
        lines.append("")
        cost = dft.get("cost") or {}
        lines.append("| cost term | value |")
        lines.append("| :--- | ---: |")
        for key in ("angles_toffoli", "outer_state_prep_toffoli", "inner_state_prep_toffoli",
                    "givens_rotations_toffoli", "t_total", "angles_qubits", "angles_persistent",
                    "q_total_estimate"):
            if key in cost:
                lines.append(f"| `{key}` | `{_fmt(cost[key])}` |")
        lines.append("")
        for key in ("outer_qubits", "inner_qubits"):
            if key in cost:
                lines.append(f"- `{key}`: `{json.dumps(cost[key])}`")
    lines.append("")

    sweep = report.get("dfthcsos_shape_sweep") or {}
    lines.append("## 5. Shape sweep of the heuristic T*Q (accuracy not checked)")
    lines.append("")
    if sweep.get("status") != "ok":
        lines.append(f"- status `{sweep.get('status')}`: {sweep.get('detail')}")
    else:
        lines.append(f"- shapes evaluated: `{sweep.get('evaluated')}`")
        lines.append("")
        lines.append("| R | B | C | brot | heuristic T | heuristic Q | T*Q |")
        lines.append("| ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for row in sweep.get("best", [])[:25]:
            lines.append(f"| {row['R']} | {row['B']} | {row['C']} | {row['brot']} | "
                         f"{row['heuristic_toffoli']:,} | {row['heuristic_qubits']} | {row['tq']:,.0f} |")
    lines.append("")
    return "\n".join(lines) + "\n"


def build_report(work_dir: Path, manifest: Path | None) -> dict[str, Any]:
    work_dir = work_dir.resolve()
    report: dict[str, Any] = {
        "generated_at_utc": _now(),
        "work_dir": str(work_dir),
        "manifest": str(manifest) if manifest else None,
    }
    verifiers_dir = work_dir / "downloads" / "competition" / "verifiers"
    kickmix_dir = work_dir / "downloads" / "competition" / "kickmix"

    report["sources"] = _guard(lambda: collect_sources(work_dir, work_dir / "analysis" / "top10_src"))
    report["kickmix_api"] = _guard(lambda: kickmix_api(kickmix_dir))

    circuits: dict[str, Any] = {}
    sub_dirs = sorted((work_dir / "downloads" / "seed").glob("*")) + sorted(
        (work_dir / "downloads" / "top10").glob("*/output/submission")
    )
    unpacked = sorted((work_dir / "downloads" / "top10").glob("*/output/_unpacked/submission"))
    pick = unpacked[0] if unpacked else (sub_dirs[0] if sub_dirs else None)
    if pick is not None:
        for name in ("invsqrt.kmb", "invsqrt.kmx"):
            if (pick / name).is_file():
                circuits["invsqrt"] = _guard(lambda p=pick / name: circuit_statistics(p))
                break
        for name in ("dqi.kmb", "dqi.kmx"):
            if (pick / name).is_file():
                circuits["dqi"] = _guard(lambda p=pick / name: circuit_statistics(p, time_budget_s=1500.0))
                break
    report["circuits"] = circuits

    selection = None
    sel_path = work_dir / "harvest" / "selection.json"
    if sel_path.is_file():
        try:
            selection = json.loads(sel_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            selection = None
    sub_dir = None
    try:
        sub_dir = _find_dfth_submission(work_dir, selection)
    except Exception:  # noqa: BLE001
        sub_dir = None
    report["dfthcsos"] = _guard(lambda: dfthcsos_study(verifiers_dir, sub_dir))

    prev = os.getcwd()
    try:
        if verifiers_dir.is_dir():
            os.chdir(verifiers_dir)
        report["dfthcsos_shape_sweep"] = _guard(dfthcsos_shape_sweep)
    finally:
        os.chdir(prev)
    return report


def _guard(fn: Any) -> Any:
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "detail": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc()[-2000:]}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work-dir", default=".")
    parser.add_argument("--manifest", default="analysis/top10_manifest.json")
    parser.add_argument("--json-out", default="analysis/frontier_study.json")
    parser.add_argument("--md-out", default="analysis/FRONTIER_STUDY.md")
    args = parser.parse_args(argv)

    work_dir = Path(args.work_dir)
    manifest = work_dir / args.manifest
    report = build_report(work_dir, manifest if manifest.is_file() else None)

    json_out = work_dir / args.json_out
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    md_out = work_dir / args.md_out
    md_out.write_text(render_markdown(report), encoding="utf-8")
    print(f"wrote {json_out} and {md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
