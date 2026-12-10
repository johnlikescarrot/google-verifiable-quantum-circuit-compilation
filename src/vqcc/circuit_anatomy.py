"""Deep structural anatomy of VQCC candidate circuits (research analysis).

Answers the questions the score model raises ("which lever has to move by how
much") with *measured* circuit structure rather than speculation:

* ``invsqrt`` — gate histogram, Toffoli-equivalent breakdown, rotation sites and
  angles, qubit live-interval peak (is ``Q = 36`` reducible?).
* ``dqi`` — streaming ``.kmb`` v2 opcode histogram (safe for the ~1 GB /
  ~132M-op archives), protected ``S*`` syndrome register census, and — when a
  ``.kmx`` text form is available — exact ancilla live-interval coloring to show
  *where* the peak live-ancilla count (the ``Q^2`` driver) comes from.
* ``dfthcsos`` — ``submission.npz`` array census, angle-word density, and per
  loader gate histograms (``angle_k_*`` family).

Everything is best-effort and side-effect free: the module only reads candidate
files and writes ``analysis/CIRCUIT_ANATOMY.md`` + ``analysis/circuit_anatomy.json``.
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from vqcc import TARGET_GM_SCORE
from vqcc.optimizers import (
    BARRIER_OPS,
    MEASUREMENT_OPS,
    SELF_INVERSE_OPS,
    extract_qubit_indices,
    parse_kmx_line,
    sha256_file,
)
from vqcc.optimizers.dqi_opt import detect_syndrome_qubits
from vqcc.optimizers.invsqrt_opt import find_rotation_sites, z_class
from vqcc.score_model import (
    BASELINE_MEASURED,
    BASELINE_OFFICIAL_COST,
    gm_score,
    plan_for_target,
    single_task_multiplier,
    task_ratios,
)

_KMB_V2_MAGIC = bytes.fromhex("d750c7d5c329d326e3cc9f6834f2b8bf")

# Approximate Toffoli-equivalent weights used purely for anatomy reporting.
_TEQ_WEIGHTS: dict[str, float] = {
    "CCX": 1.0,
    "CCZ": 1.0,
    "CSWAP": 2.0,
    "T": 0.25,
    "Z_POW": 0.0,  # rotations accounted separately
}


def kmx_gate_histogram(lines: Iterable[str]) -> dict[str, Any]:
    """Gate/operation histogram plus qubit occupancy for ``.kmx`` text lines."""
    op_counts: Counter[str] = Counter()
    qubit_first: dict[int, int] = {}
    qubit_last: dict[int, int] = {}
    classical_ops = 0
    idx = 0
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        op, args, _cond = parse_kmx_line(line)
        op_counts[op] += 1
        if op in MEASUREMENT_OPS:
            classical_ops += 1
        for q in extract_qubit_indices(args):
            if q not in qubit_first:
                qubit_first[q] = idx
            qubit_last[q] = idx
        idx += 1

    total_ops = sum(op_counts.values())
    teq = 0.0
    for op, n in op_counts.items():
        teq += _TEQ_WEIGHTS.get(op, 0.0) * n
    return {
        "total_ops": total_ops,
        "classical_ops": classical_ops,
        "op_counts": dict(op_counts.most_common()),
        "teq_excluding_rotations": teq,
        "num_qubits_referenced": len(qubit_first),
        "qubit_first": qubit_first,
        "qubit_last": qubit_last,
    }


def live_interval_peak(
    lines: Iterable[str], protected: set[int] | None = None
) -> dict[str, Any]:
    """Exact live-interval sweep for ``.kmx`` text lines.

    A qubit is live from its first to its last gate reference. Peak concurrency
    over all qubits and over non-protected (ancilla) qubits is what drives the
    compacted width of the dqi/invsqrt circuits.
    """
    hist = kmx_gate_histogram(lines)
    first: dict[int, int] = hist["qubit_first"]
    last: dict[int, int] = hist["qubit_last"]
    prot = protected or set()

    events: list[tuple[int, int]] = []  # (position, delta)
    anc_events: list[tuple[int, int]] = []
    for q, f in first.items():
        l = last[q]
        events.append((f, +1))
        events.append((l + 1, -1))
        if q not in prot:
            anc_events.append((f, +1))
            anc_events.append((l + 1, -1))

    def _peak(ev: list[tuple[int, int]]) -> tuple[int, int]:
        if not ev:
            return 0, -1
        ev.sort()
        cur = best = 0
        best_at = -1
        for pos, delta in ev:
            cur += delta
            if cur > best:
                best = cur
                best_at = pos
        return best, best_at

    peak_all, peak_all_at = _peak(events)
    peak_anc, peak_anc_at = _peak(anc_events)
    return {
        "peak_live_qubits": peak_all,
        "peak_live_at_op": peak_all_at,
        "peak_live_ancillas": peak_anc,
        "peak_live_ancillas_at_op": peak_anc_at,
        "protected_qubits": len(prot),
        "ancillas_referenced": len(first) - len(prot),
    }


def rotation_summary(lines: Sequence[str]) -> dict[str, Any]:
    """Rotation-site census for invsqrt-style circuits (generic Z_POW sites)."""
    sites, has_cond = find_rotation_sites(lines)
    angles = [float(ht) for _, _, ht in sites]
    clifford = t_like = generic = 0
    for _i, _q, ht in sites:
        cls = z_class(ht)
        if cls == "clifford":
            clifford += 1
        elif cls == "t":
            t_like += 1
        else:
            generic += 1
    return {
        "n_rotation_sites": len(sites),
        "has_conditioned_z_pow": has_cond,
        "clifford_like": clifford,
        "t_like": t_like,
        "generic_rotations": generic,
        "min_abs_angle": min((abs(a) for a in angles), default=None),
        "max_abs_angle": max((abs(a) for a in angles), default=None),
    }


def kmb_v2_header_summary(path: Path | str) -> dict[str, Any]:
    """Parse the fixed ``.kmb`` v2 header and stream an opcode histogram.

    The ~1 GB dqi archives never need to expand to text: the ops packet is a
    dense ``num_ops`` byte array that we histogram in ~4 MiB chunks.
    """
    p = Path(path)
    with p.open("rb") as f:
        hdr = f.read(0x68)
        if len(hdr) != 0x68 or hdr[:16] != _KMB_V2_MAGIC:
            raise ValueError(
                f"not a .kmb v2 file: {p}: got {len(hdr)} header bytes, "
                f"magic={hdr[:16].hex() if hdr else '<empty>'} "
                f"(expected {_KMB_V2_MAGIC.hex()}), head32={hdr[:32].hex() if hdr else ''}"
            )
        version, num_qubits, num_bits, num_registers = struct.unpack_from("<4I", hdr, 0x10)
        counts = struct.unpack_from("<9Q", hdr, 0x20)
        num_ops = int(counts[0])
        ops_hdr = f.read(16)
        pkt_type, pkt_num_ops = struct.unpack("<2Q", ops_hdr)
        if int(pkt_type) != 1 or int(pkt_num_ops) != num_ops:
            # The fixed header (which carries Q, the score-relevant width) is
            # trustworthy even when the ops packet layout differs; report both
            # instead of aborting so large dqi archives still yield Q.
            return {
                "file_bytes": p.stat().st_size,
                "version": version,
                "num_qubits": num_qubits,
                "num_bits": num_bits,
                "num_registers": num_registers,
                "num_ops": num_ops,
                "section_counts": list(counts),
                "ops_packet_mismatch": {
                    "pkt_type": int(pkt_type),
                    "pkt_num_ops": int(pkt_num_ops),
                    "ops_hdr_hex": ops_hdr.hex(),
                    "head128_hex": (hdr + ops_hdr).hex(),
                },
                "opcode_histogram": {},
                "two_operand_ops": 0,
            }

        hist: Counter[int] = Counter()
        remaining = num_ops
        chunk = 8 * 1024 * 1024
        while remaining > 0:
            raw = f.read(min(chunk, remaining))
            if not raw:
                break
            remaining -= len(raw)
            arr = np.frombuffer(raw, dtype=np.uint8)
            uniq, cnts = np.unique(arr, return_counts=True)
            for u, c in zip(uniq.tolist(), cnts.tolist()):
                hist[int(u)] += int(c)

    opcode_names = {
        0x01: "PUSH_CONDITION?",
        0x81: "POP_CONDITION?",
        0x21: "CX?",
    }
    op_hist = {
        f"0x{op:02x}{'/' + opcode_names[op] if op in opcode_names else ''}": n
        for op, n in hist.most_common()
    }
    two_qubit_ops = sum(n for op, n in hist.items() if (op & 0x70) == 0x20)
    return {
        "file_bytes": p.stat().st_size,
        "version": version,
        "num_qubits": num_qubits,
        "num_bits": num_bits,
        "num_registers": num_registers,
        "num_ops": num_ops,
        "section_counts": list(counts),
        "opcode_histogram": op_hist,
        "two_operand_ops": two_qubit_ops,
    }


def analyze_dfthcsos_dir(directory: Path | str) -> dict[str, Any]:
    """Census of a dfthcsos submission directory (npz arrays + angle loaders)."""
    d = Path(directory)
    out: dict[str, Any] = {"path": str(d)}
    npz = d / "submission.npz"
    if npz.is_file():
        out["npz_sha256"] = sha256_file(npz)[:16]
        with np.load(npz, allow_pickle=False) as z:
            arrays = {}
            for k in z.files:
                a = np.asarray(z[k])
                arrays[k] = {
                    "shape": list(a.shape),
                    "dtype": str(a.dtype),
                }
                if a.size and a.size <= 100000 and a.dtype.kind in "iuf":
                    arrays[k]["min"] = float(np.min(a))
                    arrays[k]["max"] = float(np.max(a))
                    arrays[k]["nnz"] = int(np.count_nonzero(a))
            out["arrays"] = arrays
            if "angle_words" in z.files:
                w = np.asarray(z["angle_words"])
                max_val = int(np.max(w)) if w.size else 0
                out["angle_words"] = {
                    "count": int(w.shape[0]) if w.ndim else 1,
                    "num_angle_columns": int(w.shape[1]) if w.ndim == 2 else None,
                    "max_value": max_val,
                    "value_bits": int(max_val).bit_length(),
                    "density_ones": float(np.count_nonzero(w) / w.size) if w.size else None,
                }
    angles = sorted(d.glob("angle_k_*"))
    out["angle_files"] = [a.name for a in angles]
    out["angle_file_bytes"] = int(sum(a.stat().st_size for a in angles))
    return out


def _find_circuit_files(root: Path) -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {"invsqrt": [], "dqi": []}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        name = p.name.lower()
        if name.startswith("invsqrt") and p.suffix.lower() in (".kmb", ".kmx"):
            found["invsqrt"].append(p)
        elif name.startswith("dqi") and p.suffix.lower() in (".kmb", ".kmx"):
            found["dqi"].append(p)
    return found


def _find_dfthcsos_dirs(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(root.rglob("submission.npz")):
        d = p.parent
        if list(d.glob("angle_k_*")):
            out.append(d)
    return out


def analyze_workspace(
    work_dir: Path | str,
    *,
    scan_roots: Sequence[str] = ("downloads", "artifacts"),
    max_circuits_per_task: int = 4,
) -> dict[str, Any]:
    """Best-effort anatomy of every candidate circuit discoverable in the workspace."""
    root = Path(work_dir).resolve()
    report: dict[str, Any] = {
        "work_dir": str(root),
        "baseline_measured": BASELINE_MEASURED,
        "baseline_official_cost": BASELINE_OFFICIAL_COST,
        "baseline_ratios": task_ratios(BASELINE_OFFICIAL_COST),
        "baseline_gm": gm_score(BASELINE_OFFICIAL_COST),
        "circuits": {"invsqrt": [], "dqi": [], "dfthcsos": []},
        "target_gm": TARGET_GM_SCORE,
        "plan_current_target": plan_for_target(TARGET_GM_SCORE).as_dict(),
        "single_task_multipliers_current_target": {
            task: single_task_multiplier(TARGET_GM_SCORE, task)
            for task in ("invsqrt", "dqi", "dfthcsos")
        },
        # Keep the previous leader's plan as a historical comparison for existing reports.
        "plan_35_49916": plan_for_target(35.49916).as_dict(),
        "single_task_multipliers_35_49916": {
            task: single_task_multiplier(35.49916, task) for task in ("invsqrt", "dqi", "dfthcsos")
        },
    }

    scan: list[Path] = []
    for r in scan_roots:
        rp = root / r
        if rp.is_dir():
            scan.append(rp)

    def _priority(p: Path) -> tuple[int, str]:
        # Competition top-10 kernel outputs are the artifacts that matter; scan
        # them before sample submissions and dataset caches.
        return (0 if "top10" in p.parts else 1, str(p))

    seen: set[str] = set()
    counts = {"invsqrt": 0, "dqi": 0, "dfthcsos": 0}
    for base in scan:
        circuits = _find_circuit_files(base)
        for task in ("invsqrt", "dqi"):
            for p in sorted(circuits[task], key=_priority):
                if counts[task] >= max_circuits_per_task:
                    break
                try:
                    digest = sha256_file(p) if p.stat().st_size <= 200 * 1024 * 1024 else f"size:{p.stat().st_size}"
                except OSError:
                    continue
                key = f"{task}:{digest}"
                if key in seen:
                    continue
                seen.add(key)
                entry: dict[str, Any] = {"file": str(p.relative_to(root)), "identity": digest}
                try:
                    if p.suffix.lower() == ".kmb":
                        try:
                            entry["kmb"] = kmb_v2_header_summary(p)
                        except ValueError:
                            entry["kmb"] = _kmb_via_kickmix(p)
                    else:
                        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
                        prot = detect_syndrome_qubits(lines) if task == "dqi" else set()
                        entry["histogram"] = {
                            k: v
                            for k, v in kmx_gate_histogram(lines).items()
                            if k not in ("qubit_first", "qubit_last")
                        }
                        entry["live_intervals"] = live_interval_peak(lines, protected=prot)
                        if task == "invsqrt":
                            entry["rotations"] = rotation_summary(lines)
                    counts[task] += 1
                except Exception as exc:  # pragma: no cover - defensive
                    entry["error"] = f"{type(exc).__name__}: {exc}"
                report["circuits"][task].append(entry)

        dft_dirs = sorted(_find_dfthcsos_dirs(base), key=_priority)
        for d in dft_dirs:
            if counts["dfthcsos"] >= max_circuits_per_task:
                break
            try:
                digest = sha256_file(d / "submission.npz")[:16]
            except OSError:
                digest = "unknown"
            key = f"dfthcsos:{digest}"
            if key in seen:
                continue
            seen.add(key)
            try:
                report["circuits"]["dfthcsos"].append(analyze_dfthcsos_dir(d))
                counts["dfthcsos"] += 1
            except Exception as exc:  # pragma: no cover - defensive
                report["circuits"]["dfthcsos"].append({"path": str(d), "error": f"{type(exc).__name__}: {exc}"})

    return report


def _kmb_via_kickmix(path: Path) -> dict[str, Any]:
    """Fallback census for non-v2 `.kmb` files through the official kickmix reader.

    Only used for modest files: the ~1 GB dqi archives are always `.kmb` v2 and
    take the streaming header path instead.
    """
    if path.stat().st_size > 300 * 1024 * 1024:
        raise ValueError(f"legacy .kmb too large for kickmix fallback: {path.name}")
    from vqcc.optimizers import KickmixUnavailableError, import_kickmix

    try:
        km = import_kickmix(None)
    except KickmixUnavailableError as exc:
        raise ValueError(f"kickmix unavailable for legacy .kmb: {exc}") from exc
    circ = km.Circuit.from_file(str(path), format="auto")
    stats = circ.operation_statistics()
    return {
        "file_bytes": path.stat().st_size,
        "num_qubits": int(circ.num_qubits),
        "via": "kickmix_fallback",
        "operation_statistics": {
            k: int(getattr(stats, k))
            for k in dir(stats)
            if k.startswith("num_") and isinstance(getattr(stats, k, None), int)
        },
    }


# --------------------------------------------------------------------------- #
# Markdown rendering
# --------------------------------------------------------------------------- #
def render_markdown(report: Mapping[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Circuit Anatomy Report")
    lines.append("")
    lines.append("Generated by `python -m vqcc.circuit_anatomy`. Read-only analysis of")
    lines.append("downloaded candidate circuits; no submission content is modified.")
    lines.append("")
    gm = float(report.get("baseline_gm", 0.0))
    lines.append(f"- **Verified baseline GM:** `{gm:.5f}` (ratios "
                 + ", ".join(f"`{k} {v:.2f}`" for k, v in report.get("baseline_ratios", {}).items()) + ")")
    target = float(report.get("target_gm", TARGET_GM_SCORE))
    plan = report.get("plan_current_target", report.get("plan_35_49916", {}))
    lines.append(f"- **Requested score threshold (must be exceeded):** `{target:.5f}`")
    lines.append(f"- **Required product gain to match that target:** "
                 f"`{plan.get('required_product_gain', 0):.4f}x` "
                 f"(per-task cost x`{plan.get('per_task_cost_multiplier', 0):.4f}`)")
    lines.append("")
    lines.append("## Single-task multipliers (one benchmark alone reaching the record target)")
    multipliers = report.get(
        "single_task_multipliers_current_target",
        report.get("single_task_multipliers_35_49916", {}),
    )
    for task, mult in multipliers.items():
        lines.append(f"- `{task}`: cost must fall to `{mult:.4f}x` of current")
    lines.append("")

    for task in ("invsqrt", "dqi", "dfthcsos"):
        lines.append(f"## {task}")
        entries = report.get("circuits", {}).get(task, [])
        if not entries:
            lines.append("_No candidate artifacts discovered in the scanned workspace._")
            lines.append("")
            continue
        for e in entries:
            lines.append(f"### `{e.get('file', e.get('path', '?'))}`")
            if "error" in e:
                lines.append(f"- analysis error: `{e['error']}`")
                continue
            if "kmb" in e:
                k = e["kmb"]
                file_mb = float(k.get("file_bytes", 0) or 0) / 1e6
                if "operation_statistics" in k:
                    # kickmix fallback shape (small legacy .kmb): no v2 header fields.
                    stats = k.get("operation_statistics") or {}
                    lines.append(f"- `.kmb` (kickmix): Q=`{k.get('num_qubits', '?')}`, "
                                 f"instructions=`{stats.get('num_instructions', '?')}`, "
                                 f"toffoli-like=`{stats.get('num_toffoli_like', '?')}`, "
                                 f"file=`{file_mb:.1f} MB`")
                else:
                    lines.append(f"- `.kmb` v2: Q=`{k.get('num_qubits', '?')}`, "
                                 f"bits=`{k.get('num_bits', '?')}`, "
                                 f"ops=`{k.get('num_ops', '?')}`, "
                                 f"two-operand ops=`{k.get('two_operand_ops', '?')}`, "
                                 f"file=`{file_mb:.1f} MB`")
                    if k.get("ops_packet_mismatch"):
                        lines.append(f"- ops packet mismatch: `{k['ops_packet_mismatch']}`")
                    top = list((k.get("opcode_histogram") or {}).items())[:8]
                    if top:
                        lines.append("- opcode histogram: " + ", ".join(f"`{op}` x{n}" for op, n in top))
            if "histogram" in e:
                h = e["histogram"]
                lines.append(f"- ops=`{h['total_ops']}`, qubits referenced=`{h['num_qubits_referenced']}`, "
                             f"TEQ (excl. rotations)=`{h['teq_excluding_rotations']:.2f}`")
                top = list(h["op_counts"].items())[:10]
                lines.append("- gate histogram: " + ", ".join(f"`{op}` x{n}" for op, n in top))
            if "live_intervals" in e:
                li = e["live_intervals"]
                lines.append(f"- live-interval peak: all=`{li['peak_live_qubits']}`, "
                             f"ancillas=`{li['peak_live_ancillas']}` "
                             f"(protected=`{li['protected_qubits']}`, ancillas referenced=`{li['ancillas_referenced']}`)")
            if "rotations" in e:
                r = e["rotations"]
                lines.append(f"- rotations: sites=`{r['n_rotation_sites']}` "
                             f"(generic=`{r['generic_rotations']}`, t-like=`{r['t_like']}`, "
                             f"clifford-like=`{r['clifford_like']}`), conditioned=`{r['has_conditioned_z_pow']}`")
            if "npz_sha256" in e:
                lines.append(f"- npz sha256=`{e['npz_sha256']}`")
                aw = e.get("angle_words")
                if aw:
                    lines.append(f"- angle words: `{aw['count']}` addresses x `{aw.get('num_angle_columns')}` angle columns, "
                                 f"values `{aw.get('value_bits')}` bits (max `{aw.get('max_value')}`), "
                                 f"ones density=`{aw.get('density_ones')}`")
                if e.get("angle_files"):
                    lines.append(f"- angle files: `{len(e['angle_files'])}` "
                                 f"(`{e.get('angle_file_bytes', 0) / 1e6:.2f} MB`)")
                for name, arr in (e.get("arrays") or {}).items():
                    lines.append(f"  - `{name}`: shape=`{arr['shape']}`, dtype=`{arr['dtype']}`")
            lines.append("")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VQCC candidate circuit anatomy analyzer")
    parser.add_argument("--work-dir", default=".")
    parser.add_argument("--report", default="analysis/CIRCUIT_ANATOMY.md")
    parser.add_argument("--json-out", default="analysis/circuit_anatomy.json")
    args = parser.parse_args(argv)

    # The anatomy step must never take the whole workflow down: any failure is
    # recorded in the report itself so the commit step still publishes it.
    tb_text = None
    try:
        report = analyze_workspace(args.work_dir)
    except BaseException as exc:  # noqa: BLE001 - record and continue
        import traceback

        tb_text = traceback.format_exc()
        print(tb_text, file=sys.stderr)
        report = {
            "work_dir": str(args.work_dir),
            "fatal": f"{type(exc).__name__}: {exc}",
            "traceback": tb_text,
            "circuits": {"invsqrt": [], "dqi": [], "dfthcsos": []},
        }
    try:
        md = render_markdown(report)
    except BaseException as exc:  # noqa: BLE001 - record and continue
        import traceback

        tb_text = tb_text or traceback.format_exc()
        print(tb_text, file=sys.stderr)
        md = (
            "# Circuit Anatomy Report\n\n"
            f"render failed: `{type(exc).__name__}: {exc}`\n\n"
            f"```\n{tb_text}\n```\n"
        )

    root = Path(args.work_dir).resolve()
    report_path = Path(args.report)
    if not report_path.is_absolute():
        report_path = root / report_path
    json_path = Path(args.json_out)
    if not json_path.is_absolute():
        json_path = root / json_path
    report_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(md, encoding="utf-8")
    json_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(f"Wrote {report_path} and {json_path}")
    if tb_text is not None:
        # Exit 0 even after recorded failures: the workflow's commit step only
        # runs on success, and the traceback is already inside the artifacts.
        print("anatomy completed with recorded errors", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
