"""Introspection lab for the `kickmix` circuit library.

The competition ships `kickmix` as a compiled extension, so the only reliable
way to learn its API is to interrogate it on a runner that has the competition
data.  This module dumps:

* every public name of the module and of `Circuit`, `CircuitBuilder`,
  `Simulator` and `OperationStatistics`, with docstrings and (where available)
  text signatures;
* the op statistics produced by small probe circuits, including whether
  measurement/reset/condition operations are counted as Toffoli-like gates —
  the question that decides whether measurement-based uncomputation is priced;
* whatever Python stubs / docs ship next to `kickmix.so`.

Outputs `analysis/kickmix_lab.json` and `analysis/KICKMIX_LAB.md`.
"""

from __future__ import annotations

import argparse
import inspect
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

MAX_DOC = 4000


def _sig(fn: Any) -> str | None:
    for getter in (getattr(inspect, "signature", None), getattr(inspect, "getdoc", None)):
        if getter is None:
            continue
        try:
            if getter is inspect.signature:
                return str(inspect.signature(fn))
        except Exception:  # noqa: BLE001
            continue
    try:
        return str(getattr(fn, "__text_signature__", None))
    except Exception:  # noqa: BLE001
        return None


def describe_object(obj: Any, *, limit: int = 500) -> dict[str, Any]:
    out: dict[str, Any] = {"doc": (getattr(obj, "__doc__", "") or "")[:MAX_DOC], "members": {}}
    try:
        names = sorted(n for n in dir(obj) if not n.startswith("_"))
    except Exception as exc:  # noqa: BLE001
        out["dir_error"] = f"{type(exc).__name__}: {exc}"
        return out
    for name in names[:limit]:
        try:
            member = getattr(obj, name)
        except Exception as exc:  # noqa: BLE001
            out["members"][name] = {"error": f"{type(exc).__name__}: {exc}"}
            continue
        rec: dict[str, Any] = {"type": type(member).__name__}
        doc = getattr(member, "__doc__", "") or ""
        if doc:
            rec["doc"] = doc[:1200]
        sig = _sig(member)
        if sig:
            rec["signature"] = sig
        out["members"][name] = rec
    return out


def find_stubs(kickmix_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(kickmix_dir.rglob("*")):
        if not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        rows.append({"path": str(path.relative_to(kickmix_dir)), "size": path.stat().st_size})
    return rows[:200]


def _stats(circuit: Any) -> dict[str, Any]:
    try:
        stats = circuit.operation_statistics()
        return {
            "fields": {k: (int(v) if isinstance(v, (int, float)) else str(v)) for k, v in stats},
            "num_toffoli_like": int(getattr(stats, "num_toffoli_like", -1)),
        }
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}


