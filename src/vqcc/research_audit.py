"""Branch-safe research audit script run via GitHub Actions.

Downloads competition verifiers and top-10 Kaggle code entries, dumps verifier
source code, summarizes top-10 notebooks, and audits SOTA baseline circuits so
offline optimization work in the agent sandbox has exact ground-truth data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from vqcc.analyze_entries import generate_analysis_report
from vqcc.build_submission import discover_candidate_pool
from vqcc.kaggle_client import KaggleClient, _safe_unpack_zip
from vqcc.optimizers import import_kickmix
from vqcc.repo_sync import verify_staged_safe
from vqcc.verifier_runner import VerifierPaths, VerifierRunner, compute_gm_score


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _redact(text: str) -> str:
    import re
    return re.sub(r"KGAT_[A-Za-z0-9_-]{8,}", "KGAT_[REDACTED]", text)


def dump_verifiers_source(comp_dir: Path, out_file: Path) -> None:
    """Concatenate all Python/Markdown files in competition/verifiers and kickmix."""
    sections: list[str] = []
    for base_name in ("verifiers", "kickmix"):
        base = comp_dir / base_name
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            if p.suffix.lower() not in {".py", ".pyi", ".md", ".txt", ".json"}:
                continue
            if p.stat().st_size > 512 * 1024:
                continue
            rel = p.relative_to(comp_dir).as_posix()
            text = _redact(p.read_text(encoding="utf-8", errors="replace"))
            sections.append(f"{'=' * 80}\nFILE: {rel} ({p.stat().st_size} bytes)\n{'=' * 80}\n{text}\n")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("\n".join(sections), encoding="utf-8")


def dump_top10_notebooks(manifest_path: Path, work_dir: Path, out_file: Path) -> None:
    """Summarize all downloaded top-10 notebooks, their cells, logs, and output files."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    lines: list[str] = [
        f"# Top-10 Kaggle Code Entries Detailed Dump",
        f"- Fetched at: `{manifest.get('fetched_at_utc')}`",
        f"- Entries: `{len(manifest.get('entries', []))}`",
        "",
    ]
    for entry in manifest.get("entries", []):
        rank = entry.get("rank")
        ref = entry.get("ref")
        score = entry.get("claimed_score")
        title = entry.get("title")
        lines.append(f"## #{rank} `{ref}` (claimed_score={score})")
        lines.append(f"- Title: {title}")
        lines.append(f"- Output status: `{entry.get('output_status')}`, votes: `{entry.get('votes')}`")

        nb_rel = entry.get("notebook_path")
        if nb_rel:
            nb_path = work_dir / nb_rel
            if nb_path.is_file():
                try:
                    raw = _redact(nb_path.read_text(encoding="utf-8", errors="replace"))
                    if nb_path.suffix == ".ipynb":
                        nb = json.loads(raw)
                        for c_idx, cell in enumerate(nb.get("cells", [])):
                            ctype = cell.get("cell_type", "code")
                            src = "".join(cell.get("source", [])) if isinstance(cell.get("source"), list) else str(cell.get("source", ""))
                            src = src.strip()
                            if not src:
                                continue
                            lines.append(f"\n### Cell {c_idx} ({ctype})")
                            lines.append("```" + ("python" if ctype == "code" else "markdown"))
                            lines.append(src[:4000])
                            if len(src) > 4000:
                                lines.append("... [truncated]")
                            lines.append("```")
                    else:
                        lines.append("\n### Script")
                        lines.append("```python")
                        lines.append(raw[:6000])
                        lines.append("```")
                except Exception as exc:
                    lines.append(f"- Notebook parse error: `{exc}`")

        log_rel = entry.get("log_path")
        if log_rel:
            lp = work_dir / log_rel
            if lp.is_file():
                ltxt = _redact(lp.read_text(encoding="utf-8", errors="replace"))
                lines.append("\n### Log (tail)")
                lines.append("```text")
                lines.append(ltxt[-2500:])
                lines.append("```")

        out_files = entry.get("output_files", [])
        if out_files:
            lines.append("\n### Output Files")
            for f in out_files[:30]:
                lines.append(f"- `{f.get('name')}` ({f.get('size_bytes')} bytes)")
        lines.append("")

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("\n".join(lines), encoding="utf-8")


