"""Diagnostic anatomy extractor for VQCC verifiers, top-10 notebooks, and SOTA circuits.

Produces compact, secret-free Markdown and JSON summaries under ``analysis/`` so
algorithmic bottlenecks and exact verifier constraints can be studied offline.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from vqcc.build_submission import discover_candidate_pool


_SECRET_PAT = re.compile(
    r"KGAT_[A-Za-z0-9_-]{8,}|(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
)


def _redact_secrets(text: str) -> str:
    return _SECRET_PAT.sub("[REDACTED_TOKEN]", text)


def _truncate_text(text: str, max_chars: int) -> str:
    text = _redact_secrets(text)
    if len(text) <= max_chars:
        return text
    half = max_chars // 2
    return text[:half] + "\n... [truncated] ...\n" + text[-half:]


def summarize_verifiers(verifiers_dir: Path, kickmix_dir: Path | None = None) -> dict[str, Any]:
    """Read verifier Python files and kickmix Python/stub interfaces."""
    out: dict[str, Any] = {"verifiers": {}, "kickmix_stubs": {}}
    if verifiers_dir.is_dir():
        for p in sorted(verifiers_dir.rglob("*.py")):
            rel = str(p.relative_to(verifiers_dir))
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
            except Exception as exc:
                content = f"<read error: {exc}>"
            out["verifiers"][rel] = _truncate_text(content, 48000)
    if kickmix_dir and kickmix_dir.is_dir():
        for ext in ("*.py", "*.pyi"):
            for p in sorted(kickmix_dir.rglob(ext)):
                rel = str(p.relative_to(kickmix_dir))
                try:
                    content = p.read_text(encoding="utf-8", errors="replace")
                except Exception as exc:
                    content = f"<read error: {exc}>"
                out["kickmix_stubs"][rel] = _truncate_text(content, 32000)
    return out


def _circuit_stats(circ_path: Path, kickmix_dir: Path) -> dict[str, Any]:
    import sys

    if str(kickmix_dir) not in sys.path:
        sys.path.insert(0, str(kickmix_dir))
    import kickmix  # type: ignore

    fmt = circ_path.suffix.lstrip(".")
    circ = kickmix.Circuit.from_file(str(circ_path), format=fmt)
    op_stats = circ.operation_statistics()
    stats_dict: dict[str, Any] = {}
    for attr in (
        "num_toffoli_like",
        "num_t",
        "num_clifford",
        "num_x",
        "num_cx",
        "num_ccx",
        "num_z",
        "num_cz",
        "num_ccz",
        "num_cswap",
        "num_swap",
        "num_hmr",
        "num_r",
    ):
        if hasattr(op_stats, attr):
            val = getattr(op_stats, attr)
            if callable(val):
                try:
                    val = val()
                except Exception:
                    continue
            stats_dict[attr] = int(val) if isinstance(val, (int, np.integer)) else val
    if hasattr(op_stats, "num_z_pow") and callable(op_stats.num_z_pow):
        for lvl in (0, 3, 4):
            try:
                stats_dict[f"num_z_pow_lvl{lvl}"] = int(op_stats.num_z_pow(min_clifford_hierarchy_level=lvl))
            except Exception:
                pass
    if isinstance(op_stats, dict):
        stats_dict["raw"] = {str(k): int(v) for k, v in op_stats.items()}
    else:
        try:
            stats_dict["raw"] = {str(k): int(v) for k, v in dict(op_stats).items()}
        except Exception:
            stats_dict["raw_repr"] = str(op_stats)

    regs = {}
    try:
        for name, qids in circ.register_data.items():
            qlist = [str(x) for x in list(qids)]
            regs[str(name)] = {
                "count": len(qlist),
                "first": qlist[0] if qlist else None,
                "last": qlist[-1] if qlist else None,
            }
    except Exception as exc:
        regs["_err"] = str(exc)

    # Probe kickmix.Circuit API attributes & iteration capability
    circ_api = [m for m in dir(circ) if not m.startswith("_")]

    # Stream kmx lines for small/medium circuits, or iterate circuit if iterable
    op_counts: Counter[str] = Counter()
    z_pow_angles: Counter[str] = Counter()
    z_pow_sites: list[dict[str, Any]] = []
    bucket_ccx = [0] * 10
    bucket_hmr = [0] * 10
    bucket_push = [0] * 10
    qubit_ccx_hits: Counter[int] = Counter()
    total_ops = 0
    try:
        sz = circ_path.stat().st_size
        if sz <= 80 * 1024 * 1024:
            kmx_tmp = circ_path.with_suffix(".anatomy.tmp.kmx")
            try:
                circ.to_file(str(kmx_tmp), format="kmx")
                n_lines = 0
                with kmx_tmp.open("r", encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        s = line.strip()
                        if not s or s[0] == "#":
                            continue
                        n_lines += 1
                bucket_sz = max(1, (n_lines + 9) // 10)
                idx = 0
                with kmx_tmp.open("r", encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        s = line.strip()
                        if not s or s[0] == "#":
                            continue
                        toks = s.split()
                        op = toks[0]
                        op_counts[op] += 1
                        b_idx = min(9, idx // bucket_sz)
                        if op not in ("REGISTER", "APPEND_TO_REGISTER"):
                            total_ops += 1
                        if op in ("CCX", "CCZ", "CSWAP"):
                            bucket_ccx[b_idx] += 1
                            for t in toks[1:]:
                                if t.startswith("q") and t[1:].isdigit():
                                    qubit_ccx_hits[int(t[1:])] += 1
                        elif op == "HMR":
                            bucket_hmr[b_idx] += 1
                        elif op == "PUSH_CONDITION":
                            bucket_push[b_idx] += 1
                        if op == "Z_POW" and len(toks) >= 3:
                            z_pow_angles[toks[2]] += 1
                            if len(z_pow_sites) < 80:
                                z_pow_sites.append({"idx": idx, "q": toks[1], "ht": toks[2]})
                        idx += 1
            finally:
                kmx_tmp.unlink(missing_ok=True)
        else:
            # Large circuit (e.g., dqi 1GB): probe in-memory iteration if supported
            try:
                n_total = len(circ)
                bucket_sz = max(1, (n_total + 9) // 10)
                for idx, inst in enumerate(circ):
                    s = str(inst).strip()
                    toks = s.split()
                    if not toks:
                        continue
                    op = toks[0]
                    op_counts[op] += 1
                    b_idx = min(9, idx // bucket_sz)
                    if op in ("CCX", "CCZ", "CSWAP"):
                        bucket_ccx[b_idx] += 1
                    elif op == "HMR":
                        bucket_hmr[b_idx] += 1
                    elif op == "PUSH_CONDITION":
                        bucket_push[b_idx] += 1
                    total_ops += 1
            except Exception as iter_exc:
                stats_dict["iter_err"] = str(iter_exc)
    except Exception as exc:
        stats_dict["stream_err"] = str(exc)

    return {
        "path": str(circ_path),
        "size_bytes": circ_path.stat().st_size,
        "num_qubits": int(circ.num_qubits),
        "num_bits": int(circ.num_bits),
        "num_registers": int(circ.num_registers),
        "circ_api": circ_api,
        "registers": regs if len(regs) <= 40 else {k: regs[k] for k in list(regs)[:10]},
        "operation_statistics": stats_dict,
        "op_counts": dict(op_counts.most_common(30)),
        "total_ops": total_ops,
        "bucket_ccx_deciles": bucket_ccx,
        "bucket_hmr_deciles": bucket_hmr,
        "bucket_push_deciles": bucket_push,
        "qubit_ccx_hits": dict(sorted(qubit_ccx_hits.items())),
        "z_pow_unique_angles": len(z_pow_angles),
        "z_pow_top_angles": dict(z_pow_angles.most_common(20)),
        "z_pow_sites": z_pow_sites,
    }


def _dfthcsos_stats(dft_dir: Path, kickmix_dir: Path) -> dict[str, Any]:
    npz_path = dft_dir / "submission.npz"
    info: dict[str, Any] = {"dir": str(dft_dir), "arrays": {}, "angles": []}
    if npz_path.is_file():
        with np.load(npz_path, allow_pickle=False) as z:
            for k in z.files:
                arr = np.asarray(z[k])
                entry: dict[str, Any] = {
                    "shape": list(arr.shape),
                    "dtype": str(arr.dtype),
                }
                if arr.dtype.kind == "f" and arr.size > 0:
                    entry["min"] = float(np.min(arr))
                    entry["max"] = float(np.max(arr))
                    entry["l1"] = float(np.sum(np.abs(arr)))
                    entry["l2"] = float(np.linalg.norm(arr))
                    entry["exact_zeros"] = int(np.sum(arr == 0.0))
                    entry["near_zeros_1e_6"] = int(np.sum(np.abs(arr) < 1e-6))
                elif k == "tree_edges":
                    entry["edges"] = arr.tolist()[:80]
                info["arrays"][k] = entry

    angle_files = sorted(
        [p for p in dft_dir.iterdir() if p.is_file() and re.match(r"^angle_k_\d+\.(kmb|kmx)$", p.name)],
        key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)),  # type: ignore[union-attr]
    )
    for af in angle_files:
        try:
            st = _circuit_stats(af, kickmix_dir)
            info["angles"].append(
                {
                    "name": af.name,
                    "size_bytes": st["size_bytes"],
                    "num_qubits": st["num_qubits"],
                    "num_bits": st["num_bits"],
                    "registers": st["registers"],
                    "op_counts": st["op_counts"],
                    "operation_statistics": st["operation_statistics"],
                }
            )
        except Exception as exc:
            info["angles"].append({"name": af.name, "error": str(exc)})

    # Also run fast 1-shot official dfthcsos verify to capture exact resources & metrics
    try:
        import sys
        verifiers_root = dft_dir.parents[3] / "competition" / "verifiers"
        for cand_ver in (Path("downloads/competition/verifiers"), verifiers_root):
            if cand_ver.is_dir() and str(cand_ver.resolve()) not in sys.path:
                sys.path.insert(0, str(cand_ver.resolve()))
        if str(kickmix_dir) not in sys.path:
            sys.path.insert(0, str(kickmix_dir))
        from dfthcsos.verify import verify as dft_verify  # type: ignore

        info["official_verify_1shot"] = dft_verify(dft_dir, shots_per_address=1)
    except Exception as exc:
        info["official_verify_1shot_err"] = str(exc)
    return info


def _summarize_top10_notebooks(downloads_dir: Path) -> list[dict[str, Any]]:
    top_dir = downloads_dir / "top10"
    results: list[dict[str, Any]] = []
    if not top_dir.is_dir():
        return results
    for entry_dir in sorted(top_dir.iterdir()):
        if not entry_dir.is_dir():
            continue
        item: dict[str, Any] = {"dir": entry_dir.name, "files": [], "notebook_excerpt": ""}
        for p in sorted(entry_dir.rglob("*")):
            if p.is_file() and "_unpacked" not in p.parts:
                item["files"].append({"rel": str(p.relative_to(entry_dir)), "size": p.stat().st_size})
        nb_files = list(entry_dir.rglob("*.ipynb")) + list(entry_dir.rglob("*.py"))
        if nb_files:
            nb = nb_files[0]
            text = nb.read_text(encoding="utf-8", errors="replace")
            if nb.suffix == ".ipynb":
                try:
                    data = json.loads(text)
                    parts = []
                    for c in data.get("cells", []):
                        src = "".join(c.get("source", []))
                        if src.strip():
                            parts.append(f"[{c.get('cell_type')}]\n{src}")
                    text = "\n\n".join(parts)
                except Exception:
                    pass
            item["notebook_excerpt"] = _truncate_text(text, 4000)
        results.append(item)
    return results


def build_anatomy(work_dir: Path | str = ".", manifest_path: Path | str = "analysis/top10_manifest.json") -> dict[str, Any]:
    root = Path(work_dir).resolve()
    verifiers_dir = root / "downloads" / "competition" / "verifiers"
    kickmix_dir = root / "downloads" / "competition" / "kickmix"

    report: dict[str, Any] = {
        "verifier_sources": summarize_verifiers(verifiers_dir, kickmix_dir),
        "kickmix_api": {},
        "candidates": {"invsqrt": [], "dqi": [], "dfthcsos": []},
        "top10_notebooks": _summarize_top10_notebooks(root / "downloads"),
    }
    try:
        import sys
        if str(kickmix_dir) not in sys.path:
            sys.path.insert(0, str(kickmix_dir))
        import kickmix  # type: ignore

        report["kickmix_api"] = {
            "module": [m for m in dir(kickmix) if not m.startswith("_")],
            "CircuitBuilder": [m for m in dir(kickmix.CircuitBuilder) if not m.startswith("_")] if hasattr(kickmix, "CircuitBuilder") else [],
            "Circuit": [m for m in dir(kickmix.Circuit) if not m.startswith("_")] if hasattr(kickmix, "Circuit") else [],
        }
    except Exception as exc:
        report["kickmix_api_err"] = str(exc)

    pool = discover_candidate_pool(root, manifest_path=manifest_path, include_sample_submission=True)
    for cand in pool["invsqrt"][:3]:
        try:
            st = _circuit_stats(cand.path, kickmix_dir)
            st["source"] = cand.source_label
            st["sha256"] = cand.fingerprint[:12]
            report["candidates"]["invsqrt"].append(st)
        except Exception as exc:
            report["candidates"]["invsqrt"].append({"source": cand.source_label, "error": str(exc)})

    for cand in pool["dqi"][:3]:
        try:
            st = _circuit_stats(cand.path, kickmix_dir)
            st["source"] = cand.source_label
            st["sha256"] = cand.fingerprint[:12]
            report["candidates"]["dqi"].append(st)
        except Exception as exc:
            report["candidates"]["dqi"].append({"source": cand.source_label, "error": str(exc)})

    for cand in pool["dfthcsos"][:1]:
        try:
            st = _dfthcsos_stats(cand.path, kickmix_dir)
            st["source"] = cand.source_label
            st["sha256"] = cand.fingerprint[:12]
            report["candidates"]["dfthcsos"].append(st)
        except Exception as exc:
            report["candidates"]["dfthcsos"].append({"source": cand.source_label, "error": str(exc)})

    return report


def render_markdown(report: dict[str, Any]) -> str:
    lines = ["# Verifier & Candidate Circuit Anatomy", ""]
    lines.append("## 1. Official Verifier Source Files")
    for rel, src in report.get("verifier_sources", {}).get("verifiers", {}).items():
        lines.append(f"### `{rel}`")
        lines.append("```python")
        lines.append(src)
        lines.append("```")
        lines.append("")

    lines.append("## 2. Kickmix Interfaces")
    for rel, src in report.get("verifier_sources", {}).get("kickmix_stubs", {}).items():
        lines.append(f"### `{rel}`")
        lines.append("```python")
        lines.append(src)
        lines.append("```")
        lines.append("")

    lines.append("## 3. Candidate Circuits Anatomy")
    for task in ("invsqrt", "dqi", "dfthcsos"):
        lines.append(f"### Task: `{task}`")
        lines.append("```json")
        lines.append(json.dumps(report.get("candidates", {}).get(task, []), indent=2, default=str))
        lines.append("```")
        lines.append("")

    lines.append("## 4. Top-10 Notebook Excerpts")
    for nb in report.get("top10_notebooks", []):
        lines.append(f"### `{nb.get('dir')}`")
        lines.append(f"Files: `{json.dumps(nb.get('files', []), default=str)}`")
        lines.append("```")
        lines.append(nb.get("notebook_excerpt", ""))
        lines.append("```")
        lines.append("")

    return _redact_secrets("\n".join(lines))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract VQCC verifier & circuit anatomy.")
    parser.add_argument("--work-dir", default=".")
    parser.add_argument("--manifest", default="analysis/top10_manifest.json")
    parser.add_argument("--md-out", default="analysis/VERIFIER_ANATOMY.md")
    parser.add_argument("--json-out", default="analysis/VERIFIER_ANATOMY.json")
    args = parser.parse_args(argv)

    root = Path(args.work_dir).resolve()
    rep = build_anatomy(root, manifest_path=args.manifest)
    md = render_markdown(rep)
    json_str = _redact_secrets(json.dumps(rep, indent=2, default=str))
    md_p = root / args.md_out
    json_p = root / args.json_out
    md_p.parent.mkdir(parents=True, exist_ok=True)
    md_p.write_text(md, encoding="utf-8")
    json_p.write_text(json_str, encoding="utf-8")
    print(f"Wrote {md_p} ({md_p.stat().st_size} bytes) and {json_p} ({json_p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
