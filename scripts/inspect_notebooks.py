#!/usr/bin/env python3
"""Dump readable markdown/code summaries of all downloaded top-10 notebooks."""

import json
from pathlib import Path

root = Path("data/top10_kernels")
out_md = Path("analysis/top10_notebooks_digest.md")
out_md.parent.mkdir(parents=True, exist_ok=True)

lines = ["# Top 10 Kaggle VQCC Notebooks Digest\n"]

for d in sorted(root.iterdir()):
    if not d.is_dir():
        continue
    ipynbs = list(d.glob("*.ipynb"))
    if not ipynbs:
        continue
    nb = json.loads(ipynbs[0].read_text())
    meta = json.loads((d / "kernel-metadata.json").read_text())
    lines.append(f"\n## {d.name}\n")
    lines.append(f"- **ID**: `{meta.get('id')}` (id_no={meta.get('id_no')})")
    lines.append(f"- **Title**: {meta.get('title')}")
    lines.append(f"- **Datasets**: `{meta.get('dataset_sources')}`")
    lines.append(f"- **Kernel sources ({len(meta.get('kernel_sources', []))})**: `{meta.get('kernel_sources')}`\n")
    for i, c in enumerate(nb["cells"]):
        src = "".join(c["source"]).strip()
        if not src:
            continue
        ctype = c["cell_type"]
        lines.append(f"### Cell {i} ({ctype}, {len(src)} chars)\n")
        if ctype == "code":
            lines.append("```python")
            lines.append(src)
            lines.append("```\n")
        else:
            lines.append(src + "\n")

out_md.write_text("\n".join(lines))
print(f"Wrote {out_md} ({len(out_md.read_text())} bytes)")