def audit_baselines(work_dir: Path, manifest_path: Path, out_json: Path) -> None:
    """Inspect unique SOTA candidates via kickmix and official verifiers."""
    import numpy as np

    paths = VerifierPaths.discover(work_dir)
    runner = VerifierRunner(paths=paths, work_dir=work_dir)
    km = import_kickmix(paths.kickmix_dir)
    pool = discover_candidate_pool(work_dir, manifest_path=manifest_path, include_sample_submission=True)

    audit: dict[str, Any] = {
        "pool_counts": {k: len(v) for k, v in pool.items()},
        "invsqrt": [],
        "dqi": [],
        "dfthcsos": [],
    }

    def _circ_stats(path: Path) -> dict[str, Any]:
        c = km.Circuit.from_file(str(path), format="auto")
        st = c.operation_statistics()
        regs = {}
        try:
            for k, v in c.register_data.items():
                regs[str(k)] = len(v)
        except Exception:
            pass
        info: dict[str, Any] = {
            "num_qubits": int(c.num_qubits),
            "num_bits": int(getattr(c, "num_bits", 0)),
            "registers": regs,
            "stats_repr": repr(st),
        }
        for attr in (
            "num_instructions",
            "num_toffoli_like",
            "num_t_like",
            "num_clifford_like",
            "num_cx_like",
        ):
            if hasattr(st, attr):
                val = getattr(st, attr)
                info[attr] = int(val() if callable(val) else val)
        if hasattr(st, "num_z_pow"):
            try:
                info["num_z_pow_non_t"] = int(st.num_z_pow(min_clifford_hierarchy_level=4))
            except Exception:
                pass
        if hasattr(st, "counts"):
            try:
                info["op_counts"] = {str(k): int(v) for k, v in dict(st.counts).items()}
            except Exception:
                pass
        return info

    # Audit top 2 invsqrt candidates
    for cand in pool["invsqrt"][:2]:
        item: dict[str, Any] = {
            "label": cand.source_label,
            "sha256": cand.fingerprint,
            "size_bytes": cand.path.stat().st_size,
            "circuit_stats": _circ_stats(cand.path),
            "verify_fast": runner.verify_invsqrt(cand.path, salt="", shots_per_x=64),
        }
        audit["invsqrt"].append(item)

    # Audit top 2 dqi candidates
    for cand in pool["dqi"][:2]:
        item = {
            "label": cand.source_label,
            "sha256": cand.fingerprint,
            "size_bytes": cand.path.stat().st_size,
            "circuit_stats": _circ_stats(cand.path),
            "verify_fast": runner.verify_dqi(cand.path, salt="", num_shots=4096, require_zero_failures=True),
        }
        audit["dqi"].append(item)

    # Audit top 3 dfthcsos candidates
    for cand in pool["dfthcsos"][:3]:
        npz_p = cand.path / "submission.npz"
        npz_info: dict[str, Any] = {}
        with np.load(npz_p, allow_pickle=False) as z:
            for k in z.files:
                arr = z[k]
                npz_info[k] = {
                    "shape": list(arr.shape),
                    "dtype": str(arr.dtype),
                    "min": float(np.min(arr)) if arr.size else None,
                    "max": float(np.max(arr)) if arr.size else None,
                    "l1": float(np.sum(np.abs(arr))) if arr.size else None,
                }
        angle_files = sorted(cand.path.glob("angle_k_*"))
        angle_stats = []
        for ap in angle_files:
            cs = _circ_stats(ap)
            cs["name"] = ap.name
            angle_stats.append(cs)
        item = {
            "label": cand.source_label,
            "fingerprint": cand.fingerprint,
            "npz_sha256": _sha256(npz_p),
            "npz_arrays": npz_info,
            "num_angle_files": len(angle_files),
            "angle_stats": angle_stats,
            "verify_fast": runner.verify_dfthcsos(cand.path, salt="", shots_per_address=4, strict_margins=False),
        }
        audit["dfthcsos"].append(item)

    # Compute fast GM from top pass candidates
    costs = {}
    for task in ("invsqrt", "dqi", "dfthcsos"):
        for c in audit[task]:
            vf = c["verify_fast"]
            if vf.get("status") == "PASS" and vf.get("cost") is not None:
                costs[task] = float(vf["cost"])
                break
    if len(costs) == 3:
        audit["fast_baseline_gm"] = compute_gm_score(costs)
        audit["fast_baseline_costs"] = costs

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(audit, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VQCC research audit on GitHub Actions")
    parser.add_argument("--work-dir", default=".")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args(argv)

    root = Path(args.work_dir).resolve()
    client = KaggleClient(work_dir=root)
    manifest_path = root / "analysis" / "top10_manifest.json"
    client.run_download(
        output_dir=root / "downloads",
        manifest_path=manifest_path,
        limit=args.limit,
        download_competition=True,
        download_aux_sources=True,
        aux_max_seconds=90.0,
        aux_max_kernels=5,
        aux_max_datasets=5,
    )
    for sub_zip in sorted((root / "downloads" / "top10").glob("*/output/submission.zip")):
        target_dir = sub_zip.parent / "_unpacked" / sub_zip.stem
        if not target_dir.exists():
            try:
                _safe_unpack_zip(
                    sub_zip,
                    target_dir,
                    budget=client.budget,
                    sha256_blobs=client._sha256_blobs,
                )
            except Exception as exc:
                print(f"Warning unpacking {sub_zip}: {exc}")

    generate_analysis_report(
        manifest_path=manifest_path,
        work_dir=root,
        report_path=root / "analysis" / "ANALYSIS_REPORT.md",
    )

    research_dir = root / "research"
    dump_verifiers_source(root / "downloads" / "competition", research_dir / "verifiers_source.txt")
    dump_top10_notebooks(manifest_path, root, research_dir / "top10_notebooks_summary.md")
    audit_baselines(root, manifest_path, research_dir / "baseline_circuits_audit.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
