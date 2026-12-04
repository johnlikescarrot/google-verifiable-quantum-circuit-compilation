#!/usr/bin/env python3
"""Census every reachable circuit: static cost, task, family, best-per-task table.

Writes a Markdown report (reports/MATERIALS.md) that is committed, so the
"in-depth analysis of ALL the materials" lives in the repository as a
reproducible artefact rather than prose.

Static cost model (no simulation):
  * invsqrt : ratio needs the *executed* mean Toffoli count; we report Q and the
    static Toffoli count, and the exact ratio only when a verified report exists.
  * dqi     : Q from the file; Toffolis = static (an upper bound on the mean).
  * dfthcsos: T = 2*sum(loader Toffolis) + heuristic model; Q from the file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import zipfile
from collections import defaultdict
from pathlib import Path


def sha(p: Path) -> str:
    return hashlib.file_digest(p.open("rb"), "sha256").hexdigest()


def load_km():
    import kickmix as km
    return km


def circuit_stats(km, p: Path) -> dict:
    c = km.Circuit.from_file(str(p))
    st = c.operation_statistics()
    return {
        "path": str(p),
        "bytes": p.stat().st_size,
        "qubits": c.num_qubits,
        "bits": c.num_bits,
        "instructions": st.num_instructions,
        "toffoli_static": st.num_toffoli_like,
        "t_like": st.num_t_like,
        "registers": {k: (len(v) if hasattr(v, "__len__") else v)
                      for k, v in (c.register_data or {}).items()},
    }


def task_of(path: Path) -> str | None:
    low = str(path).lower()
    if "invsqrt" in low:
        return "invsqrt"
    if "dqi" in low:
        return "dqi"
    if "dfthc" in low or "angle_k" in low or "chem" in low:
        return "dfthcsos"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", default="data/assets")
    ap.add_argument("--comp", default="data/comp")
    ap.add_argument("--out", default="reports/MATERIALS.md")
    args = ap.parse_args()
    km = load_km()

    rows: list[dict] = []
    zips: list[dict] = []
    for p in sorted(Path(args.assets).rglob("*")):
        if not p.is_file() or ".git" in p.parts:
            continue
        ext = p.suffix.lower()
        if ext in {".kmb", ".kmx"}:
            try:
                s = circuit_stats(km, p)
                s["task"] = task_of(p)
                s["sha256"] = sha(p)
                rows.append(s)
            except Exception as ex:
                rows.append({"path": str(p), "error": f"{type(ex).__name__}: {ex}"})
        elif ext == ".zip":
            try:
                with zipfile.ZipFile(p) as z:
                    names = z.namelist()
                zips.append({"path": str(p), "bytes": p.stat().st_size,
                             "members": len(names),
                             "kmb": [n for n in names if n.endswith((".kmb", ".kmx"))][:20]})
            except Exception as ex:
                zips.append({"path": str(p), "error": str(ex)})

    by_task: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r.get("task") and "error" not in r:
            by_task[r["task"]].append(r)

    lines = ["# Materials census", "",
             f"{len(rows)} circuits parsed, {len(zips)} zip archives, "
             f"{sum(1 for r in rows if 'error' in r)} unreadable.", ""]
    for task in ("invsqrt", "dqi", "dfthcsos"):
        cand = by_task.get(task, [])
        if not cand:
            continue
        cand.sort(key=lambda r: (r["qubits"], r["toffoli_static"]))
        lines += [f"## {task} ({len(cand)} circuits)", "",
                  "| Q | Toffolis (static) | bytes | sha8 | file |",
                  "|---:|---:|---:|---|---|"]
        for r in cand[:15]:
            lines.append(f"| {r['qubits']} | {r['toffoli_static']} | {r['bytes']:,} | "
                         f"{r['sha256'][:8]} | `{r['path']}` |")
        lines.append("")
    lines += ["## Submission archives", "", "| bytes | members | kmb/kmx | file |",
              "|---:|---:|---|---|"]
    for z in sorted(zips, key=lambda z: -z.get("bytes", 0)):
        if "error" in z:
            lines.append(f"| - | - | error: {z['error'][:40]} | `{z['path']}` |")
        else:
            lines.append(f"| {z['bytes']:,} | {z['members']} | {len(z['kmb'])} | `{z['path']}` |")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:60]))
    print(f"... -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
