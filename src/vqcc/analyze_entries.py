"""Analyzer for Top-10 VQCC Kaggle entries, logs, notebooks, and circuit artifacts."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from vqcc import COMPETITION_ID, COMPETITION_SLUG, REF_COST, TARGET_GM_SCORE

TASK_METRIC_PATTERNS = {
    "invsqrt_cost": [
        re.compile(r"invsqrt[^0-9\n]{0,40}cost\s*[:=]\s*([0-9][0-9,_]*(?:\.[0-9]+)?)", re.I),
        re.compile(r"invsqrt\s*[:=]\s*([0-9]{4,7}(?:\.[0-9]+)?)", re.I),
    ],
    "dqi_cost": [
        re.compile(r"dqi[^0-9\n]{0,40}cost\s*[:=]\s*([0-9][0-9,_]*(?:\.[0-9]+)?)", re.I),
    ],
    "dfthcsos_cost": [
        re.compile(r"dfthcsos[^0-9\n]{0,40}cost\s*[:=]\s*([0-9][0-9,_]*(?:\.[0-9]+)?)", re.I),
    ],
    "gm_score": [
        re.compile(r"(?:gm[_\s-]*score|total[_\s-]*score|final[_\s-]*score|score)\s*[:=]\s*([1-9]\d\.\d{2,6})", re.I),
    ],
}

TECHNIQUE_KEYWORDS = {
    "minimax / LP rotation tuning": ["minimax", "linprog", "lp ", "remez", "rotation", "eps"],
    "qubit compaction / wire reuse": ["wire reuse", "reuse", "uncompute", "compact", "ancilla", "qubit"],
    "gauge rotation / one-norm refit": ["gauge", "one-norm", "lambda", "refit", "gram", "h1_i", "h2_i", "hsym"],
    "loader / QROM / tree compression": ["loader", "qrom", "tree_edges", "angle_k", "ccx", "toffoli"],
    "fused / Schur / MBUC DQI": ["dqi", "schur", "syndrome", "mbuc", "reed-solomon", "fused"],
    "private-salt / tightness audit": ["salt", "tightness", "margin", "e_gap", "error_1", "error_2"],
}


def _parse_float(raw: str) -> float | None:
    try:
        return float(raw.replace(",", "").replace("_", ""))
    except ValueError:
        return None


def _parse_notebook(nb_path: Path | None) -> dict[str, Any]:
    if not nb_path or not nb_path.exists():
        return {
            "exists": False,
            "code_cells": 0,
            "markdown_cells": 0,
            "headings": [],
            "imports": [],
            "text": "",
            "markdown_text": "",
            "code_text": "",
            "cell_outputs_text": "",
        }

    raw = nb_path.read_text(encoding="utf-8", errors="replace")
    if nb_path.suffix != ".ipynb":
        imports = sorted(set(re.findall(r"^(?:import|from)\s+([a-zA-Z0-9_.-]+)", raw, re.M)))
        return {
            "exists": True,
            "code_cells": 1,
            "markdown_cells": 0,
            "headings": [],
            "imports": imports,
            "text": raw,
            "markdown_text": "",
            "code_text": raw,
            "cell_outputs_text": "",
        }

    try:
        nb = json.loads(raw)
    except json.JSONDecodeError:
        return {
            "exists": True,
            "code_cells": 0,
            "markdown_cells": 0,
            "headings": [],
            "imports": [],
            "text": raw,
            "markdown_text": "",
            "code_text": "",
            "cell_outputs_text": "",
        }

    md_parts: list[str] = []
    code_parts: list[str] = []
    out_parts: list[str] = []
    headings: list[str] = []
    code_cells = 0
    md_cells = 0

    for cell in nb.get("cells", []):
        ctype = cell.get("cell_type", "")
        src = cell.get("source", [])
        text = "".join(src) if isinstance(src, list) else str(src)
        if ctype == "markdown":
            md_cells += 1
            md_parts.append(text)
            for line in text.splitlines():
                if line.lstrip().startswith("#"):
                    headings.append(line.strip()[:120])
        elif ctype == "code":
            code_cells += 1
            code_parts.append(text)
            for out in cell.get("outputs", []) or []:
                otype = out.get("output_type", "")
                if otype == "stream":
                    t = out.get("text", [])
                    out_parts.append("".join(t) if isinstance(t, list) else str(t))
                elif otype in {"execute_result", "display_data"}:
                    data = out.get("data", {})
                    if "text/plain" in data:
                        t = data["text/plain"]
                        out_parts.append("".join(t) if isinstance(t, list) else str(t))

    code_text = "\n".join(code_parts)
    md_text = "\n".join(md_parts)
    out_text = "\n".join(out_parts)
    imports = sorted(set(re.findall(r"^(?:import|from)\s+([a-zA-Z0-9_.-]+)", code_text, re.M)))

    return {
        "exists": True,
        "code_cells": code_cells,
        "markdown_cells": md_cells,
        "headings": headings[:12],
        "imports": imports,
        "text": "\n".join([md_text, code_text, out_text]),
        "markdown_text": md_text,
        "code_text": code_text,
        "cell_outputs_text": out_text,
    }


def _inspect_npz_artifacts(dfth_candidates: list[dict[str, Any]], work_dir: Path) -> list[dict[str, Any]]:
    details: list[dict[str, Any]] = []
    for cand in dfth_candidates:
        c_dir = work_dir / cand["dir"]
        npz_path = c_dir / "submission.npz"
        info: dict[str, Any] = {
            "dir": cand["dir"],
            "npz_sha256": cand.get("npz_sha256"),
            "angle_count": cand.get("angle_count", 0),
            "arrays": {},
        }
        if npz_path.is_file():
            try:
                with np.load(npz_path, allow_pickle=False) as data:
                    for key in data.files:
                        arr = data[key]
                        info["arrays"][key] = {
                            "shape": list(arr.shape),
                            "dtype": str(arr.dtype),
                        }
            except Exception as exc:
                info["npz_error"] = str(exc)
        details.append(info)
    return details


def _inspect_json_receipts(output_files: list[dict[str, Any]], work_dir: Path) -> list[dict[str, Any]]:
    receipts: list[dict[str, Any]] = []
    for out in output_files:
        lpath = out.get("local_path")
        if not lpath or not str(lpath).lower().endswith(".json"):
            continue
        p = work_dir / lpath
        if not p.is_file():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
            receipts.append({"file": out.get("name", p.name), "data": data})
        except Exception:
            continue
    return receipts


def _extract_metrics(text: str, receipts: list[dict[str, Any]]) -> dict[str, Any]:
    metrics: dict[str, Any] = {}
    for key, patterns in TASK_METRIC_PATTERNS.items():
        for pat in patterns:
            m = pat.search(text)
            if m:
                val = _parse_float(m.group(1))
                if val is not None:
                    metrics[key] = val
                    break

    for rec in receipts:
        d = rec.get("data")
        if isinstance(d, dict):
            for k in ("gm_score", "score", "worst_salt_gm_score"):
                if isinstance(d.get(k), (int, float)) and "gm_score" not in metrics:
                    metrics["gm_score"] = float(d[k])
            for task in ("invsqrt", "dqi", "dfthcsos"):
                sub = d.get(task)
                if isinstance(sub, dict) and isinstance(sub.get("cost"), (int, float)):
                    metrics.setdefault(f"{task}_cost", float(sub["cost"]))
                if isinstance(sub, dict) and isinstance(sub.get("num_qubits"), int):
                    metrics.setdefault(f"{task}_qubits", sub["num_qubits"])
    return metrics


def _detect_techniques(text: str) -> list[str]:
    lower = text.lower()
    found: list[str] = []
    for label, kws in TECHNIQUE_KEYWORDS.items():
        if any(kw in lower for kw in kws):
            found.append(label)
    return found


def harvest_warnings(manifest: dict[str, Any]) -> list[str]:
    """Describe known gaps; an API success does not imply a complete harvest."""
    warnings: list[str] = []
    entries = manifest.get("entries", [])
    expected = manifest.get("query", {}).get("limit", 10)
    if len(entries) != expected:
        warnings.append(f"Requested {expected} entries; recorded {len(entries)}.")
    for entry in entries:
        ref = entry.get("ref", "unknown")
        if not entry.get("notebook_path"):
            warnings.append(f"{ref}: notebook unavailable.")
        if entry.get("output_status") != "ok":
            warnings.append(f"{ref}: output status {entry.get('output_status', 'unknown')}.")
        # Inspect records too: old manifests incorrectly used 'ok' for failures.
        failed = sum(bool(f.get("error")) for f in entry.get("output_files", []))
        if failed:
            warnings.append(f"{ref}: {failed} output file(s) failed to download.")
    for skipped in manifest.get("skipped_kernels", []):
        warnings.append(f"{skipped.get('ref', 'unknown')}: kernel skipped.")
    for kind, sources in manifest.get("auxiliary_sources", {}).items():
        for source in sources:
            if source.get("status") != "ok":
                warnings.append(f"{kind}/{source.get('ref', 'unknown')}: {source.get('status', 'unknown')}.")
    return warnings


def analyze_manifest(
    work_dir: Path | str = ".",
    manifest_path: Path | str = "analysis/top10_manifest.json",
) -> dict[str, Any]:
    """Analyze all entries referenced by top10_manifest.json and return structured summary."""
    root = Path(work_dir).resolve()
    m_path = Path(manifest_path)
    if not m_path.is_absolute():
        m_path = root / m_path

    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    analyzed_entries: list[dict[str, Any]] = []

    invsqrt_sha_owners: dict[str, list[str]] = defaultdict(list)
    dqi_sha_owners: dict[str, list[str]] = defaultdict(list)
    dfth_sha_owners: dict[str, list[str]] = defaultdict(list)

    for entry in manifest.get("entries", []):
        nb_rel = entry.get("notebook_path")
        log_rel = entry.get("log_path")
        nb_path = (root / nb_rel) if nb_rel else None
        log_path = (root / log_rel) if log_rel else None

        nb_info = _parse_notebook(nb_path)
        log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path and log_path.is_file() else ""
        receipts = _inspect_json_receipts(entry.get("output_files", []), root)
        combined_text = "\n".join([entry.get("title", ""), nb_info["text"], log_text])
        metrics = _extract_metrics(combined_text, receipts)
        if entry.get("claimed_score") is not None and "gm_score" not in metrics:
            metrics["gm_score"] = entry["claimed_score"]

        techniques = _detect_techniques(combined_text)
        cands = entry.get("extracted_candidates", {})
        npz_details = _inspect_npz_artifacts(cands.get("dfthcsos", []), root)

        for item in cands.get("invsqrt", []):
            if item.get("sha256"):
                invsqrt_sha_owners[item["sha256"]].append(entry["ref"])
        for item in cands.get("dqi", []):
            if item.get("sha256"):
                dqi_sha_owners[item["sha256"]].append(entry["ref"])
        for item in cands.get("dfthcsos", []):
            if item.get("npz_sha256"):
                dfth_sha_owners[item["npz_sha256"]].append(entry["ref"])

        analyzed_entries.append(
            {
                "rank": entry.get("rank"),
                "ref": entry.get("ref"),
                "title": entry.get("title"),
                "author": entry.get("author"),
                "total_votes": entry.get("total_votes", 0),
                "output_status": entry.get("output_status", "unknown"),
                "claimed_score": entry.get("claimed_score"),
                "extracted_metrics": metrics,
                "techniques": techniques,
                "notebook_stats": {
                    "exists": nb_info["exists"],
                    "code_cells": nb_info["code_cells"],
                    "markdown_cells": nb_info["markdown_cells"],
                    "headings": nb_info["headings"],
                    "imports": nb_info["imports"],
                },
                "log_lines": len(log_text.splitlines()) if log_text else 0,
                "output_file_count": len(entry.get("output_files", [])),
                "candidate_counts": {
                    "invsqrt": len(cands.get("invsqrt", [])),
                    "dqi": len(cands.get("dqi", [])),
                    "dfthcsos": len(cands.get("dfthcsos", [])),
                },
                "dfthcsos_npz_details": npz_details,
                "data_sources": entry.get("data_sources", {}),
                "receipts": [r["file"] for r in receipts],
            }
        )

    best_claimed = max(
        (e["claimed_score"] for e in analyzed_entries if isinstance(e.get("claimed_score"), (int, float))),
        default=33.62520,
    )
    required_ratio_gain = (TARGET_GM_SCORE / best_claimed) ** 3 if best_claimed > 0 else 1.0

    return {
        "competition": manifest.get("competition", COMPETITION_SLUG),
        "competition_id": manifest.get("competition_id", COMPETITION_ID),
        "analyzed_at_utc": datetime.now(timezone.utc).isoformat(),
        "target_gm_score": TARGET_GM_SCORE,
        "harvest_warnings": harvest_warnings(manifest),
        "best_public_claimed": best_claimed,
        "required_product_ratio_multiplier": required_ratio_gain,
        "ref_cost": REF_COST,
        "unique_candidates": {
            "invsqrt": dict(invsqrt_sha_owners),
            "dqi": dict(dqi_sha_owners),
            "dfthcsos": dict(dfth_sha_owners),
        },
        "entries": analyzed_entries,
    }


def render_analysis_report(summary: dict[str, Any]) -> str:
    """Render comprehensive ANALYSIS_REPORT.md markdown from structured analysis summary."""
    best_pub = summary["best_public_claimed"]
    target = summary["target_gm_score"]
    mult = summary["required_product_ratio_multiplier"]
    pct_gain = (mult - 1.0) * 100.0

    lines: list[str] = [
        "# Top-10 Kaggle Entries Analysis Report",
        "",
        f"- **Competition:** `{summary['competition']}` (`competitionId={summary['competition_id']}`)",
        f"- **Analyzed (UTC):** `{summary['analyzed_at_utc']}`",
        f"- **Entries Analyzed:** `{len(summary['entries'])}`",
        "- **Harvest coverage:** " + (
            "KNOWN GAPS — do not describe this as an all-files download."
            if summary.get("harvest_warnings") else
            "No gaps recorded; this is not independent proof of completeness."
        ),
        *[f"  - {warning}" for warning in summary.get("harvest_warnings", [])],
        f"- **Best Public Claimed Score:** `{best_pub:.5f}`",
        f"- **Target Private SOTA Score:** `> {target:.5f}`",
        f"- **Required Product Cost-Ratio Multiplier:** `{mult:.4f}x` (**`+{pct_gain:.2f}%`** combined across `invsqrt`, `dqi`, `dfthcsos`)",
        "",
        "---",
        "",
        "## 1. Reference Baselines & Official Scoring Model",
        "",
        "The competition leaderboard score (higher is better) is the geometric mean of reference-to-submission cost ratios:",
        "",
        r"$$\text{GM} = \left(\frac{C_{\text{ref, invsqrt}}}{C_{\text{invsqrt}}} \cdot \frac{C_{\text{ref, dqi}}}{C_{\text{dqi}}} \cdot \frac{C_{\text{ref, dfthcsos}}}{C_{\text{dfthcsos}}}\right)^{1/3}$$",
        "",
        "| Benchmark | Reference Cost (`REF_COST`) | Cost Formula | Key Acceptance Gates |",
        "|---|---:|---|---|",
        f"| `invsqrt` | `{REF_COST['invsqrt']:.4f}` | `Q * (T_CCX + (T_T + n_rot*(0.56*log2(1/eps) + 5.3))/4)` | `x` width=22, scratch clean, tol `<= 2^-24/sqrt(x)`, `eps > 0` |",
        f"| `dqi` | `{REF_COST['dqi']:.2f}` | `R(eps_+) * Q^2 * T` | No `Z_POW`, syndrome `S` restored, `eps_+ < 1/16` (`delta=2^-128`) |",
        f"| `dfthcsos` | `{REF_COST['dfthcsos']:.4f}` | `lambda_eff * T_total * Q_total` | `max_k Q <= 128`, `error_1, error_2 < 0.020`, `Lambda > 49.0`, `E_gap > 3.914898` |",
        "",
        "---",
        "",
        "## 2. Top-10 Entries Comparison Matrix",
        "",
        "| Rank | Kernel (`owner/slug`) | Claimed Score | Output Status | Votes | Output Files | Candidates (`inv`/`dqi`/`dft`) | Key Techniques |",
        "|---:|---|---:|---|---:|---:|---|---|",
    ]

    for e in summary["entries"]:
        score_str = f"{e['claimed_score']:.5f}" if isinstance(e.get("claimed_score"), (int, float)) else "N/A"
        cc = e["candidate_counts"]
        cand_str = f"{cc['invsqrt']} / {cc['dqi']} / {cc['dfthcsos']}"
        techs = ", ".join(e["techniques"][:3]) if e["techniques"] else "N/A"
        lines.append(
            f"| {e['rank']} | `{e['ref']}` | {score_str} | `{e['output_status']}` | {e['total_votes']} | {e['output_file_count']} | {cand_str} | {techs} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Unique Candidate Artifacts & Deduplication Summary",
            "",
        ]
    )
    for task in ("invsqrt", "dqi", "dfthcsos"):
        owners_map = summary["unique_candidates"].get(task, {})
        lines.append(f"### `{task}` ({len(owners_map)} unique SHA-256 artifact(s))")
        if not owners_map:
            lines.append("- None extracted from downloaded outputs (check auxiliary `dataset_sources`/`kernel_sources`).")
        else:
            for sha, refs in owners_map.items():
                lines.append(f"- `{sha[:12]}...` referenced by: {', '.join(f'`{r}`' for r in refs)}")
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 4. Per-Entry Technical Breakdown",
            "",
        ]
    )

    for e in summary["entries"]:
        nb = e["notebook_stats"]
        ds = e.get("data_sources", {})
        lines.extend(
            [
                f"### #{e['rank']} — `{e['ref']}`",
                f"- **Title:** {e['title']}",
                f"- **Author:** `{e['author']}` | **Votes:** `{e['total_votes']}` | **Output Status:** `{e['output_status']}`",
                f"- **Claimed Score:** `{e['claimed_score']}` | **Extracted Metrics:** `{json.dumps(e['extracted_metrics'])}`",
                f"- **Notebook:** `code_cells={nb['code_cells']}`, `markdown_cells={nb['markdown_cells']}`, `log_lines={e['log_lines']}`, `output_files={e['output_file_count']}`",
                f"- **Data Sources:** `datasets={len(ds.get('datasets', []))}`, `kernels={len(ds.get('kernels', []))}`",
            ]
        )
        if nb["headings"]:
            lines.append(f"- **Notebook Headings:** {' | '.join(nb['headings'][:6])}")
        if e["receipts"]:
            lines.append(f"- **JSON Receipts/Audits:** {', '.join(f'`{r}`' for r in e['receipts'])}")
        if e["dfthcsos_npz_details"]:
            for npz in e["dfthcsos_npz_details"]:
                shapes = {k: v["shape"] for k, v in npz.get("arrays", {}).items()}
                lines.append(
                    f"- **DF-THC Factorization (`{npz['dir']}`):** `angles={npz['angle_count']}`, `npz_sha256={str(npz.get('npz_sha256'))[:12]}`, `arrays={json.dumps(shapes)}`"
                )
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            f"## 5. Bottlenecks, Private-Salt Risk & Optimization Strategy (`> {target:.5f}`)",
            "",
            "### 5.1 Benchmark Bottlenecks",
            "1. **`invsqrt` (Benchmark I):** Current public frontier sits near `~60,128` (`Q=37`, ratio `~34.54`).",
            "   - Cost scales linearly in `Q` and rotation-synthesis overhead `n_rot * (0.56 * log2(1/eps) + 5.3) / 4`.",
            "   - **Lever:** Minimax LP rotation angle re-tuning to maximize `min_margin` (`eps`), dead-control / redundant-gate elimination, and qubit compaction (`Q < 37`).",
            "2. **`dqi` (Benchmark II):** Current public frontier sits near `~305.0e9` (`Q=900`, `T~316k`, ratio `~80.12`).",
            "   - **Crucial quadratic scaling (`R(eps_+) * Q^2 * T`):** `840` syndrome qubits leave `60` ancillas (`Q=900`). Reducing `Q` by wire reuse / ancilla compaction yields quadratic cost reduction `(Q_new / 900)^2`, while preserving `0` failed shots across private salts (`R(0)` minimum).",
            "3. **`dfthcsos` (Benchmark III):** Current public frontier sits near `~244.3e6` (`Q=405`, `T=13,108`, `lambda_eff=46.86`, ratio `~13.74`).",
            "   - **Weakest link & highest leverage:** Ratio is only `13.74` vs `34.54` (`invsqrt`) and `80.12` (`dqi`).",
            "   - **Lever:** Jointly optimize DF-THC tensor weights / Gram-preserving gauge rotation (`U`, `W`, `H1_I`, `H2_I`, `Hsym_lower`) to lower `lambda_eff` (one-norm) while compressing the `ANGLE_k` QROM/tree loader `T_total` and `Q_total` (`max_k Q <= 128`).",
            "",
            "### 5.2 Private-Salt Fragility & Safety Margins",
            "- The Kaggle evaluation backend injects an unknown private `--salt` affecting randomized `HMR`/`R` checks and DQI shot draws.",
            "- Notebooks running right at `error_1 ~ 0.019999` or `Lambda ~ 49.00001` risk silent `0` score on private salts.",
            "- **Mandatory Gate for M2/M3:** Every candidate portfolio must pass `[\"\"] + [\"private-1\", \"private-2\", \"private-3\"]` with strict safety margins:",
            "  - `error_1 <= 0.019995` and `error_2 <= 0.019995` (strictly below `0.020` Ha)",
            "  - `E_gap >= 3.914900` Ha (strictly above `3.914898` Ha)",
            "  - `Lambda >= 49.0001` (strictly above `49.0`)",
            f"  - `dqi` `0` failed shots across all tested salts; together with the other task costs this must yield `worst_salt_gm_score > {target:.5f}`.",
            "",
        ]
    )
    return "\n".join(lines)


def generate_analysis_report(
    work_dir: Path | str = ".",
    manifest_path: Path | str = "analysis/top10_manifest.json",
    report_path: Path | str = "analysis/ANALYSIS_REPORT.md",
) -> dict[str, Any]:
    root = Path(work_dir).resolve()
    summary = analyze_manifest(work_dir=root, manifest_path=manifest_path)
    md = render_analysis_report(summary)

    r_path = Path(report_path)
    if not r_path.is_absolute():
        r_path = root / r_path
    r_path.parent.mkdir(parents=True, exist_ok=True)
    r_path.write_text(md, encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze Top-10 VQCC Kaggle entries")
    parser.add_argument("--work-dir", default=".", help="Repository root directory")
    parser.add_argument("--manifest", default="analysis/top10_manifest.json", help="Input manifest JSON path")
    parser.add_argument("--report", default="analysis/ANALYSIS_REPORT.md", help="Output markdown report path")
    args = parser.parse_args(argv)

    summary = generate_analysis_report(
        work_dir=args.work_dir,
        manifest_path=args.manifest,
        report_path=args.report,
    )
    print(f"Analyzed {len(summary['entries'])} entries -> {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
