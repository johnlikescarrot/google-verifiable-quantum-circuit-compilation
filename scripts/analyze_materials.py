#!/usr/bin/env python3
"""Initial inventory/analysis pass over collected Kaggle materials.

This first pass is deliberately evidence-preserving: it indexes notebooks,
outputs, logs, manifests, and candidate submission archives without executing
untrusted notebook code. Deeper circuit analysis and optimization are added in
subsequent commits once the authenticated collection is available.
"""
from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path
from typing import Any

import nbformat


def jdump(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def notebook_summary(path: Path) -> dict[str, Any]:
    try:
        nb = nbformat.read(path, as_version=4)
    except Exception as e:
        return {"path": str(path), "error": repr(e)}
    cells = nb.get("cells", [])
    code = [c for c in cells if c.get("cell_type") == "code"]
    source = "\n".join(c.get("source", "") for c in code)
    outputs = []
    for ci, c in enumerate(code):
        for o in c.get("outputs", []):
            text = o.get("text") or o.get("data", {}).get("text/plain") or ""
            if isinstance(text, list):
                text = "".join(text)
            outputs.append({"cell": ci, "type": o.get("output_type"), "text": str(text)[:20000]})
    return {
        "path": str(path),
        "cells": len(cells),
        "code_cells": len(code),
        "source_bytes": len(source.encode("utf-8")),
        "mentions": {
            "invsqrt": bool(re.search(r"invsqrt", source, re.I)),
            "dqi": bool(re.search(r"\bdqi\b", source, re.I)),
            "dfthcsos": bool(re.search(r"dfthcsos|dfthc|femoco", source, re.I)),
            "submission_zip": bool(re.search(r"submission\.zip", source, re.I)),
            "verify": bool(re.search(r"verify|verifier", source, re.I)),
        },
        "outputs": outputs[:200],
    }


def zip_summary(path: Path) -> dict[str, Any]:
    try:
        with zipfile.ZipFile(path) as z:
            members = []
            for info in z.infolist():
                members.append({"name": info.filename, "bytes": info.file_size, "compressed": info.compress_size})
            names = [m["name"] for m in members]
            return {
                "path": str(path),
                "members": members,
                "has_invsqrt": any(re.search(r"(^|/)invsqrt\.km[xb]$", n) for n in names),
                "has_dqi": any(re.search(r"(^|/)dqi\.km[xb]$", n) for n in names),
                "has_dfthcsos": any(n.startswith("dfthcsos/") or "/dfthcsos/" in n for n in names),
            }
    except Exception as e:
        return {"path": str(path), "error": repr(e)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--collection", type=Path, default=Path("work/collection"))
    ap.add_argument("--reports", type=Path, default=Path("reports"))
    args = ap.parse_args()
    root = args.collection
    reports = args.reports
    reports.mkdir(parents=True, exist_ok=True)
    inventory = {"notebooks": [], "archives": [], "logs": [], "manifests": [], "other": []}
    if not root.exists():
        jdump(reports / "analysis_status.json", {"status": "blocked", "reason": f"missing collection {root}"})
        return 2
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(root))
        if p.suffix == ".ipynb":
            inventory["notebooks"].append(notebook_summary(p))
        elif p.suffix == ".zip":
            inventory["archives"].append(zip_summary(p))
        elif p.suffix == ".log" or p.name.endswith(".log"):
            inventory["logs"].append({"path": rel, "bytes": p.stat().st_size})
        elif p.name in {"manifest.json", "kernel-metadata.json", "receipt.json", "top10.json", "download_receipts.json"}:
            inventory["manifests"].append({"path": rel, "bytes": p.stat().st_size})
        else:
            inventory["other"].append({"path": rel, "bytes": p.stat().st_size})
    jdump(reports / "source_inventory.json", inventory)
    jdump(reports / "analysis_status.json", {
        "status": "inventory_ok",
        "notebooks": len(inventory["notebooks"]),
        "archives": len(inventory["archives"]),
        "logs": len(inventory["logs"]),
        "manifests": len(inventory["manifests"]),
        "other_files": len(inventory["other"]),
    })
    print(json.dumps({"notebooks": len(inventory["notebooks"]), "archives": len(inventory["archives"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
