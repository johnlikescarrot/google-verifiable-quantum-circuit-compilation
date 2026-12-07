"""Fast Experiment Lab #10:
1) Inspect dqi 0af13d33: quantum gate histogram, exact ancilla count & peak, sample quantum ops around 82.255M and end
2) Inspect invsqrt 19ac00a3: Toffoli & Z_POW count by op-index bucket (0..1000..35426)
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from collections import Counter
from pathlib import Path
from typing import Any

from vqcc.research_audit import _redact
from vqcc.verifier_runner import VerifierPaths


def inspect_dqi(dqi_path: Path, km: Any) -> dict[str, Any]:
    # Stream binary kmb via kmx OR load circuit directly (3.5 GB kmx vs 1.0 GB kmb in RAM)
    # 0af13d33 loads in ~20s via km.Circuit.from_file? Check memory!
    # Wait: use km.Circuit.from_file(str(dqi_path), format='kmb') if it fits in 16 GB RAM
    c = km.Circuit.from_file(str(dqi_path), format="kmb")
    stats = c.operation_statistics()
    # Stream to kmx in a pipe or iterate? Better: write kmx to temp file and scan line-by-line!
    tmp_kmx = dqi_path.parent / "dqi_tmp.kmx"
    c.to_file(str(tmp_kmx), format="kmx")
    del c

    q_counts: Counter[str] = Counter()
    c_counts: Counter[str] = Counter()
    first_q_line = None
    first_q_ops: list[str] = []
    last_q_ops: list[str] = []
    marks: list[tuple[int, str]] = []
    q_used_non_s: set[int] = set()
    block_samples: list[str] = []

    line_idx = 0
    q_idx = 0
    with tmp_kmx.open("r", encoding="utf-8", buffering=4 * 1024 * 1024) as fh:
        for raw in fh:
            s = raw.strip()
            if not s or s[0] == "#":
                continue
            sp = s.split()
            op = sp[0]
            if op == "MARK":
                marks.append((line_idx, s))
            if op in ("REGISTER", "APPEND_TO_REGISTER", "MARK", "INFO_TAG"):
                line_idx += 1
                continue
            if op.startswith("BIT_") or op in ("PUSH_CONDITION", "POP_CONDITION"):
                c_counts[op] += 1
                line_idx += 1
                continue
            # Quantum or measurement op!
            if first_q_line is None:
                first_q_line = line_idx
            q_counts[op] += 1
            for tok in sp[1:]:
                if tok.startswith("q"):
                    qid = int(tok[1:])
                    if qid >= 840:
                        q_used_non_s.add(qid)
            if len(first_q_ops) < 120:
                first_q_ops.append(f"{line_idx}: {s}")
            last_q_ops.append(f"{line_idx}: {s}")
            if len(last_q_ops) > 120:
                last_q_ops.pop(0)
            if 50000 <= q_idx < 50120:
                block_samples.append(f"{line_idx}: {s}")
            q_idx += 1
            line_idx += 1

    tmp_kmx.unlink(missing_ok=True)
    return {
        "total_lines": line_idx,
        "first_q_line": first_q_line,
        "total_q_ops": q_idx,
        "q_counts": dict(q_counts),
        "c_counts": dict(c_counts),
        "n_ancilla_qids": len(q_used_non_s),
        "min_anc": min(q_used_non_s) if q_used_non_s else None,
        "max_anc": max(q_used_non_s) if q_used_non_s else None,
        "marks": marks[:60],
        "first_q_ops": first_q_ops,
        "mid_q_ops_50k": block_samples,
        "last_q_ops": last_q_ops,
        "num_toffoli_like": int(stats.num_toffoli_like),
    }


def inspect_invsqrt(inv_path: Path, km: Any) -> dict[str, Any]:
    c = km.Circuit.from_file(str(inv_path), format="kmb")
    ops = [ln for ln in str(c).splitlines() if ln and not ln.startswith(("APPEND_TO_REGISTER", "REGISTER"))]
    buckets: list[dict[str, Any]] = []
    step = 2000
    for start in range(0, len(ops), step):
        cnt: Counter[str] = Counter()
        qs: set[int] = set()
        for ln in ops[start : start + step]:
            sp = ln.split()
            cnt[sp[0]] += 1
            for tok in sp[1:]:
                if tok.startswith("q"):
                    qs.add(int(tok[1:]))
        buckets.append({
            "range": f"{start}..{min(len(ops), start + step)}",
            "counts": dict(cnt),
            "n_qubits_touched": len(qs),
        })
    # Also dump ops[9900:10350] (Z_POW phase block)
    return {
        "total_ops": len(ops),
        "buckets": buckets,
        "ops_9900_10350": ops[9900:10350],
    }


def run_lab(work_dir: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        vpaths = VerifierPaths.discover(work_dir)
        sys.path.insert(0, str(vpaths.kickmix_dir))
        import kickmix as km
    except Exception:
        out["setup_err"] = traceback.format_exc()
        return out

    rel_dir = work_dir / "downloads" / "release_candidate"
    try:
        out["invsqrt"] = inspect_invsqrt(rel_dir / "invsqrt.kmb", km)
    except Exception:
        out["invsqrt_err"] = traceback.format_exc()
    try:
        out["dqi"] = inspect_dqi(rel_dir / "dqi.kmb", km)
    except Exception:
        out["dqi_err"] = traceback.format_exc()
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--work-dir", default=".")
    args = p.parse_args()
    work_dir = Path(args.work_dir).resolve()
    res = run_lab(work_dir)
    res_dir = work_dir / "research"
    res_dir.mkdir(parents=True, exist_ok=True)
    text = _redact(json.dumps(res, indent=2, default=str))
    (res_dir / "deep_anatomy.json").write_text(text + "\n", encoding="utf-8")
    print(f"Wrote research/deep_anatomy.json ({len(text):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