def probe_circuits(km: Any) -> list[dict[str, Any]]:
    """Build tiny circuits and record their statistics."""
    results: list[dict[str, Any]] = []

    def record(name: str, build: Callable[[Any], Any]) -> None:
        rec: dict[str, Any] = {"probe": name}
        try:
            builder = km.CircuitBuilder()
            build(builder)
            circuit = builder.finish_circuit()
            rec["num_qubits"] = int(circuit.num_qubits)
            rec["num_bits"] = int(getattr(circuit, "num_bits", -1))
            rec["statistics"] = _stats(circuit)
            try:
                rec["num_ops"] = int(len(circuit))
            except Exception:  # noqa: BLE001
                rec["num_ops"] = None
            try:
                rec["register_names"] = sorted(getattr(circuit, "register_data", {}) or {})
            except Exception:  # noqa: BLE001
                pass
        except Exception as exc:  # noqa: BLE001
            rec["error"] = f"{type(exc).__name__}: {exc}"
            rec["traceback"] = traceback.format_exc()[-1200:]
        results.append(rec)

    def _ccx(b: Any) -> None:
        q = b.alloc_qubits(3)
        b.ccx(q[0], q[1], q[2])

    def _cx(b: Any) -> None:
        q = b.alloc_qubits(2)
        b.cx(q[0], q[1])

    def _cswap(b: Any) -> None:
        q = b.alloc_qubits(3)
        b.cswap(q[0], q[1], q[2])

    record("ccx", _ccx)
    record("cx", _cx)
    record("cswap", _cswap)

    # Conditioned Toffoli: does the count depend on the classical bit value?
    def _conditioned(b: Any) -> None:
        q = b.alloc_qubits(3)
        bit = b.alloc_bits(1)
        b.push_condition(bit[0])
        b.ccx(q[0], q[1], q[2])
        b.pop_condition()

    record("conditioned_ccx", _conditioned)

    # Methods that might do measurement / reset: try each with plausible args.
    for method in (
        "hmr", "measure", "measure_and_reset", "reset", "r", "init_zero", "bit_store",
        "reset_qubit", "z_measure", "measure_into", "store", "measure_bit", "hmr_qubit",
        "clean", "uncompute_by_measurement", "read", "bind",
    ):
        if not hasattr(km.CircuitBuilder, method):
            results.append({"probe": f"method_{method}", "error": "absent"})
            continue
        for n_args in (1, 2, 3):
            rec: dict[str, Any] = {"probe": f"method_{method}_{n_args}args"}
            try:
                builder = km.CircuitBuilder()
                q = builder.alloc_qubits(4)
                bits = builder.alloc_bits(2)
                args: list[Any] = []
                for i in range(n_args):
                    if i == 0:
                        args.append(q[0])
                    elif i == 1:
                        args.append(bits[0])
                    else:
                        args.append(True)
                getattr(builder, method)(*args)
                circuit = builder.finish_circuit()
                rec["ok"] = True
                rec["num_qubits"] = int(circuit.num_qubits)
                rec["num_bits"] = int(getattr(circuit, "num_bits", -1))
                rec["statistics"] = _stats(circuit)
            except Exception as exc:  # noqa: BLE001
                rec["ok"] = False
                rec["error"] = f"{type(exc).__name__}: {exc}"
            results.append(rec)
    return results


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work-dir", default=".")
    parser.add_argument("--kickmix-dir", default="downloads/competition/kickmix")
    parser.add_argument("--json-out", default="analysis/kickmix_lab.json")
    parser.add_argument("--md-out", default="analysis/KICKMIX_LAB.md")
    args = parser.parse_args(argv)

    work_dir = Path(args.work_dir)
    kickmix_dir = work_dir / args.kickmix_dir
    report: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "kickmix_dir": str(kickmix_dir),
    }
    report["files"] = find_stubs(kickmix_dir) if kickmix_dir.is_dir() else []
    try:
        if str(kickmix_dir) not in sys.path:
            sys.path.insert(0, str(kickmix_dir))
        import kickmix as km  # noqa: PLC0415

        report["module_file"] = getattr(km, "__file__", None)
        report["module"] = describe_object(km)
        for attr in ("Circuit", "CircuitBuilder", "Simulator", "OperationStatistics", "UnaryIterationCursor"):
            obj = getattr(km, attr, None)
            report[attr] = describe_object(obj) if obj is not None else {"status": "absent"}
        report["probes"] = probe_circuits(km)
        report["hmr_semantics"] = hmr_semantics(km)
    except Exception as exc:  # noqa: BLE001
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()[-3000:]

    lines_hmr = ["", "## HMR / measurement semantics", ""]
    for rec in report.get("hmr_semantics") or []:
        lines_hmr.append(f"- `{json.dumps(rec)[:400]}`")
    lines_hmr.append("")

    json_out = work_dir / args.json_out
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    lines = ["# kickmix lab", "", f"- generated: `{report['generated_at_utc']}`", ""]
    lines.append("## Shipped files")
    lines.append("")
    for row in report.get("files", [])[:60]:
        lines.append(f"- `{row['path']}` ({row['size']} B)")
    lines.append("")
    probes = report.get("probes") or []
    lines.append("## Probe circuits")
    lines.append("")
    lines.append("| probe | qubits | bits | num_toffoli_like | fields | error |")
    lines.append("| :--- | ---: | ---: | ---: | :--- | :--- |")
    for rec in probes:
        stats = rec.get("statistics") or {}
        fields = json.dumps(stats.get("fields", {}))[:200] if stats else ""
        lines.append(
            f"| `{rec.get('probe')}` | {rec.get('num_qubits', '')} | {rec.get('num_bits', '')} | "
            f"{stats.get('num_toffoli_like', '')} | {fields} | {rec.get('error', '')[:120]} |"
        )
    lines.append("")
    for cls in ("CircuitBuilder", "Circuit", "Simulator", "OperationStatistics"):
        section = report.get(cls) or {}
        lines.append(f"## {cls}")
        lines.append("")
        if section.get("doc"):
            lines.append("```")
            lines.append(section["doc"][:1500])
            lines.append("```")
        for name, rec in (section.get("members") or {}).items():
            bits = [f"`{name}`"]
            if rec.get("signature"):
                bits.append(f"`{rec['signature']}`")
            doc = (rec.get("doc") or "").replace("\n", " ")[:160]
            lines.append("- " + " ".join(bits) + (f" — {doc}" if doc else ""))
        lines.append("")
    lines.extend(lines_hmr)
    md_out = work_dir / args.md_out
    md_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {json_out} and {md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def hmr_semantics(km: Any) -> list[dict[str, Any]]:
    """Check whether measuring a dirty basis-state ancilla is free and phase-safe."""
    out: list[dict[str, Any]] = []
    candidates = [m for m in ("hmr", "measure", "r", "reset", "measure_and_reset", "del_and")
                  if hasattr(km.CircuitBuilder, m)]
    out.append({"available": candidates})
    if not candidates:
        return out
    import numpy as _np  # noqa: PLC0415

    for method in candidates:
        for dest in ("none", "bit"):
            rec: dict[str, Any] = {"method": method, "dest": dest}
            try:
                builder = km.CircuitBuilder()
                q = builder.alloc_qubits(4)
                bits = builder.alloc_bits(1)
                builder.x(q[0])
                builder.x(q[1])
                builder.ccx(q[0], q[1], q[2])  # q2 = 1 (dirty basis state)
                if dest == "bit":
                    getattr(builder, method)(q[2], bits[0])
                else:
                    getattr(builder, method)(q[2])
                circuit = builder.finish_circuit()
                rec["num_qubits"] = int(circuit.num_qubits)
                rec["num_bits"] = int(getattr(circuit, "num_bits", -1))
                rec["statistics"] = _stats(circuit)
                sim = km.Simulator(batch_size=4, debug_print=False, counting_operations=True, seed=7)
                sim.use_same_registers_as(circuit)
                sim.do(circuit)
                rec["q2_after"] = [int(v) for v in _np.asarray(sim.read_across_shots(km.array([q[2]])))[0]]
                try:
                    rec["phase_flipped"] = [int(v) for v in _np.asarray(sim.read_phase_flipped_across_shots())]
                except Exception as exc:  # noqa: BLE001
                    rec["phase_error"] = f"{type(exc).__name__}: {exc}"
                rec["ok"] = True
            except Exception as exc:  # noqa: BLE001
                rec["ok"] = False
                rec["error"] = f"{type(exc).__name__}: {exc}"
            out.append(rec)
    return out
